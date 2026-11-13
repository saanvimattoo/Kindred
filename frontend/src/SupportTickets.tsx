import { useEffect, useState, type FormEvent } from "react";
import {
  createSupportTicket,
  getSupportTicket,
  getSupportTickets,
  type SupportTicket,
} from "./api/supportTickets";
import "./SupportTickets.css";

interface SupportTicketsProps {
  customerId: number;
}

const emptyForm = {
  orderNumber: "",
  subject: "",
  description: "",
  category: "order_issue",
  priority: "normal" as "low" | "normal" | "high",
};

function formatDate(value: string) {
  return new Date(value).toLocaleString([], {
    dateStyle: "medium",
    timeStyle: "short",
  });
}

function formatLabel(value: string) {
  return value
    .replaceAll("_", " ")
    .replace(/\b\w/g, (character) => character.toUpperCase());
}

export default function SupportTickets({
  customerId,
}: SupportTicketsProps) {
  const [tickets, setTickets] = useState<SupportTicket[]>([]);
  const [selectedTicket, setSelectedTicket] =
    useState<SupportTicket | null>(null);

  const [isLoading, setIsLoading] = useState(true);
  const [isCreating, setIsCreating] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [isLoadingDetails, setIsLoadingDetails] = useState(false);

  const [form, setForm] = useState(emptyForm);
  const [confirmed, setConfirmed] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  async function loadTickets() {
    setIsLoading(true);
    setError("");

    try {
      const result = await getSupportTickets(customerId);
      setTickets(result);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Unable to load support tickets."
      );
    } finally {
      setIsLoading(false);
    }
  }

  useEffect(() => {
    void loadTickets();
  }, [customerId]);

  function updateForm(
    field: keyof typeof emptyForm,
    value: string
  ) {
    setForm((current) => ({ ...current, [field]: value }));
  }

  async function openTicket(ticketId: number) {
    setIsLoadingDetails(true);
    setError("");
    setSuccess("");

    try {
      const ticket = await getSupportTicket(customerId, ticketId);
      setSelectedTicket(ticket);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Unable to load ticket details."
      );
    } finally {
      setIsLoadingDetails(false);
    }
  }

  async function submitTicket(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setSuccess("");

    if (!confirmed) {
      setError("Please confirm that you want to create this support ticket.");
      return;
    }

    setIsSubmitting(true);

    try {
      const created = await createSupportTicket(customerId, {
        order_number: form.orderNumber.trim() || null,
        subject: form.subject.trim(),
        description: form.description.trim(),
        category: form.category,
        priority: form.priority,
        confirmed: true,
      });

      setForm(emptyForm);
      setConfirmed(false);
      setIsCreating(false);
      setSelectedTicket(created);
      setSuccess(`Ticket #${created.ticket_id} was created successfully.`);

      const updatedTickets = await getSupportTickets(customerId);
      setTickets(updatedTickets);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Unable to create support ticket."
      );
    } finally {
      setIsSubmitting(false);
    }
  }

  function startNewTicket() {
    setSelectedTicket(null);
    setForm(emptyForm);
    setConfirmed(false);
    setError("");
    setSuccess("");
    setIsCreating(true);
  }

  function showTicketList() {
    setSelectedTicket(null);
    setIsCreating(false);
    setError("");
    setSuccess("");
  }

  return (
    <section className="support-tickets-page">
      <div className="support-tickets-header">
        <div>
          <p className="support-eyebrow">WE'RE HERE TO HELP</p>
          <h2>Support conversations</h2>
          <p className="support-intro">
            Raise an issue or check on a request you've already submitted.
          </p>
        </div>

        {!isCreating && !selectedTicket && (
          <button
            className="support-primary-button"
            onClick={startNewTicket}
          >
            + Raise a ticket
          </button>
        )}
      </div>

      {success && <div className="support-success">{success}</div>}
      {error && <div className="support-error">{error}</div>}

      {isCreating && (
        <div className="support-form-card">
          <div className="support-section-heading">
            <div>
              <h3>Tell us what's going on</h3>
              <p>Share a few details so we can help you better.</p>
            </div>
            <button
              className="support-text-button"
              type="button"
              onClick={showTicketList}
            >
              Back to tickets
            </button>
          </div>

          <form onSubmit={submitTicket}>
            <div className="support-form-grid">
              <label>
                Subject
                <input
                  type="text"
                  minLength={3}
                  maxLength={200}
                  required
                  value={form.subject}
                  onChange={(event) =>
                    updateForm("subject", event.target.value)
                  }
                  placeholder="Briefly describe the issue"
                />
              </label>

              <label>
                Related order number <span>(optional)</span>
                <input
                  type="text"
                  value={form.orderNumber}
                  onChange={(event) =>
                    updateForm("orderNumber", event.target.value)
                  }
                  placeholder="e.g. DEMO-ORD-1002"
                />
              </label>

              <label>
                Category
                <select
                  value={form.category}
                  onChange={(event) =>
                    updateForm("category", event.target.value)
                  }
                >
                  <option value="order_issue">Order issue</option>
                  <option value="delivery_issue">Delivery issue</option>
                  <option value="payment_issue">Payment issue</option>
                  <option value="return_refund">Return or refund</option>
                  <option value="product_issue">Product issue</option>
                  <option value="other">Other</option>
                </select>
              </label>

              <label>
                Priority
                <select
                  value={form.priority}
                  onChange={(event) =>
                    updateForm(
                      "priority",
                      event.target.value as "low" | "normal" | "high"
                    )
                  }
                >
                  <option value="low">Low</option>
                  <option value="normal">Normal</option>
                  <option value="high">High</option>
                </select>
              </label>
            </div>

            <label className="support-description-label">
              Description
              <textarea
                minLength={5}
                required
                rows={5}
                value={form.description}
                onChange={(event) =>
                  updateForm("description", event.target.value)
                }
                placeholder="Explain what happened and how we can help..."
              />
            </label>

            <label className="support-confirmation">
              <input
                type="checkbox"
                checked={confirmed}
                onChange={(event) => setConfirmed(event.target.checked)}
              />
              I confirm that I want to create this support ticket.
            </label>

            <div className="support-form-actions">
              <button
                type="button"
                className="support-secondary-button"
                onClick={showTicketList}
                disabled={isSubmitting}
              >
                Cancel
              </button>
              <button
                type="submit"
                className="support-primary-button"
                disabled={isSubmitting}
              >
                {isSubmitting ? "Submitting..." : "Submit ticket"}
              </button>
            </div>
          </form>
        </div>
      )}

      {selectedTicket && !isCreating && (
        <div className="support-detail-card">
          <button
            className="support-text-button"
            onClick={showTicketList}
          >
            ← Back to all tickets
          </button>

          <div className="support-detail-heading">
            <div>
              <p className="support-eyebrow">
                TICKET #{selectedTicket.ticket_id}
              </p>
              <h3>{selectedTicket.subject}</h3>
            </div>
            <span className={`support-status support-status-${selectedTicket.status}`}>
              {formatLabel(selectedTicket.status)}
            </span>
          </div>

          <div className="support-ticket-meta">
            <span>{formatLabel(selectedTicket.category)}</span>
            <span>{formatLabel(selectedTicket.priority)} priority</span>
            <span>Created {formatDate(selectedTicket.created_at)}</span>
          </div>

          <div className="support-ticket-description">
            <h4>Your message</h4>
            <p>{selectedTicket.description}</p>
          </div>

          {selectedTicket.order_id !== null && (
            <p className="support-related-order">
              This ticket is linked to an order.
            </p>
          )}

          {selectedTicket.resolved_at && (
            <p className="support-muted">
              Resolved on {formatDate(selectedTicket.resolved_at)}
            </p>
          )}
        </div>
      )}

      {!isCreating && !selectedTicket && (
        <div className="support-list-card">
          <div className="support-section-heading">
            <div>
              <h3>Your support tickets</h3>
              <p>Keep track of the requests you've raised.</p>
            </div>
            <button
              className="support-text-button"
              onClick={() => void loadTickets()}
              disabled={isLoading}
            >
              Refresh
            </button>
          </div>

          {isLoading || isLoadingDetails ? (
            <p className="support-muted">Loading your tickets...</p>
          ) : tickets.length === 0 ? (
            <div className="support-empty-state">
              <h4>No support tickets yet</h4>
              <p>
                If something isn't quite right, raise a ticket and we'll help
                you figure it out.
              </p>
              <button
                className="support-primary-button"
                onClick={startNewTicket}
              >
                Raise your first ticket
              </button>
            </div>
          ) : (
            <div className="support-ticket-list">
              {tickets.map((ticket) => (
                <button
                  className="support-ticket-row"
                  key={ticket.ticket_id}
                  onClick={() => void openTicket(ticket.ticket_id)}
                >
                  <div className="support-ticket-row-main">
                    <strong>{ticket.subject}</strong>
                    <span>
                      Ticket #{ticket.ticket_id} · {formatLabel(ticket.category)}
                    </span>
                    <span>{formatDate(ticket.created_at)}</span>
                  </div>
                  <span className={`support-status support-status-${ticket.status}`}>
                    {formatLabel(ticket.status)}
                  </span>
                </button>
              ))}
            </div>
          )}
        </div>
      )}
    </section>
  );
}
