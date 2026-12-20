
import { useCallback, useEffect, useState } from "react";
import "./App.css";
import "./OrderDetails.css";
import ReturnRequestPanel from "./ReturnRequestPanel";
import SupportTickets from "./SupportTickets";
import VoiceAssistant from "./VoiceAssistant";
import {
  getCustomerOrders,
  getOrderDetails,
  getCancellationEligibility,
  cancelOrder,
  getAddressChangeEligibility,
  updateDeliveryAddress,
  type Order,
  type OrderDetail,
  type CancellationEligibility,
  type AddressChangeEligibility,
  type AddressChangeRequest,
} from "./api/orders";

type Page = "Home" | "My orders" | "Conversations";
type OrderStatus =
  | "Processing"
  | "Shipped"
  | "In transit"
  | "Delayed"
  | "Delivered"
  | "Cancelled";
type OrderFilter = "All" | "In progress" | "Delivered" | "Cancelled";
type AddressForm = Omit<AddressChangeRequest, "confirmed">;

const CUSTOMER_ID = 4;

const navigation: Page[] = ["Home", "My orders", "Conversations"];

function getDisplayStatus(order: Order): OrderStatus {
  if (order.status === "cancelled") return "Cancelled";
  if (order.status === "delivered") return "Delivered";

  if (order.shipment_statuses.includes("delayed")) return "Delayed";
  if (order.shipment_statuses.includes("in_transit")) return "In transit";
  if (order.status === "shipped") return "Shipped";

  return "Processing";
}

function formatCurrency(amount: string): string {
  return new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    maximumFractionDigits: 0,
  }).format(Number(amount));
}

function formatDate(date: string): string {
  return new Intl.DateTimeFormat("en-IN", {
    day: "numeric",
    month: "short",
    year: "numeric",
  }).format(new Date(date));
}

function formatDateTime(date: string): string {
  return new Intl.DateTimeFormat("en-IN", {
    day: "numeric",
    month: "short",
    year: "numeric",
    hour: "numeric",
    minute: "2-digit",
  }).format(new Date(date));
}

function formatLabel(value: string): string {
  return value
    .replaceAll("_", " ")
    .replace(/\b\w/g, (letter) => letter.toUpperCase());
}

function getShipmentDescription(order: Order): string {
  if (order.shipment_statuses.length === 0) {
    return "No shipment information yet";
  }

  const statuses = order.shipment_statuses.map((status) =>
    status.replaceAll("_", " ")
  );

  return `Shipment: ${statuses.join(", ")}`;
}

function getOrderColor(status: OrderStatus): string {
  if (status === "Cancelled" || status === "Delayed") return "peach";
  if (status === "Delivered") return "sage";
  return "blue";
}

