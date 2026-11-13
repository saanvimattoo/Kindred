
import { useState } from "react";
import {
  createReturn,
  getReturnEligibility,
  type ReturnItemRequest,
} from "./api/returns";
import "./ReturnRequest.css";

interface ReturnableOrderItem {
  order_item_id: number;
  name: string;
  quantity: number;
}

interface ReturnRequestPanelProps {
  customerId: number;
  orderNumber: string;
  orderStatus: string;
  items: ReturnableOrderItem[];
  onCompleted?: () => void;
}

interface SelectedReturnItem {
  quantity: number;
  reason: "wrong_item" | "defective";
}

export default function ReturnRequestPanel({
  customerId,
  orderNumber,
  orderStatus,
  items,
  onCompleted,
}: ReturnRequestPanelProps) {
  const [isOpen, setIsOpen] = useState(false);
  const [checkingEligibility, setCheckingEligibility] = useState(false);
  const [eligibilityMessage, setEligibilityMessage] = useState("");
  const [isEligible, setIsEligible] = useState(false);

  const [selectedItems, setSelectedItems] = useState<
    Record<number, SelectedReturnItem>
  >({});

  const [showReview, setShowReview] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");
  const [successMessage, setSuccessMessage] = useState("");

  const selectedEntries = Object.entries(selectedItems);
  const selectedCount = selectedEntries.length;

  async function openReturnForm() {
    setIsOpen(true);
    setError("");
    setSuccessMessage("");
    setEligibilityMessage("");
    setCheckingEligibility(true);

    try {
      const result = await getReturnEligibility(customerId, orderNumber);

      setIsEligible(result.eligible);
      setEligibilityMessage(result.reason);
    } catch (err) {
      setIsEligible(false);
      setError(
        err instanceof Error
          ? err.message
          : "Could not check return eligibility.",
      );
    } finally {
      setCheckingEligibility(false);
    }
  }

  function closeReturnForm() {
    setIsOpen(false);
    setShowReview(false);
    setError("");
  }

  function toggleItem(item: ReturnableOrderItem) {
    setSelectedItems((current) => {
      const updated = { ...current };

      if (updated[item.order_item_id]) {
        delete updated[item.order_item_id];
      } else {
        updated[item.order_item_id] = {
          quantity: 1,
          reason: "wrong_item",
        };
      }

      return updated;
    });

    setError("");
  }

  function updateItemQuantity(itemId: number, quantity: number) {
    setSelectedItems((current) => ({
      ...current,
      [itemId]: {
        ...current[itemId],
        quantity,
      },
    }));
  }

  function updateItemReason(
    itemId: number,
    reason: "wrong_item" | "defective",
  ) {
    setSelectedItems((current) => ({
      ...current,
      [itemId]: {
        ...current[itemId],
        reason,
      },
    }));
  }

  function reviewRequest() {
    setError("");

    if (selectedCount === 0) {
      setError("Please select at least one item to return.");
      return;
    }

    for (const [itemId, selection] of selectedEntries) {
      const item = items.find(
        (orderItem) => orderItem.order_item_id === Number(itemId),
      );

      if (
        !item ||
        selection.quantity < 1 ||
        selection.quantity > item.quantity
      ) {
        setError("Please check the return quantities you've selected.");
        return;
      }
    }

    setShowReview(true);
  }

  async function submitReturn() {
    setSubmitting(true);
    setError("");

    const returnItems: ReturnItemRequest[] = selectedEntries.map(
      ([itemId, selection]) => ({
        order_item_id: Number(itemId),
        quantity: selection.quantity,
        reason: selection.reason,
      }),
    );

    try {
      const result = await createReturn(customerId, orderNumber, {
        items: returnItems,
        confirmed: true,
      });

      setSuccessMessage(
        `${result.message} Return reference: #${result.return_id}.`,
      );
      setIsEligible(false);
      setShowReview(false);
      setSelectedItems({});
      onCompleted?.();
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Could not submit your return request.",
      );
    } finally {
      setSubmitting(false);
    }
  }

  if (orderStatus !== "delivered") {
    return null;
  }

  return (
    <section className="return-panel">
      <div className="return-panel-heading">
        <div>
          <h3>Returns</h3>
          <p>Need to return something from this order?</p>
        </div>

        {!successMessage && (
          <button
            className="return-start-button"
            onClick={openReturnForm}
            disabled={checkingEligibility}
          >
            {checkingEligibility
              ? "Checking..."
              : isOpen
                ? "Return options open"
                : "Request a return"}
          </button>
        )}
      </div>

      {successMessage && (
        <div className="return-success" role="status">
          {successMessage}
        </div>
      )}

      {error && (
        <div className="return-error" role="alert">
          {error}
        </div>
      )}

      {isOpen && !successMessage && (
        <div className="return-form">
          {checkingEligibility ? (
            <p className="return-muted">Checking whether this order is eligible...</p>
          ) : (
            <>
              {eligibilityMessage && (
                <p className="return-muted">{eligibilityMessage}</p>
              )}

              {isEligible && !showReview && (
                <>
                  <h4>Select the items you want to return</h4>

                  <div className="return-item-list">
                    {items.map((item) => {
                      const selection = selectedItems[item.order_item_id];

                      return (
                        <div
                          className="return-item"
                          key={item.order_item_id}
                        >
                          <label className="return-item-select">
                            <input
                              type="checkbox"
                              checked={Boolean(selection)}
                              onChange={() => toggleItem(item)}
                            />
                            <span className="return-item-name">
                              {item.name}
                            </span>
                          </label>

                          {selection && (
                            <div className="return-item-options">
                              <label>
                                Quantity
                                <select
                                  value={selection.quantity}
                                  onChange={(event) =>
                                    updateItemQuantity(
                                      item.order_item_id,
                                      Number(event.target.value),
                                    )
                                  }
                                >
                                  {Array.from(
                                    { length: item.quantity },
                                    (_, index) => index + 1,
                                  ).map((quantity) => (
                                    <option
                                      key={quantity}
                                      value={quantity}
                                    >
                                      {quantity}
                                    </option>
                                  ))}
                                </select>
                              </label>

                              <label>
                                Reason
                                <select
                                  value={selection.reason}
                                  onChange={(event) =>
                                    updateItemReason(
                                      item.order_item_id,
                                      event.target.value as
                                        | "wrong_item"
                                        | "defective",
                                    )
                                  }
                                >
                                  <option value="wrong_item">
                                    Wrong item received
                                  </option>
                                  <option value="defective">
                                    Item is defective
                                  </option>
                                </select>
                              </label>
                            </div>
                          )}
                        </div>
                      );
                    })}
                  </div>

                  <div className="return-actions">
                    <button
                      className="return-secondary-button"
                      onClick={closeReturnForm}
                    >
                      Close
                    </button>
                    <button
                      className="return-primary-button"
                      onClick={reviewRequest}
                    >
                      Review return
                    </button>
                  </div>
                </>
              )}

              {isEligible && showReview && (
                <div className="return-review">
                  <h4>Review your return request</h4>
                  <p className="return-muted">
                    Check the items, quantities and reasons before confirming.
                  </p>

                  <ul>
                    {selectedEntries.map(([itemId, selection]) => {
                      const item = items.find(
                        (orderItem) =>
                          orderItem.order_item_id === Number(itemId),
                      );

                      return (
                        <li key={itemId}>
                          <strong>{item?.name ?? "Order item"}</strong>
                          <span>Quantity: {selection.quantity}</span>
                          <span>
                            Reason:{" "}
                            {selection.reason === "wrong_item"
                              ? "Wrong item received"
                              : "Item is defective"}
                          </span>
                        </li>
                      );
                    })}
                  </ul>

                  <p className="return-confirmation-note">
                    By confirming, you are submitting a return request.
                    This does not mean your refund has been issued.
                  </p>

                  <div className="return-actions">
                    <button
                      className="return-secondary-button"
                      onClick={() => setShowReview(false)}
                      disabled={submitting}
                    >
                      Go back
                    </button>
                    <button
                      className="return-primary-button"
                      onClick={submitReturn}
                      disabled={submitting}
                    >
                      {submitting
                        ? "Submitting..."
                        : "Confirm return request"}
                    </button>
                  </div>
                </div>
              )}
            </>
          )}
        </div>
      )}
    </section>
  );
}
