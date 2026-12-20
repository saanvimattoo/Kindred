import { useEffect, useRef, useState } from "react";
import SupportTickets from "./SupportTickets";
import VoiceSession, { type Turn } from "./VoiceSession";
import { sendConversationMessage } from "./api/voice";
import "./SupportCenter.css";

export type SupportTab = "voice" | "chat" | "tickets";

const ACTION_INTENTS = [
  "cancel_order",
  "change_address",
  "return_order",
  "support_ticket",
];

interface SupportCenterProps {
  customerId: number;
  tab: SupportTab;
  onTabChange: (tab: SupportTab) => void;
  messages: Turn[];
  onTurn: (turn: Turn) => void;
  getConversationId: () => string | null;
  setConversationId: (id: string) => void;
  onOrderUpdated?: () => void;
}

const TABS: { id: SupportTab; label: string }[] = [
  { id: "voice", label: "🎙 Voice" },
  { id: "chat", label: "💬 Chat" },
  { id: "tickets", label: "🎫 Tickets" },
];

export default function SupportCenter({
  customerId,
  tab,
  onTabChange,
  messages,
  onTurn,
  getConversationId,
  setConversationId,
  onOrderUpdated,
}: SupportCenterProps) {
  const [draft, setDraft] = useState("");
  const [sending, setSending] = useState(false);
  const [error, setError] = useState("");
  const logEndRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    logEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, tab]);

  async function sendChat(event: React.FormEvent) {
    event.preventDefault();

    const text = draft.trim();
    if (!text || sending) return;

    setDraft("");
    setError("");
    setSending(true);
    onTurn({ role: "user", content: text });

    try {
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
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Something went wrong. Please try again."
      );
    } finally {
      setSending(false);
    }
  }

  return (
    <div className="support-center">
      <div className="support-tabs" role="tablist">
        {TABS.map((item) => (
          <button
            key={item.id}
            role="tab"
            aria-selected={tab === item.id}
            className={`support-tab ${tab === item.id ? "selected" : ""}`}
            onClick={() => onTabChange(item.id)}
          >
            {item.label}
          </button>
        ))}
      </div>

      {tab === "voice" && (
        <div className="support-panel">
          <VoiceSession
            customerId={customerId}
            getConversationId={getConversationId}
            setConversationId={setConversationId}
            onTurn={onTurn}
            onOrderUpdated={onOrderUpdated}
          />
        </div>
      )}

      {tab === "chat" && (
        <div className="support-panel chat-panel">
          <div className="chat-log">
            {messages.length === 0 && (
              <p className="chat-empty">
                Hi! I'm Kindred. Ask me about your orders, deliveries,
                returns or refunds.
              </p>
            )}

            {messages.map((message, index) => (
              <div
                key={index}
                className={`chat-msg ${message.role}`}
              >
                {message.content}
              </div>
            ))}

            <div ref={logEndRef} />
          </div>

          {error && <p className="chat-error">{error}</p>}

          <form className="chat-form" onSubmit={sendChat}>
            <input
              value={draft}
              onChange={(event) => setDraft(event.target.value)}
              placeholder="Type your message..."
              aria-label="Message"
            />

            <button type="submit" disabled={sending || !draft.trim()}>
              {sending ? "..." : "Send"}
            </button>
          </form>
        </div>
      )}

      {tab === "tickets" && <SupportTickets customerId={customerId} />}
    </div>
  );
}