function App() {
  const [activeNav, setActiveNav] = useState<Page>("Home");
  const [isVoicePanelOpen, setIsVoicePanelOpen] = useState(false);

  const [orderFilter, setOrderFilter] = useState<OrderFilter>("All");
  const [expandedOrder, setExpandedOrder] = useState<number | null>(null);

  const [orders, setOrders] = useState<Order[]>([]);
  const [isLoadingOrders, setIsLoadingOrders] = useState(true);
  const [ordersError, setOrdersError] = useState<string | null>(null);

  const [orderDetails, setOrderDetails] = useState<
    Record<number, OrderDetail>
  >({});
  const [detailLoadingId, setDetailLoadingId] = useState<number | null>(
    null
  );
  const [detailErrors, setDetailErrors] = useState<Record<number, string>>(
    {}
  );

  // Cancellation state.
  const [cancellationEligibility, setCancellationEligibility] = useState<
    Record<number, CancellationEligibility>
  >({});
  const [cancellationErrors, setCancellationErrors] = useState<
    Record<number, string>
  >({});
  const [cancellationMessages, setCancellationMessages] = useState<
    Record<number, string>
  >({});
  const [checkingCancellationId, setCheckingCancellationId] = useState<
    number | null
  >(null);
  const [cancellingOrderId, setCancellingOrderId] = useState<number | null>(
    null
  );
  const [confirmCancellationId, setConfirmCancellationId] = useState<
    number | null
  >(null);

  // Address-change state, maintained separately for each order.
  const [addressEligibility, setAddressEligibility] = useState<
    Record<number, AddressChangeEligibility>
  >({});
  const [addressDrafts, setAddressDrafts] = useState<
    Record<number, AddressForm>
  >({});
  const [addressErrors, setAddressErrors] = useState<
    Record<number, string>
  >({});
  const [addressMessages, setAddressMessages] = useState<
    Record<number, string>
  >({});
  const [addressCompleted, setAddressCompleted] = useState<
    Record<number, boolean>
  >({});
  const [checkingAddressId, setCheckingAddressId] = useState<number | null>(
    null
  );
  const [updatingAddressId, setUpdatingAddressId] = useState<number | null>(
    null
  );
  const [confirmAddressId, setConfirmAddressId] = useState<number | null>(
    null
  );

  const loadOrders = useCallback(async () => {
    setIsLoadingOrders(true);
    setOrdersError(null);

    try {
      const customerOrders = await getCustomerOrders(CUSTOMER_ID);
      setOrders(customerOrders);
    } catch (error) {
      setOrdersError(
        error instanceof Error
          ? error.message
          : "Something went wrong while loading your orders."
      );
    } finally {
      setIsLoadingOrders(false);
    }
  }, []);

  useEffect(() => {
    void loadOrders();
  }, [loadOrders]);

  async function toggleOrderDetails(order: Order) {
    if (expandedOrder === order.order_id) {
      setExpandedOrder(null);
      return;
    }

    setExpandedOrder(order.order_id);

    if (orderDetails[order.order_id]) {
      return;
    }

    await loadOrderDetails(order);
  }

  async function loadOrderDetails(order: Order) {
    setDetailLoadingId(order.order_id);

    setDetailErrors((previous) => {
      const updated = { ...previous };
      delete updated[order.order_id];
      return updated;
    });

    try {
      const details = await getOrderDetails(
        CUSTOMER_ID,
        order.order_number
      );

      setOrderDetails((previous) => ({
        ...previous,
        [order.order_id]: details,
      }));
    } catch (error) {
      setDetailErrors((previous) => ({
        ...previous,
        [order.order_id]:
          error instanceof Error
            ? error.message
            : "Unable to load order details.",
      }));
    } finally {
      setDetailLoadingId((current) =>
        current === order.order_id ? null : current
      );
    }
  }

  // Check whether an order is eligible for cancellation.
  async function checkCancellation(order: OrderDetail) {
    const orderId = order.order_id;

    setCheckingCancellationId(orderId);

    setCancellationErrors((previous) => {
      const updated = { ...previous };
      delete updated[orderId];
      return updated;
    });

    try {
      const eligibility = await getCancellationEligibility(
        CUSTOMER_ID,
        order.order_number
      );

      setCancellationEligibility((previous) => ({
        ...previous,
        [orderId]: eligibility,
      }));

      if (eligibility.eligible) {
        setConfirmCancellationId(orderId);
      } else {
        setConfirmCancellationId(null);
      }
    } catch (error) {
      setCancellationErrors((previous) => ({
        ...previous,
        [orderId]:
          error instanceof Error
            ? error.message
            : "Unable to check cancellation eligibility.",
      }));
    } finally {
      setCheckingCancellationId((current) =>
        current === orderId ? null : current
      );
    }
  }

  // Execute cancellation only after the customer confirms.
  async function handleCancelOrder(order: OrderDetail) {
    const orderId = order.order_id;

    setCancellingOrderId(orderId);

    setCancellationErrors((previous) => {
      const updated = { ...previous };
      delete updated[orderId];
      return updated;
    });

    try {
      const result = await cancelOrder(
        CUSTOMER_ID,
        order.order_number,
        { confirmed: true }
      );
      setOrderDetails((previous) => ({
        ...previous,
        [orderId]: {
          ...previous[orderId],
          status: result.current_status,
        },
      }));

      setOrders((previous) =>
        previous.map((item) =>
          item.order_id === orderId
            ? { ...item, status: result.current_status }
            : item
        )
      );

      setCancellationMessages((previous) => ({
        ...previous,
        [orderId]: result.message || "Your order has been cancelled.",
      }));

      setConfirmCancellationId(null);
      setCancellationEligibility((previous) => {
        const updated = { ...previous };
        delete updated[orderId];
        return updated;
      });
    } catch (error) {
      setCancellationErrors((previous) => ({
        ...previous,
        [orderId]:
          error instanceof Error
            ? error.message
            : "Unable to cancel this order. Please try again.",
      }));

      setConfirmCancellationId(null);

      setCancellationEligibility((previous) => {
        const updated = { ...previous };
        delete updated[orderId];
        return updated;
      });
    } finally {
      setCancellingOrderId((current) =>
        current === orderId ? null : current
      );
    }
  }

  // Check whether the delivery address can still be changed.
  async function checkAddressEligibility(order: OrderDetail) {
    const orderId = order.order_id;

    setCheckingAddressId(orderId);

    setAddressErrors((previous) => {
      const updated = { ...previous };
      delete updated[orderId];
      return updated;
    });

    setAddressCompleted((previous) => ({
      ...previous,
      [orderId]: false,
    }));

    try {
      const result = await getAddressChangeEligibility(
        CUSTOMER_ID,
        order.order_number
      );

      setAddressEligibility((previous) => ({
        ...previous,
        [orderId]: result,
      }));

      if (result.eligible) {
        setAddressDrafts((previous) => ({
          ...previous,
          [orderId]: {
            recipient_name: order.delivery_recipient_name,
            phone: order.delivery_phone,
            address_line1: order.delivery_address_line1,
            address_line2: order.delivery_address_line2,
            city: order.delivery_city,
            state: order.delivery_state,
            postal_code: order.delivery_postal_code,
            country: order.delivery_country,
          },
        }));
      }
    } catch (error) {
      setAddressErrors((previous) => ({
        ...previous,
        [orderId]:
          error instanceof Error
            ? error.message
            : "Unable to check address-change eligibility.",
      }));
    } finally {
      setCheckingAddressId((current) =>
        current === orderId ? null : current
      );
    }
  }

  // Update one field in the selected order's address draft.
  function updateAddressDraft(
    orderId: number,
    field: keyof AddressForm,
    value: string
  ) {
    setAddressDrafts((previous) => ({
      ...previous,
      [orderId]: {
        ...previous[orderId],
        [field]: value,
      },
    }));
  }

  // Validate the draft before showing the confirmation step.
  function reviewAddress(orderId: number) {
    const draft = addressDrafts[orderId];

    if (!draft) return;

    const requiredFields: (keyof AddressForm)[] = [
      "recipient_name",
      "phone",
      "address_line1",
      "city",
      "state",
      "postal_code",
      "country",
    ];

    const hasMissingField = requiredFields.some(
      (field) => !String(draft[field] ?? "").trim()
    );

    if (hasMissingField) {
      setAddressErrors((previous) => ({
        ...previous,
        [orderId]: "Please complete all required address fields.",
      }));
      return;
    }

    setAddressErrors((previous) => {
      const updated = { ...previous };
      delete updated[orderId];
      return updated;
    });

    setConfirmAddressId(orderId);
  }

  // Submit the new address only after the customer reviews and confirms it.
  async function handleAddressUpdate(order: OrderDetail) {
    const orderId = order.order_id;
    const draft = addressDrafts[orderId];

    if (!draft) return;

    setUpdatingAddressId(orderId);

    setAddressErrors((previous) => {
      const updated = { ...previous };
      delete updated[orderId];
      return updated;
    });

    try {
      const result = await updateDeliveryAddress(
        CUSTOMER_ID,
        order.order_number,
        {
          ...draft,
          recipient_name: draft.recipient_name.trim(),
          phone: draft.phone.trim(),
          address_line1: draft.address_line1.trim(),
          address_line2: draft.address_line2?.trim() || null,
          city: draft.city.trim(),
          state: draft.state.trim(),
          postal_code: draft.postal_code.trim(),
          country: draft.country.trim(),
          confirmed: true,
        }
      );

      if (!result.updated) {
        throw new Error(
          result.message || "The delivery address was not updated."
        );
      }

      const refreshedDetails = await getOrderDetails(
        CUSTOMER_ID,
        order.order_number
      );

      setOrderDetails((previous) => ({
        ...previous,
        [orderId]: refreshedDetails,
      }));

      setAddressMessages((previous) => ({
        ...previous,
        [orderId]: result.message,
      }));

      setAddressEligibility((previous) => {
        const updated = { ...previous };
        delete updated[orderId];
        return updated;
      });

      setAddressDrafts((previous) => {
        const updated = { ...previous };
        delete updated[orderId];
        return updated;
      });

      setAddressCompleted((previous) => ({
        ...previous,
        [orderId]: true,
      }));

      setConfirmAddressId(null);
    } catch (error) {
      setAddressErrors((previous) => ({
        ...previous,
        [orderId]:
          error instanceof Error
            ? error.message
            : "Unable to update the delivery address. Please try again.",
      }));

      setAddressEligibility((previous) => {
        const updated = { ...previous };
        delete updated[orderId];
        return updated;
      });

      setConfirmAddressId(null);
    } finally {
      setUpdatingAddressId((current) =>
        current === orderId ? null : current
      );
    }
  }

  const ordersWithDisplayStatus = orders.map((order) => ({
    ...order,
    displayStatus: getDisplayStatus(order),
  }));

  const filteredOrders = ordersWithDisplayStatus.filter((order) => {
    if (orderFilter === "All") return true;

    if (orderFilter === "In progress") {
      return ["Processing", "Shipped", "In transit", "Delayed"].includes(
        order.displayStatus
      );
    }

    return order.displayStatus === orderFilter;
  });

  function statusClass(status: OrderStatus) {
    return status.toLowerCase().replaceAll(" ", "-");
  }

  function renderOrdersMessage() {
    if (isLoadingOrders) {
      return (
        <div className="empty-state">
          <span>✳</span>
          <h3>Getting your orders...</h3>
          <p>Just a moment while we fetch your latest order information.</p>
        </div>
      );
    }

    if (ordersError) {
      return (
        <div className="empty-state">
          <span>✿</span>
          <h3>We couldn't load your orders</h3>
          <p>{ordersError}</p>
          <button className="text-button" onClick={() => void loadOrders()}>
            Try again ↻
          </button>
        </div>
      );
    }

    if (orders.length === 0) {
      return (
        <div className="empty-state">
          <span>✿</span>
          <h3>No orders yet</h3>
          <p>Your orders will appear here once you make a purchase.</p>
        </div>
      );
    }

    return null;
  }

  function renderOrderDetails(details: OrderDetail) {
    const orderId = details.order_id;
    const eligibility = cancellationEligibility[orderId];
    const addressCanBeChanged = ["pending", "confirmed", "processing"].includes(
      details.status
    );
    const addressCheck = addressEligibility[orderId];
    const addressDraft = addressDrafts[orderId];

    return (
      <div className="order-detail-content">
        <section className="detail-section">
          <div className="detail-section-heading">
            <div>
              <span className="detail-eyebrow">WHAT YOU ORDERED</span>
              <h3>Items in this order</h3>
            </div>
            <span className="detail-count">
              {details.items.length}{" "}
              {details.items.length === 1 ? "item" : "items"}
            </span>
          </div>

          <div className="detail-items-list">
            {details.items.map((item) => (
              <div className="detail-item" key={item.order_item_id}>
                <div className="detail-item-icon">▤</div>
                <div className="detail-item-info">
                  <strong>{item.product_name}</strong>
                  <span>SKU: {item.sku}</span>
                  <small>Quantity: {item.quantity}</small>
                </div>
                <strong className="detail-item-price">
                  {formatCurrency(item.unit_price)}
                </strong>
              </div>
            ))}
          </div>
        </section>

        <ReturnRequestPanel
          customerId={CUSTOMER_ID}
          orderNumber={details.order_number}
          orderStatus={details.status}
          items={details.items.map((item) => ({
            order_item_id: item.order_item_id,
            name: item.product_name,
            quantity: item.quantity,
          }))}
        />

        <div className="detail-two-column">
          <section className="detail-section detail-address">
            <span className="detail-eyebrow">DELIVERY ADDRESS</span>
            <h3>Delivering to</h3>
            <strong>{details.delivery_recipient_name}</strong>
            <p>
              {details.delivery_address_line1}
              {details.delivery_address_line2 && (
                <>
                  <br />
                  {details.delivery_address_line2}
                </>
              )}
              <br />
              {details.delivery_city}, {details.delivery_state}
              <br />
              {details.delivery_postal_code}, {details.delivery_country}
            </p>
            <span className="detail-muted">
              Phone: {details.delivery_phone}
            </span>
          </section>

          <section className="detail-section detail-payment">
            <span className="detail-eyebrow">PAYMENT</span>
            <h3>Payment summary</h3>
            <div className="detail-meta-row">
              <span>Payment status</span>
              <strong>{formatLabel(details.payment_status)}</strong>
            </div>
            <div className="detail-meta-row">
              <span>Order total</span>
              <strong>{formatCurrency(details.total_amount)}</strong>
            </div>
          </section>
        </div>

        {addressCanBeChanged && (
          <section className="address-change-section">
            <span className="detail-eyebrow">DELIVERY OPTIONS</span>
            <h3>Need to change your address?</h3>
            <p className="address-change-description">
              You can request a different delivery address while your order
              is being prepared.
            </p>

            {!addressCheck && !addressCompleted[orderId] && (
              <button
                className="text-button"
                onClick={() => void checkAddressEligibility(details)}
                disabled={
                  checkingAddressId === orderId ||
                  updatingAddressId === orderId
                }
              >
                {checkingAddressId === orderId
                  ? "Checking..."
                  : "Check address-change options →"}
              </button>
            )}

            {addressCheck && !addressCheck.eligible && (
              <div className="address-change-info">
                <p>{addressCheck.reason}</p>
              </div>
            )}

            {addressCheck?.eligible &&
              addressDraft &&
              confirmAddressId !== orderId && (
                <div className="address-form">
                  <label>
                    Recipient name
                    <input
                      type="text"
                      value={addressDraft.recipient_name}
                      maxLength={150}
                      onChange={(event) =>
                        updateAddressDraft(
                          orderId,
                          "recipient_name",
                          event.target.value
                        )
                      }
                    />
                  </label>

                  <label>
                    Phone number
                    <input
                      type="tel"
                      value={addressDraft.phone}
                      maxLength={20}
                      onChange={(event) =>
                        updateAddressDraft(
                          orderId,
                          "phone",
                          event.target.value
                        )
                      }
                    />
                  </label>

                  <label>
                    Address line 1
                    <input
                      type="text"
                      value={addressDraft.address_line1}
                      maxLength={255}
                      onChange={(event) =>
                        updateAddressDraft(
                          orderId,
                          "address_line1",
                          event.target.value
                        )
                      }
                    />
                  </label>

                  <label>
                    Address line 2 (optional)
                    <input
                      type="text"
                      value={addressDraft.address_line2 ?? ""}
                      maxLength={255}
                      onChange={(event) =>
                        updateAddressDraft(
                          orderId,
                          "address_line2",
                          event.target.value
                        )
                      }
                    />
                  </label>

                  <div className="address-form-row">
                    <label>
                      City
                      <input
                        type="text"
                        value={addressDraft.city}
                        maxLength={100}
                        onChange={(event) =>
                          updateAddressDraft(
                            orderId,
                            "city",
                            event.target.value
                          )
                        }
                      />
                    </label>

                    <label>
                      State
                      <input
                        type="text"
                        value={addressDraft.state}
                        maxLength={100}
                        onChange={(event) =>
                          updateAddressDraft(
                            orderId,
                            "state",
                            event.target.value
                          )
                        }
                      />
                    </label>
                  </div>

                  <div className="address-form-row">
                    <label>
                      Postal code
                      <input
                        type="text"
                        value={addressDraft.postal_code}
                        maxLength={20}
                        onChange={(event) =>
                          updateAddressDraft(
                            orderId,
                            "postal_code",
                            event.target.value
                          )
                        }
                      />
                    </label>

                    <label>
                      Country
                      <input
                        type="text"
                        value={addressDraft.country}
                        maxLength={100}
                        onChange={(event) =>
                          updateAddressDraft(
                            orderId,
                            "country",
                            event.target.value
                          )
                        }
                      />
                    </label>
                  </div>

                  <button
                    className="address-review-button"
                    onClick={() => reviewAddress(orderId)}
                  >
                    Review new address →
                  </button>
                </div>
              )}

            {confirmAddressId === orderId && addressDraft && (
              <div className="address-confirmation">
                <h4>Please confirm your new delivery address</h4>
                <strong>{addressDraft.recipient_name}</strong>
                <p>
                  {addressDraft.address_line1}
                  {addressDraft.address_line2 && (
                    <>
                      <br />
                      {addressDraft.address_line2}
                    </>
                  )}
                  <br />
                  {addressDraft.city}, {addressDraft.state}
                  <br />
                  {addressDraft.postal_code}, {addressDraft.country}
                  <br />
                  Phone: {addressDraft.phone}
                </p>

                <div className="address-change-actions">
                  <button
                    className="address-confirm-button"
                    onClick={() => void handleAddressUpdate(details)}
                    disabled={updatingAddressId === orderId}
                  >
                    {updatingAddressId === orderId
                      ? "Updating..."
                      : "Confirm address change"}
                  </button>

                  <button
                    className="address-cancel-button"
                    onClick={() => setConfirmAddressId(null)}
                    disabled={updatingAddressId === orderId}
                  >
                    Go back
                  </button>
                </div>
              </div>
            )}

            {addressErrors[orderId] && (
              <div className="address-change-error">
                <p>{addressErrors[orderId]}</p>
                {!addressCheck && (
                  <button
                    className="text-button"
                    onClick={() => void checkAddressEligibility(details)}
                  >
                    Check again ↻
                  </button>
                )}
              </div>
            )}

            {addressMessages[orderId] && (
              <div className="address-change-success">
                {addressMessages[orderId]}
              </div>
            )}

            {addressCompleted[orderId] && (
              <button
                className="text-button address-another-button"
                onClick={() => {
                  setAddressMessages((previous) => {
                    const updated = { ...previous };
                    delete updated[orderId];
                    return updated;
                  });
                  void checkAddressEligibility(details);
                }}
              >
                Change address again →
              </button>
            )}
          </section>
        )}

        <section className="detail-section detail-shipments">
          <div className="detail-section-heading">
            <div>
              <span className="detail-eyebrow">ON ITS WAY</span>
              <h3>Shipment updates</h3>
            </div>
          </div>

          {details.shipments.length === 0 ? (
            <p className="detail-muted">
              Shipment information isn't available for this order yet.
            </p>
          ) : (
            details.shipments.map((shipment) => (
              <div className="shipment-card" key={shipment.shipment_id}>
                <div className="shipment-card-top">
                  <div>
                    <span className="detail-muted">CARRIER</span>
                    <strong>{shipment.carrier}</strong>
                  </div>
                  <span className="shipment-status">
                    {formatLabel(shipment.status)}
                  </span>
                </div>

                <div className="shipment-tracking">
                  <span>Tracking number</span>
                  <strong>{shipment.tracking_number}</strong>
                </div>

                {shipment.estimated_delivery_at && (
                  <div className="shipment-estimate">
                    <span>Estimated delivery</span>
                    <strong>
                      {formatDate(shipment.estimated_delivery_at)}
                    </strong>
                  </div>
                )}

                {shipment.actual_delivery_at && (
                  <div className="shipment-estimate">
                    <span>Delivered on</span>
                    <strong>
                      {formatDateTime(shipment.actual_delivery_at)}
                    </strong>
                  </div>
                )}

                <div className="tracking-timeline">
                  <h4>Tracking history</h4>

                  {shipment.tracking_events.length === 0 ? (
                    <p className="detail-muted">
                      No tracking events have been recorded yet.
                    </p>
                  ) : (
                    shipment.tracking_events.map((event) => (
                      <div className="tracking-event" key={event.event_id}>
                        <span className="tracking-event-dot" />
                        <div className="tracking-event-info">
                          <strong>{formatLabel(event.status)}</strong>
                          <p>{event.description}</p>
                          {event.location && (
                            <span>{event.location}</span>
                          )}
                          <small>{formatDateTime(event.occurred_at)}</small>
                        </div>
                      </div>
                    ))
                  )}
                </div>
              </div>
            ))
          )}
        </section>

        {details.status === "processing" && (
          <section className="cancellation-section">
            <span className="detail-eyebrow">ORDER OPTIONS</span>
            <h3>Cancel this order</h3>

            {!eligibility && (
              <button
                className="text-button"
                onClick={() => void checkCancellation(details)}
                disabled={
                  checkingCancellationId === orderId ||
                  cancellingOrderId === orderId
                }
              >
                {checkingCancellationId === orderId
                  ? "Checking..."
                  : "Check cancellation options →"}
              </button>
            )}

            {eligibility && !eligibility.eligible && (
              <div className="cancellation-info">
                <p>
                  {eligibility.reason ||
                    "This order is not eligible for cancellation."}
                </p>
              </div>
            )}

            {eligibility?.eligible &&
              confirmCancellationId === orderId && (
                <div className="cancellation-confirmation">
                  <p>
                    Are you sure you want to cancel this order? This action
                    cannot be undone.
                  </p>

                  <div className="cancellation-actions">
                    <button
                      className="cancel-confirm-button"
                      onClick={() => void handleCancelOrder(details)}
                      disabled={cancellingOrderId === orderId}
                    >
                      {cancellingOrderId === orderId
                        ? "Cancelling..."
                        : "Yes, cancel order"}
                    </button>

                    <button
                      className="cancel-keep-button"
                      onClick={() => setConfirmCancellationId(null)}
                      disabled={cancellingOrderId === orderId}
                    >
                      Keep order
                    </button>
                  </div>
                </div>
              )}

            {cancellationErrors[orderId] && (
              <div className="cancellation-error">
                <p>{cancellationErrors[orderId]}</p>
                <button
                  className="text-button"
                  onClick={() => void checkCancellation(details)}
                >
                  Try again ↻
                </button>
              </div>
            )}
          </section>
        )}

        {cancellationMessages[orderId] && (
          <div className="cancellation-success">
            {cancellationMessages[orderId]}
          </div>
        )}

        <div className="detail-help">
          <p>
            Need help with this order? Start a conversation and our support
            assistant can help you with it.
          </p>
          <button
            className="text-button"
            onClick={() => setActiveNav("Conversations")}
          >
            Get help with this order ↗
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="app-layout">
      <aside className="sidebar">
        <a
          className="brand"
          href="#"
          onClick={(event) => {
            event.preventDefault();
            setActiveNav("Home");
          }}
        >
          <span className="brand-mark">✳</span>
          <span>
            kindred<span className="brand-dot">.</span>
          </span>
        </a>

        <p className="sidebar-label">YOUR SPACE</p>

        <nav className="navigation">
          {navigation.map((item) => (
            <button
              key={item}
              className={`nav-link ${activeNav === item ? "selected" : ""}`}
              onClick={() => setActiveNav(item)}
            >
              <span className="nav-symbol">
                {item === "Home" ? "⌂" : item === "My orders" ? "▤" : "◷"}
              </span>
              {item}
            </button>
          ))}
        </nav>

        <div className="sidebar-note">
          <span>✿</span>
          <p>A little help, whenever you need it.</p>
        </div>

        <div className="user-profile">
          <div className="avatar">A</div>
          <div>
            <strong>Alex Morgan</strong>
            <span>Customer account</span>
          </div>
          <span className="profile-menu">···</span>
        </div>
      </aside>

      <main className="main-area">
        <header className="topbar">
          <div className="breadcrumb">
            YOUR ACCOUNT <span>/</span> {activeNav.toUpperCase()}
          </div>
          <button
            className="help-button"
            onClick={() => setActiveNav("Conversations")}
          >
            Need help? <span>↗</span>
          </button>
        </header>

        {activeNav === "Home" && (
          <>
            <section className="welcome-section">
              <div>
                <p className="eyebrow">A LITTLE HELP GOES A LONG WAY ✳</p>
                <h1>
                  Good to see you, Alex<span>.</span>
                </h1>
                <p className="welcome-description">
                  What can we help you with today? Let's make it easy.
                </p>
              </div>
              <div className="welcome-decoration" aria-hidden="true">
                ✳
              </div>
            </section>

            <section className="main-grid">
              <div className="voice-card">
                <div className="voice-card-top">
                  <span className="small-tag">
                    THE QUICKER WAY TO GET HELP
                  </span>
                  <span className="voice-sparkle">✳</span>
                </div>
                <h2>Just say the word.</h2>
                <p>
                  Order updates, delivery questions, returns — tell us what
                  you need, in your own words.
                </p>
                <button
                  className="voice-button"
                  onClick={() => {
                    setIsVoicePanelOpen(true);
                  }}
                >
                  <span className="mic-symbol">🎙</span>
                  Talk to Kindred
                  <span className="button-arrow">↗</span>
                </button>
                <div className="voice-card-footer">
                  <span className="online-dot" />
                  Here when you need us
                </div>
                <div className="voice-decoration" aria-hidden="true">
                  ✿
                </div>
              </div>

              <div className="orders-card">
                <div className="section-topline">
                  <div>
                    <p className="eyebrow">A QUICK LOOK</p>
                    <h2>Your recent orders</h2>
                  </div>
                  <button
                    className="text-button"
                    onClick={() => setActiveNav("My orders")}
                  >
                    View all ↗
                  </button>
                </div>

                {isLoadingOrders || ordersError || orders.length === 0 ? (
                  renderOrdersMessage()
                ) : (
                  <div className="order-list">
                    {ordersWithDisplayStatus.slice(0, 3).map((order) => (
                      <article className="order-row" key={order.order_id}>
                        <div
                          className={`order-icon ${getOrderColor(order.displayStatus)}`}
                        >
                          ▤
                        </div>
                        <div className="order-info">
                          <strong>{order.order_number}</strong>
                          <span>{formatDate(order.order_date)}</span>
                          <small>{getShipmentDescription(order)}</small>
                        </div>
                        <span
                          className={`status-pill ${statusClass(order.displayStatus)}`}
                        >
                          {order.displayStatus}
                        </span>
                      </article>
                    ))}
                  </div>
                )}
              </div>
            </section>

            <section className="support-section">
              <div className="section-topline support-heading">
                <div>
                  <p className="eyebrow">HERE FOR THE LITTLE THINGS</p>
                  <h2>How can we help?</h2>
                </div>
                <span className="section-flower">✿</span>
              </div>

              <div className="support-grid">
                <button
                  className="support-card lavender"
                  onClick={() => setActiveNav("My orders")}
                >
                  <span className="support-icon">↗</span>
                  <span className="support-title">Track an order</span>
                  <span className="support-description">
                    See where your parcel is.
                  </span>
                  <span className="support-arrow">→</span>
                </button>
                <button
                  className="support-card sage"
                  onClick={() => setActiveNav("Conversations")}
                >
                  <span className="support-icon">↶</span>
                  <span className="support-title">Returns & refunds</span>
                  <span className="support-description">
                    We'll help you sort it out.
                  </span>
                  <span className="support-arrow">→</span>
                </button>
                <button
                  className="support-card butter"
                  onClick={() => setActiveNav("Conversations")}
                >
                  <span className="support-icon">♡</span>
                  <span className="support-title">Something else?</span>
                  <span className="support-description">
                    We're listening.
                  </span>
                  <span className="support-arrow">→</span>
                </button>
              </div>
            </section>
          </>
        )}

        {activeNav === "My orders" && (
          <section className="orders-page">
            <div className="page-heading">
              <p className="eyebrow">YOUR PURCHASES</p>
              <h1>
                Your orders<span>.</span>
              </h1>
              <p className="welcome-description">
                Everything you've ordered, all in one place.
              </p>
            </div>

            <div className="orders-summary">
              <div>
                <span className="summary-number">
                  {isLoadingOrders ? "—" : orders.length}
                </span>
                <span className="summary-label">Total orders</span>
              </div>
              <div>
                <span className="summary-number">
                  {isLoadingOrders
                    ? "—"
                    : ordersWithDisplayStatus.filter((order) =>
                        ["Processing", "Shipped", "In transit", "Delayed"].includes(
                          order.displayStatus
                        )
                      ).length}
                </span>
                <span className="summary-label">In progress</span>
              </div>
              <div>
                <span className="summary-number">
                  {isLoadingOrders
                    ? "—"
                    : ordersWithDisplayStatus.filter(
                        (order) => order.displayStatus === "Delivered"
                      ).length}
                </span>
                <span className="summary-label">Delivered</span>
              </div>
            </div>

            <div className="orders-toolbar">
              <h2>Order history</h2>
              <div className="filter-list">
                {(
                  ["All", "In progress", "Delivered", "Cancelled"] as OrderFilter[]
                ).map((filter) => (
                  <button
                    key={filter}
                    className={`filter-button ${
                      orderFilter === filter ? "active" : ""
                    }`}
                    onClick={() => setOrderFilter(filter)}
                  >
                    {filter}
                  </button>
                ))}
              </div>
            </div>

            {isLoadingOrders || ordersError || orders.length === 0 ? (
              renderOrdersMessage()
            ) : (
              <div className="full-order-list">
                {filteredOrders.map((order) => (
                  <article className="full-order-card" key={order.order_id}>
                    <div className="full-order-top">
                      <div>
                        <span className="order-number-label">
                          ORDER NUMBER
                        </span>
                        <strong>{order.order_number}</strong>
                      </div>
                      <span
                        className={`status-pill ${statusClass(order.displayStatus)}`}
                      >
                        {order.displayStatus}
                      </span>
                    </div>

                    <div className="full-order-bottom">
                      <div
                        className={`order-icon ${getOrderColor(order.displayStatus)}`}
                      >
                        ▤
                      </div>
                      <div className="order-info">
                        <strong>{order.order_number}</strong>
                        <span>{formatDate(order.order_date)}</span>
                      </div>
                      <div className="order-total">
                        <span>ORDER TOTAL</span>
                        <strong>{formatCurrency(order.total_amount)}</strong>
                      </div>
                      <button
                        className="view-order-button"
                        onClick={() => void toggleOrderDetails(order)}
                        aria-expanded={expandedOrder === order.order_id}
                      >
                        {expandedOrder === order.order_id
                          ? "Hide details ↑"
                          : "View details →"}
                      </button>
                    </div>

                    {expandedOrder === order.order_id && (
                      <div className="order-detail-panel">
                        {detailLoadingId === order.order_id && (
                          <div className="detail-loading">
                            <span>✳</span>
                            <p>Gathering your order details...</p>
                          </div>
                        )}

                        {detailErrors[order.order_id] && (
                          <div className="detail-error">
                            <p>{detailErrors[order.order_id]}</p>
                            <button
                              className="text-button"
                              onClick={() => void loadOrderDetails(order)}
                            >
                              Try again ↻
                            </button>
                          </div>
                        )}

                        {orderDetails[order.order_id] &&
                          renderOrderDetails(orderDetails[order.order_id])}
                      </div>
                    )}
                  </article>
                ))}

                {filteredOrders.length === 0 && (
                  <div className="empty-state">
                    <span>✿</span>
                    <h3>No orders in this category</h3>
                    <p>
                      Try another filter to see your order history.
                    </p>
                  </div>
                )}
              </div>
            )}
          </section>
        )}

        {activeNav === "Conversations" && (
          <section className="conversations-page">
            <div className="voice-card conversation-voice-card">
              <div className="voice-card-top">
                <span className="small-tag">TALK TO KINDRED</span>
                <span className="voice-sparkle">✳</span>
              </div>

              <h2>Prefer talking?</h2>
              <p>
                Tell us what you need in your own words. Ask about orders,
                deliveries, returns, or anything else.
              </p>

              <button
                className="voice-button"
                onClick={() => {
                  setIsVoicePanelOpen(true);
                }}
              >
                <span className="mic-symbol">🎙</span>
                Talk to Kindred
                <span className="button-arrow">↗</span>
              </button>

              <div className="voice-card-footer">
                <span className="online-dot" />
                Here when you need us
              </div>
            </div>

            <SupportTickets customerId={CUSTOMER_ID} />
          </section>
        )}

        {isVoicePanelOpen && (
          <div
            className="voice-modal-backdrop"
            onClick={() => setIsVoicePanelOpen(false)}
          >
            <section
              className="voice-modal"
              role="dialog"
              aria-modal="true"
              aria-labelledby="voice-modal-title"
              onClick={(event) => event.stopPropagation()}
            >
              <button
                className="voice-modal-close"
                onClick={() => setIsVoicePanelOpen(false)}
                aria-label="Close voice assistant"
              >
                ×
              </button>

              <span className="voice-modal-decoration">✳</span>

              <p className="eyebrow">YOUR KINDRED ASSISTANT</p>
              <h2 id="voice-modal-title">I'm all ears.</h2>
              <p className="voice-modal-description">
                Ask me about an order, a delivery, a return, or anything else
                you need help with.
              </p>
              <VoiceAssistant
                customerId={CUSTOMER_ID}
                onOrderUpdated={() => {
                  setOrderDetails({});
                  setExpandedOrder(null);
                  setCancellationEligibility({});
                  setAddressEligibility({});
                  setCancellationMessages({});
                  setAddressMessages({});
                  setAddressCompleted({});
                  void loadOrders();
                }}
              />

              <p className="voice-modal-note">
                Powered by local speech recognition, AI and voice synthesis.
              </p>
              <button
                className="voice-modal-secondary"
                onClick={() => {
                  setIsVoicePanelOpen(false);
                  setActiveNav("Conversations");
                }}
              >
                Browse support tickets instead →
              </button>
            </section>
          </div>
        )}

        <footer className="page-footer">
          <span>Made with care.</span>
          <span>✳</span>
        </footer>
      </main>
    </div>
  );
}

export default App;
