import { useEffect, useRef, useState } from "react";
import VoiceRecorder from "./VoiceRecorder";
import {
  sendConversationMessage,
  synthesizeSpeech,
} from "./api/voice";
import "./VoiceAssistant.css";

interface VoiceAssistantProps {
  customerId: number;
  onOrderUpdated?: () => void;
}

interface Message {
  role: "user" | "assistant";
  content: string;
}

type Phase = "idle" | "thinking" | "synthesizing" | "speaking";

export default function VoiceAssistant({
  customerId,
  onOrderUpdated,
}: VoiceAssistantProps) {
  const [messages, setMessages] = useState<Message[]>([]);
  const [phase, setPhase] = useState<Phase>("idle");
  const [error, setError] = useState("");
  const [draft, setDraft] = useState("");
  const [stage, setStage] = useState("");
  const [audioUrl, setAudioUrl] = useState<string | null>(null);

  const conversationIdRef = useRef<string | null>(null);
  const busyRef = useRef(false);
  const mountedRef = useRef(true);
  const audioRef = useRef<HTMLAudioElement | null>(null);
  const audioUrlRef = useRef<string | null>(null);
  const messagesEndRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    mountedRef.current = true;

    return () => {
      mountedRef.current = false;
      audioRef.current?.pause();

      if (audioUrlRef.current) {
        URL.revokeObjectURL(audioUrlRef.current);
      }
    };
  }, []);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({
      behavior: "smooth",
    });
  }, [messages]);

  function stopSpeaking() {
    audioRef.current?.pause();
    busyRef.current = false;
    setPhase("idle");
  }

  async function handleMessage(rawMessage: string) {
    const message = rawMessage.trim();

    if (!message || busyRef.current) return;

    busyRef.current = true;

    setError("");
    setDraft("");
    setPhase("thinking");

    audioRef.current?.pause();

    if (audioUrlRef.current) {
      URL.revokeObjectURL(audioUrlRef.current);
      audioUrlRef.current = null;
    }

    setAudioUrl(null);

    setMessages((previous) => [
      ...previous,
      { role: "user", content: message },
    ]);

    try {
      const result = await sendConversationMessage(
        customerId,
        message,
        conversationIdRef.current
      );

      if (!mountedRef.current) return;

      conversationIdRef.current = result.conversation_id;

      setStage(result.stage);

      setMessages((previous) => [
        ...previous,
        {
          role: "assistant",
          content: result.reply,
        },
      ]);

      if (result.stage === "completed") {
        onOrderUpdated?.();
      }

      setPhase("synthesizing");

      const speechText = result.reply
        .replace(/[*#`]/g, "")
        .replace(/\n+/g, ". ");

      const audioBlob = await synthesizeSpeech(speechText);

      if (!mountedRef.current) return;

      const url = URL.createObjectURL(audioBlob);

      audioUrlRef.current = url;
      setAudioUrl(url);

      const audio = new Audio(url);
      audioRef.current = audio;

      audio.onended = () => {
        if (mountedRef.current) {
          busyRef.current = false;
          setPhase("idle");
        }
      };

      audio.onerror = () => {
        if (mountedRef.current) {
          busyRef.current = false;
          setPhase("idle");
          setError("Audio playback failed.");
        }
      };

      setPhase("speaking");

      try {
        await audio.play();
      } catch {
        busyRef.current = false;
        setPhase("idle");
        setError(
          "Automatic playback was blocked. Use the Play response button."
        );
      }
    } catch (err) {
      if (!mountedRef.current) return;

      busyRef.current = false;
      setPhase("idle");

      setError(
        err instanceof Error
          ? err.message
          : "Something went wrong."
      );
    }
  }

  function handleTranscription(text: string) {
    if (!mountedRef.current) return;

    if (stage === "awaiting_confirmation") {
      setDraft(text);
      return;
    }

    void handleMessage(text);
  }

  async function replayResponse() {
    if (!audioRef.current || busyRef.current) return;

    try {
      busyRef.current = true;
      audioRef.current.currentTime = 0;
      setPhase("speaking");
      await audioRef.current.play();
    } catch {
      busyRef.current = false;
      setPhase("idle");
      setError("Unable to play the response.");
    }
  }

  function resetConversation() {
    if (busyRef.current) return;

    conversationIdRef.current = null;

    audioRef.current?.pause();
    audioRef.current = null;

    if (audioUrlRef.current) {
      URL.revokeObjectURL(audioUrlRef.current);
      audioUrlRef.current = null;
    }

    setAudioUrl(null);
    setMessages([]);
    setDraft("");
    setStage("");
    setError("");
  }

  const phaseLabels: Record<Phase, string> = {
    idle: "Ready when you are",
    thinking: "Understanding your request...",
    synthesizing: "Preparing my response...",
    speaking: "Kindred is speaking...",
  };

  return (
    <div className="voice-assistant">
      <div className={`assistant-orb ${phase}`}>
        ✳
      </div>

      <p className="assistant-status" aria-live="polite">
        {phaseLabels[phase]}
      </p>

      <div className="assistant-messages">
        {messages.length === 0 && (
          <div className="assistant-greeting">
            Hi! I'm Kindred. How can I help you with
            your orders today?
          </div>
        )}

        {messages.map((message, index) => (
          <div
            className={`assistant-message ${message.role}`}
            key={index}
          >
            <span>
              {message.role === "user" ? "YOU" : "KINDRED"}
            </span>
            <p>{message.content}</p>
          </div>
        ))}

        <div ref={messagesEndRef} />
      </div>

      <VoiceRecorder
        onTranscription={handleTranscription}
        disabled={phase !== "idle"}
      />

      {stage === "awaiting_confirmation" && (
        <p className="assistant-confirmation-note">
          Please review your confirmation before sending it.
        </p>
      )}

      <form
        className="assistant-input"
        onSubmit={(event) => {
          event.preventDefault();
          void handleMessage(draft);
        }}
      >
        <input
          value={draft}
          onChange={(event) => setDraft(event.target.value)}
          placeholder="Or type your message..."
          maxLength={4000}
          disabled={phase !== "idle"}
          aria-label="Message to Kindred"
        />

        <button
          type="submit"
          disabled={!draft.trim() || phase !== "idle"}
        >
          Send
        </button>
      </form>

      {error && (
        <p className="assistant-error" role="alert">
          {error}
        </p>
      )}

      <div className="assistant-actions">
        {phase === "speaking" && (
          <button onClick={stopSpeaking}>
            Stop speaking
          </button>
        )}

        {audioUrl && phase === "idle" && (
          <button onClick={() => void replayResponse()}>
            Play response
          </button>
        )}

        <button
          onClick={resetConversation}
          disabled={phase !== "idle"}
        >
          New conversation
        </button>
      </div>
    </div>
  );
}