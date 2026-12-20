export interface Order {
  order_id: number;
  order_number: string;
  status: string;
  order_date: string;
  total_amount: string;
  payment_status: string;
  shipment_statuses: string[];
}

export interface OrderItem {
  order_item_id: number;
  product_id: number;
  product_name: string;
  sku: string;
  quantity: number;
  unit_price: string;
}

export interface TrackingEvent {
  event_id: number;
  status: string;
  description: string;
  location: string | null;
  occurred_at: string;
}

export interface ShipmentItem {
  order_item_id: number;
  quantity: number;
}

export interface Shipment {
  shipment_id: number;
  carrier: string;
  tracking_number: string;
  status: string;
  estimated_delivery_at: string | null;
  actual_delivery_at: string | null;
  items: ShipmentItem[];
  tracking_events: TrackingEvent[];
}

export interface OrderDetail {
  order_id: number;
  customer_id: number;
  order_number: string;
  status: string;
  order_date: string;
  total_amount: string;
  payment_status: string;
  delivery_recipient_name: string;
  delivery_phone: string;
  delivery_address_line1: string;
  delivery_address_line2: string | null;
  delivery_city: string;
  delivery_state: string;
  delivery_postal_code: string;
  delivery_country: string;
  items: OrderItem[];
  shipments: Shipment[];
}

export interface CancellationEligibility {
  order_number: string;
  order_status: string;
  eligible: boolean;
  reason: string;
}

export interface CancelOrderResponse {
  order_number: string;
  previous_status: string;
  current_status: string;
  message: string;
}

export interface AddressChangeEligibility {
  order_number: string;
  order_status: string;
  eligible: boolean;
  reason: string;
}

export interface AddressChangeRequest {
  recipient_name: string;
  phone: string;
  address_line1: string;
  address_line2: string | null;
  city: string;
  state: string;
  postal_code: string;
  country: string;
  confirmed: boolean;
}

export interface AddressChangeResponse {
  order_number: string;
  message: string;
  updated: boolean;
}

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

export interface ReturnResponse {
  return_id: number;
  order_number: string;
  status: string;
  message: string;
}

const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";

async function handleResponse<T>(response: Response): Promise<T> {
  if (!response.ok) {
    let message = "Something went wrong. Please try again.";

    try {
      const errorData = await response.json();

      if (typeof errorData.detail === "string") {
        message = errorData.detail;
      } else if (Array.isArray(errorData.detail)) {
        message = errorData.detail
          .map((error: { msg?: string }) => error.msg || "Invalid input")
          .join(", ");
      }
    } catch {
      // Keep the fallback error message.
    }

    throw new Error(message);
  }

  return response.json() as Promise<T>;
}

export async function getCustomerOrders(
  customerId: number
): Promise<Order[]> {
  const response = await fetch(
    `${API_BASE_URL}/customers/${customerId}/orders`
  );

  return handleResponse<Order[]>(response);
}

export async function getOrderDetails(
  customerId: number,
  orderNumber: string
): Promise<OrderDetail> {
  const response = await fetch(
    `${API_BASE_URL}/customers/${customerId}/orders/${orderNumber}`
  );

  return handleResponse<OrderDetail>(response);
}

export async function getCancellationEligibility(
  customerId: number,
  orderNumber: string
): Promise<CancellationEligibility> {
  const response = await fetch(
    `${API_BASE_URL}/customers/${customerId}/orders/${orderNumber}/cancellation-eligibility`
  );

  return handleResponse<CancellationEligibility>(response);
}

export async function cancelOrder(
  customerId: number,
  orderNumber: string,
  request: { confirmed: boolean; reason?: string | null }
): Promise<CancelOrderResponse> {
  const response = await fetch(
    `${API_BASE_URL}/customers/${customerId}/orders/${orderNumber}/cancel`,
    {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(request),
    }
  );

  return handleResponse<CancelOrderResponse>(response);
}

export async function getAddressChangeEligibility(
  customerId: number,
  orderNumber: string
): Promise<AddressChangeEligibility> {
  const response = await fetch(
    `${API_BASE_URL}/customers/${customerId}/orders/${orderNumber}/address-change-eligibility`
  );

  return handleResponse<AddressChangeEligibility>(response);
}

export async function updateDeliveryAddress(
  customerId: number,
  orderNumber: string,
  request: AddressChangeRequest
): Promise<AddressChangeResponse> {
  const response = await fetch(
    `${API_BASE_URL}/customers/${customerId}/orders/${orderNumber}/address`,
    {
      method: "PUT",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(request),
    }
  );

  return handleResponse<AddressChangeResponse>(response);
}

export async function getReturnEligibility(
  customerId: number,
  orderNumber: string
): Promise<ReturnEligibility> {
  const response = await fetch(
    `${API_BASE_URL}/customers/${customerId}/orders/${orderNumber}/return-eligibility`
  );

  return handleResponse<ReturnEligibility>(response);
}

export async function createReturn(
  customerId: number,
  orderNumber: string,
  request: CreateReturnRequest
): Promise<ReturnResponse> {
  const response = await fetch(
    `${API_BASE_URL}/customers/${customerId}/orders/${orderNumber}/returns`,
    {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(request),
    }
  );

  return handleResponse<ReturnResponse>(response);
}