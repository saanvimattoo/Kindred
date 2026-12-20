import { useEffect, useRef, useState } from "react";
import { MicVAD, utils } from "@ricky0123/vad-web";
import {
  transcribeAudio,
  sendConversationMessage,
  synthesizeSpeech,
} from "./api/voice";

const CUSTOMER_ID = 4;

type VoiceStatus =
  | "inactive"
  | "initializing"
  | "listening"
  | "user-speaking"
  | "transcribing"
  | "thinking"
  | "synthesizing"
  | "assistant-speaking"
  | "error";

interface Message {
  role: "user" | "assistant";
  content: string;
}

export default function VoiceSession() {
  const vadRef = useRef<MicVAD | null>(null);
  const activeRef = useRef(false);
  const busyRef = useRef(false);
  const sessionRef = useRef(0);
  const conversationIdRef = useRef<string | null>(null);

  const audioRef = useRef<HTMLAudioElement | null>(null);
  const audioUrlRef = useRef<string | null>(null);

  const [status, setStatus] =
    useState<VoiceStatus>("inactive");

  const [error, setError] = useState("");
  const [messages, setMessages] = useState<Message[]>([]);

  function isActive(session: number) {
    return (
      activeRef.current &&
      session === sessionRef.current
    );
  }

  function stopPlayback() {
    if (audioRef.current) {
      audioRef.current.pause();
      audioRef.current = null;
    }

    if (audioUrlRef.current) {
      URL.revokeObjectURL(audioUrlRef.current);
      audioUrlRef.current = null;
    }
  }

  async function resumeListening(session: number) {
    if (!isActive(session)) return;

    try {
      await vadRef.current?.start();

      if (isActive(session)) {
        busyRef.current = false;
        setStatus("listening");
      }
    } catch {
      if (isActive(session)) {
        busyRef.current = false;
        setError("Unable to resume microphone.");
        setStatus("error");
      }
    }
  }

  async function processAudio(
    audio: Float32Array,
    session: number
  ) {
    if (!isActive(session) || busyRef.current) return;

    busyRef.current = true;
    setError("");
    setStatus("transcribing");

    try {
      await vadRef.current?.pause();

      if (!isActive(session)) return;

      const wav = utils.encodeWAV(audio);

      const blob = new Blob([wav], {
        type: "audio/wav",
      });

      const transcription = await transcribeAudio(blob);

      if (!isActive(session)) return;

      const text = transcription.text.trim();

      if (!text) {
        await resumeListening(session);
        return;
      }

      setMessages((previous) => [
        ...previous,
        { role: "user", content: text },
      ]);

      setStatus("thinking");

      const result = await sendConversationMessage(
        CUSTOMER_ID,
        text,
        conversationIdRef.current
      );

      if (!isActive(session)) return;

      conversationIdRef.current =
        result.conversation_id;

      setMessages((previous) => [
        ...previous,
        {
          role: "assistant",
          content: result.reply,
        },
      ]);

      setStatus("synthesizing");

      const speechText = result.reply
        .replace(/[*#`]/g, "")
        .replace(/\n+/g, ". ");

      const audioBlob = await synthesizeSpeech(
        speechText
      );

      if (!isActive(session)) return;

      stopPlayback();

      const url = URL.createObjectURL(audioBlob);
      audioUrlRef.current = url;

      const player = new Audio(url);
      audioRef.current = player;

      player.onended = () => {
        if (!isActive(session)) return;

        stopPlayback();
        void resumeListening(session);
      };

      player.onerror = () => {
        if (!isActive(session)) return;

        setError("Unable to play voice response.");
        stopPlayback();
        void resumeListening(session);
      };

      setStatus("assistant-speaking");

      await player.play();
    } catch (err) {
      if (!isActive(session)) return;

      setError(
        err instanceof Error
          ? err.message
          : "Something went wrong."
      );

      stopPlayback();
      await resumeListening(session);
    }
  }

  async function startSession() {
    if (activeRef.current) return;

    activeRef.current = true;
    busyRef.current = false;

    const session = ++sessionRef.current;

    conversationIdRef.current = null;

    setMessages([]);
    setError("");
    setStatus("initializing");

    try {
      const vad = await MicVAD.new({
        baseAssetPath: "/vad/",
        onnxWASMBasePath: "/vad/",
        model: "v5",

        onSpeechStart: () => {
          if (
            isActive(session) &&
            !busyRef.current
          ) {
            setStatus("user-speaking");
          }
        },

        onSpeechEnd: (audio) => {
          void processAudio(audio, session);
        },

        onVADMisfire: () => {
          if (
            isActive(session) &&
            !busyRef.current
          ) {
            setStatus("listening");
          }
        },
      });

      if (!isActive(session)) {
        await vad.destroy();
        return;
      }

      vadRef.current = vad;

      await vad.start();

      if (isActive(session)) {
        setStatus("listening");
      }
    } catch (err) {
      if (!isActive(session)) return;

      activeRef.current = false;

      const vad = vadRef.current;
      vadRef.current = null;

      if (vad) {
        await vad.destroy().catch(console.error);
      }

      setError(
        err instanceof Error
          ? err.message
          : "Unable to start voice session."
      );

      setStatus("error");
    }
  }

  async function endSession() {
    sessionRef.current++;
    activeRef.current = false;
    busyRef.current = false;

    stopPlayback();

    const vad = vadRef.current;
    vadRef.current = null;

    if (vad) {
      await vad.destroy().catch(console.error);
    }

    setStatus("inactive");
  }

  useEffect(() => {
    return () => {
      sessionRef.current++;
      activeRef.current = false;

      audioRef.current?.pause();

      if (audioUrlRef.current) {
        URL.revokeObjectURL(audioUrlRef.current);
      }

      if (vadRef.current) {
        void vadRef.current.destroy().catch(console.error);
        vadRef.current = null;
      }
    };
  }, []);

  const labels: Record<VoiceStatus, string> = {
    inactive: "Ready to connect",
    initializing: "Connecting...",
    listening: "Listening...",
    "user-speaking": "You're speaking...",
    transcribing: "Understanding your speech...",
    thinking: "Kindred is thinking...",
    synthesizing: "Preparing voice response...",
    "assistant-speaking": "Kindred is speaking...",
    error: "Connection failed",
  };

  const colors: Record<VoiceStatus, string> = {
    inactive: "#b5a0d6",
    initializing: "#b5a0d6",
    listening: "#b5a0d6",
    "user-speaking": "#91b58a",
    transcribing: "#e5ba78",
    thinking: "#e5ba78",
    synthesizing: "#e5ba78",
    "assistant-speaking": "#8c9edb",
    error: "#d99090",
  };

  return (
    <div style={{ padding: "40px", textAlign: "center" }}>
      <h1>Kindred Voice</h1>

      <div
        style={{
          width: "160px",
          height: "160px",
          margin: "40px auto",
          borderRadius: "50%",
          background: colors[status],
          boxShadow: `0 0 50px ${colors[status]}66`,
          transition: "background 0.3s",
        }}
      />

      <h2>{labels[status]}</h2>

      {!activeRef.current ? (
        <button onClick={() => void startSession()}>
          Start voice session
        </button>
      ) : (
        <button onClick={() => void endSession()}>
          End voice session
        </button>
      )}

      {error && <p role="alert">{error}</p>}

      <div
        style={{
          margin: "40px auto",
          maxWidth: "600px",
          textAlign: "left",
        }}
      >
        <h3>Conversation debug log</h3>

        {messages.map((message, index) => (
          <p key={index}>
            <strong>
              {message.role === "user"
                ? "You"
                : "Kindred"}
              :
            </strong>{" "}
            {message.content}
          </p>
        ))}
      </div>
    </div>
  );
}