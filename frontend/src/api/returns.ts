
const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000";

export interface ReturnEligibility {
  order_number: string;
  eligible: boolean;
  reason: string;
}

export interface ReturnItemRequest {
  order_item_id: number;
  quantity: number;
  reason: "wrong_item" | "defective";
}

export interface CreateReturnRequest {
  items: ReturnItemRequest[];
  confirmed: boolean;
}

export interface CreateReturnResponse {
  return_id: number;
  order_number: string;
  status: string;
  message: string;
}

async function handleResponse<T>(response: Response): Promise<T> {
  if (!response.ok) {
    let message = `Request failed (${response.status}).`;

    try {
      const errorData = await response.json();

      if (typeof errorData.detail === "string") {
        message = errorData.detail;
      } else if (Array.isArray(errorData.detail)) {
        message = errorData.detail
          .map((error: { msg?: string }) => error.msg ?? "Invalid input")
          .join(", ");
      }
    } catch {
      // Keep the fallback message if the response isn't valid JSON.
    }

    throw new Error(message);
  }

  return response.json() as Promise<T>;
}

export async function getReturnEligibility(
  customerId: number,
  orderNumber: string,
): Promise<ReturnEligibility> {
  const response = await fetch(
    `${API_BASE_URL}/customers/${customerId}/orders/${encodeURIComponent(
      orderNumber,
    )}/return-eligibility`,
  );

  return handleResponse<ReturnEligibility>(response);
}

export async function createReturn(
  customerId: number,
  orderNumber: string,
  request: CreateReturnRequest,
): Promise<CreateReturnResponse> {
  const response = await fetch(
    `${API_BASE_URL}/customers/${customerId}/orders/${encodeURIComponent(
      orderNumber,
    )}/returns`,
    {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(request),
    },
  );

  return handleResponse<CreateReturnResponse>(response);
}
