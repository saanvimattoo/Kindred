import { useEffect, useRef, useState } from "react";
import { MicVAD, utils } from "@ricky0123/vad-web";
import {
  transcribeAudio,
  sendConversationMessage,
  synthesizeSpeech,
} from "./api/voice";
import "./VoiceSession.css";

export interface Turn {
  role: "user" | "assistant";
  content: string;
}

interface VoiceSessionProps {
  customerId: number;
  getConversationId: () => string | null;
  setConversationId: (id: string) => void;
  onTurn: (turn: Turn) => void;
  onOrderUpdated?: () => void;
}

type Status =
  | "idle"
  | "connecting"
  | "listening"
  | "hearing"
  | "thinking"
  | "speaking"
  | "muted"
  | "error";

const LABELS: Record<Status, string> = {
  idle: "Tap to start talking",
  connecting: "Connecting...",
  listening: "Listening",
  hearing: "Listening",
  thinking: "Thinking...",
  speaking: "Speaking",
  muted: "Microphone muted",
  error: "Something went wrong",
};

const ACTION_INTENTS = [
  "cancel_order",
  "change_address",
  "return_order",
  "support_ticket",
];

interface QueuedUtterance {
  audio: Float32Array;
  gen: number;
}

// Make a reply sound natural when read aloud.
function cleanForSpeech(text: string) {
  return text
    .replace(/[*#`_]/g, "")
    .replace(/\b(order\s+)?[A-Z0-9]+-ORD-0*(\d+)\b/gi, "order $2")
    .replace(/\(s\)/g, "s")
    .replace(/:\s*\n/g, ". ")
    .replace(/\n+/g, ". ")
    .replace(/\.\s*\./g, ".")
    .replace(/\s+/g, " ")
    .trim();
}

// Split into sentences so the first one can start playing sooner.
function splitSentences(text: string) {
  const parts = text.match(/[^.!?]+[.!?]+|[^.!?]+$/g) ?? [text];
  const merged: string[] = [];

  for (const part of parts) {
    const piece = part.trim();
    if (!piece) continue;

    if (merged.length && merged[merged.length - 1].length < 25) {
      merged[merged.length - 1] += " " + piece;
    } else {
      merged.push(piece);
    }
  }

  return merged;
}

export default function VoiceSession({
  customerId,
  getConversationId,
  setConversationId,
  onTurn,
  onOrderUpdated,
}: VoiceSessionProps) {
  const vadRef = useRef<MicVAD | null>(null);
  const activeRef = useRef(false);
  const mutedRef = useRef(false);

  // Bumped every time the user starts speaking or the session ends.
  // Anything started under an older number is stale and gets dropped.
  const genRef = useRef(0);

  const queueRef = useRef<QueuedUtterance[]>([]);
  const runningRef = useRef(false);
  const heldPromptRef = useRef<string | null>(null);

  const audioRef = useRef<HTMLAudioElement | null>(null);
  const urlRef = useRef<string | null>(null);
  const finishPlayRef = useRef<(() => void) | null>(null);

  const [status, setStatus] = useState<Status>("idle");
  const [error, setError] = useState("");
  const [caption, setCaption] = useState("");
  const [muted, setMuted] = useState(false);

  function setIdleStatus() {
    if (!activeRef.current) return;
    setStatus(mutedRef.current ? "muted" : "listening");
  }

  function stopSpeaking() {
    genRef.current++;

    audioRef.current?.pause();
    audioRef.current = null;

    if (urlRef.current) {
      URL.revokeObjectURL(urlRef.current);
      urlRef.current = null;
    }

    finishPlayRef.current?.();
    finishPlayRef.current = null;
  }

  function playBlob(blob: Blob) {
    return new Promise<void>((resolve) => {
      const url = URL.createObjectURL(blob);
      const player = new Audio(url);

      urlRef.current = url;
      audioRef.current = player;

      const finish = () => {
        if (audioRef.current === player) audioRef.current = null;

        if (urlRef.current === url) {
          URL.revokeObjectURL(url);
          urlRef.current = null;
        }

        finishPlayRef.current = null;
        resolve();
      };

      finishPlayRef.current = finish;
      player.onended = finish;
      player.onerror = finish;
      player.play().catch(finish);
    });
  }

  async function speak(reply: string, gen: number) {
    const sentences = splitSentences(cleanForSpeech(reply));
    if (!sentences.length) return;

    let next: Promise<Blob> | null = synthesizeSpeech(sentences[0]);
    next.catch(() => undefined);

    for (let i = 0; i < sentences.length; i++) {
      const blob = await (next as Promise<Blob>);

      if (gen !== genRef.current || !activeRef.current) return;

      // Start preparing the next sentence while this one plays.
      next =
        i + 1 < sentences.length
          ? synthesizeSpeech(sentences[i + 1])
          : null;
      next?.catch(() => undefined);

      setStatus("speaking");
      await playBlob(blob);

      if (gen !== genRef.current || !activeRef.current) return;
    }
  }

  async function handleUtterance(item: QueuedUtterance) {
    setStatus("thinking");

    const wav = utils.encodeWAV(item.audio);
    const blob = new Blob([wav], { type: "audio/wav" });

    const { text: rawText } = await transcribeAudio(blob);
    const text = rawText.trim();

    if (!text || !activeRef.current) return;

    setCaption(text);
    onTurn({ role: "user", content: text });

    const result = await sendConversationMessage(
      customerId,
      text,
      getConversationId()
    );

    setConversationId(result.conversation_id);
    onTurn({ role: "assistant", content: result.reply });

    if (
      result.stage === "completed" &&
      ACTION_INTENTS.includes(result.intent)
    ) {
      onOrderUpdated?.();
    }

    if (!activeRef.current) return;

    // The user spoke again while this was being worked out: don't talk
    // over them. But never lose a confirmation question they haven't heard.
    if (item.gen !== genRef.current) {
      if (result.stage === "awaiting_confirmation") {
        heldPromptRef.current = result.reply;
      }
      return;
    }

    heldPromptRef.current = null;
    await speak(result.reply, item.gen);
  }

  async function processQueue() {
    if (runningRef.current) return;
    runningRef.current = true;

    try {
      while (queueRef.current.length && activeRef.current) {
        const item = queueRef.current.shift()!;

        try {
          await handleUtterance(item);
        } catch (err) {
          if (!activeRef.current) break;

          setError(
            err instanceof Error
              ? err.message
              : "I couldn't process that. Please try again."
          );
        }
      }

      // Nothing newer is waiting: repeat any confirmation they missed.
      if (
        activeRef.current &&
        !queueRef.current.length &&
        heldPromptRef.current
      ) {
        const prompt = heldPromptRef.current;
        heldPromptRef.current = null;

        try {
          await speak(prompt, genRef.current);
        } catch {
          // Ignore: the text is already in the transcript.
        }
      }
    } finally {
      runningRef.current = false;
      setIdleStatus();
    }
  }

  async function startSession() {
    if (activeRef.current) return;

    activeRef.current = true;
    mutedRef.current = false;
    setMuted(false);
    setError("");
    setCaption("");
    setStatus("connecting");

    const getStream = () =>
      navigator.mediaDevices.getUserMedia({
        audio: {
          channelCount: 1,
          echoCancellation: true,
          noiseSuppression: true,
          autoGainControl: true,
        },
      });

    try {
      const vad = await MicVAD.new({
        baseAssetPath: "/vad/",
        onnxWASMBasePath: "/vad/",
        model: "v5",

        positiveSpeechThreshold: 0.5,
        negativeSpeechThreshold: 0.35,
        redemptionMs: 800,
        minSpeechMs: 300,

        getStream,
        pauseStream: async (stream) => {
          stream.getTracks().forEach((track) => track.stop());
        },
        resumeStream: async () => getStream(),

        onSpeechRealStart: () => {
          if (!activeRef.current) return;

          // Barge-in: cut Kindred off the moment the user speaks.
          stopSpeaking();
          setStatus("hearing");
        },

        onSpeechEnd: (audio) => {
          if (!activeRef.current) return;

          queueRef.current.push({ audio, gen: genRef.current });
          void processQueue();
        },

        onVADMisfire: () => {
          if (activeRef.current && !runningRef.current) setIdleStatus();
        },
      });

      if (!activeRef.current) {
        await vad.destroy();
        return;
      }

      vadRef.current = vad;
      await vad.start();
      setStatus("listening");
    } catch (err) {
      activeRef.current = false;

      setError(
        err instanceof Error
          ? err.message
          : "Unable to start the microphone."
      );

      setStatus("error");
    }
  }

  async function endSession() {
    activeRef.current = false;
    stopSpeaking();

    queueRef.current = [];
    heldPromptRef.current = null;

    const vad = vadRef.current;
    vadRef.current = null;

    if (vad) await vad.destroy().catch(console.error);

    setCaption("");
    setMuted(false);
    setStatus("idle");
  }

  async function toggleMute() {
    const vad = vadRef.current;
    if (!vad) return;

    if (mutedRef.current) {
      mutedRef.current = false;
      setMuted(false);
      await vad.start();
      if (!runningRef.current) setStatus("listening");
    } else {
      mutedRef.current = true;
      setMuted(true);
      await vad.pause();
      if (!runningRef.current) setStatus("muted");
    }
  }

  useEffect(() => {
    return () => {
      activeRef.current = false;
      genRef.current++;

      audioRef.current?.pause();

      if (urlRef.current) URL.revokeObjectURL(urlRef.current);

      const vad = vadRef.current;
      vadRef.current = null;

      if (vad) void vad.destroy().catch(console.error);
    };
  }, []);

  const live = status !== "idle" && status !== "error";

  return (
    <div className="voice-session">
      <div className={`voice-orb ${status}`} aria-hidden="true">
        <span className="voice-orb-core" />
      </div>

      <p className="voice-state" aria-live="polite">
        {LABELS[status]}
      </p>

      <p className="voice-hint">
        {live
          ? "Just talk. You can interrupt me any time."
          : "Ask about an order, a delivery, a return or anything else."}
      </p>

      {caption && live && (
        <p className="voice-caption">“{caption}”</p>
      )}

      {error && (
        <p className="voice-error" role="alert">
          {error}
        </p>
      )}

      <div className="voice-controls">
        {!live ? (
          <button
            className="voice-btn primary"
            onClick={() => void startSession()}
          >
            🎙 Start talking
          </button>
        ) : (
          <>
            <button
              className="voice-btn"
              onClick={() => void toggleMute()}
            >
              {muted ? "Unmute" : "Mute"}
            </button>

            <button
              className="voice-btn danger"
              onClick={() => void endSession()}
            >
              End
            </button>
          </>
        )}
      </div>
    </div>
  );
}
