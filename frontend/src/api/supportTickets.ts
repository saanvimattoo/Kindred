
const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000";

export interface SupportTicket {
  ticket_id: number;
  customer_id: number;
  order_id: number | null;
  subject: string;
  description: string;
  category: string;
  priority: string;
  status: string;
  created_at: string;
  updated_at: string;
  resolved_at: string | null;
}

export interface CreateSupportTicketRequest {
  order_number: string | null;
  subject: string;
  description: string;
  category: string;
  priority: "low" | "normal" | "high";
  confirmed: boolean;
}

async function handleResponse<T>(response: Response): Promise<T> {
  if (!response.ok) {
    const errorData = await response.json().catch(() => null);

    let message = "Something went wrong. Please try again.";

    if (typeof errorData?.detail === "string") {
      message = errorData.detail;
    } else if (Array.isArray(errorData?.detail)) {
      message = errorData.detail
        .map((error: { msg?: string }) => error.msg ?? "Invalid input")
        .join(", ");
    }

    throw new Error(message);
  }

  return response.json() as Promise<T>;
}

export async function getSupportTickets(
  customerId: number
): Promise<SupportTicket[]> {
  const response = await fetch(
    `${API_BASE_URL}/customers/${customerId}/support-tickets`
  );

  return handleResponse<SupportTicket[]>(response);
}

export async function getSupportTicket(
  customerId: number,
  ticketId: number
): Promise<SupportTicket> {
  const response = await fetch(
    `${API_BASE_URL}/customers/${customerId}/support-tickets/${ticketId}`
  );

  return handleResponse<SupportTicket>(response);
}

export async function createSupportTicket(
  customerId: number,
  request: CreateSupportTicketRequest
): Promise<SupportTicket> {
  const response = await fetch(
    `${API_BASE_URL}/customers/${customerId}/support-tickets`,
    {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(request),
    }
  );

  return handleResponse<SupportTicket>(response);
}
