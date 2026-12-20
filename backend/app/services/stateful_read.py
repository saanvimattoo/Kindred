from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.schemas.conversation import (
    ConversationState,
    ConversationStage,
    Intent,
)
from app.schemas.extraction import ExtractedInformation

from app.api.routes.orders import get_customer_orders, get_order
from app.api.routes.refunds import get_order_refunds
from app.api.routes.delivery import get_delivery_information

from app.services.shipment_tool import get_shipment_tracking


READ_ONLY_INTENTS = {
    Intent.ORDER_HISTORY,
    Intent.ORDER_DETAILS,
    Intent.TRACK_ORDER,
    Intent.DELIVERY_DELAY,
    Intent.REFUND_STATUS,
    Intent.DELIVERY_INFORMATION,
}


def readable_status(value):
    return str(value).replace("_", " ").capitalize()


def format_date(value):
    if not value:
        return "Not available"

    if isinstance(value, str):
        try:
            value = datetime.fromisoformat(
                value.replace("Z", "+00:00")
            )
        except ValueError:
            return value

    return value.strftime("%d %B %Y")


def is_overdue(value):
    if not value:
        return False

    if isinstance(value, str):
        try:
            value = datetime.fromisoformat(
                value.replace("Z", "+00:00")
            )
        except ValueError:
            return False

    if value.tzinfo is None:
        return None

    return value < datetime.now(timezone.utc)


def complete_read(state):
    state.stage = ConversationStage.COMPLETED
    state.pending_action = None
    state.missing_fields = []
    state.last_error = None
    state.revision += 1


def get_field(obj, key, default=None):
    if isinstance(obj, dict):
        return obj.get(key, default)
    return getattr(obj, key, default)


def show_order_history(customer_id, db):
    orders = get_customer_orders(
        customer_id=customer_id,
        db=db,
    )

    if not orders:
        return "You don't have any orders yet."

    lines = ["Here are your most recent orders:"]

    for order in orders[:10]:
        lines.append(
            f"\nOrder: {order['order_number']}\n"
            f"Placed on: {format_date(order['order_date'])}\n"
            f"Status: {readable_status(order['status'])}\n"
            f"Payment: {readable_status(order['payment_status'])}"
        )

    if len(orders) > 10:
        lines.append("\nShowing your 10 most recent orders.")

    lines.append(
        "\nTell me the order number if you need help "
        "with a particular order."
    )

    return "\n".join(lines)


def spoken_money(value):
    try:
        amount = Decimal(str(value))
    except (InvalidOperation, ValueError):
        return f"{value} rupees"

    if amount == amount.to_integral():
        return f"{amount:,.0f} rupees"

    return f"{amount:,.2f} rupees"


def describe_shipments(order_status, shipments):
    if order_status == "cancelled":
        return "Since it was cancelled, it won't be shipped."

    if not shipments:
        return "It hasn't shipped yet."

    parts = []

    for shipment in shipments:
        status = readable_status(
            get_field(shipment, "status") or "unknown"
        ).lower()
        eta = get_field(shipment, "estimated_delivery_at")
        actual = get_field(shipment, "actual_delivery_at")

        if get_field(shipment, "status") == "delivered":
            parts.append(f"delivered on {format_date(actual)}")
        elif eta:
            parts.append(
                f"{status}, expected by {format_date(eta)}"
            )
        else:
            parts.append(status)

    if len(parts) == 1:
        return f"It has one shipment, {parts[0]}."

    ordinals = ["first", "second", "third", "fourth", "fifth"]
    detail = "; ".join(
        f"the {ordinals[i] if i < len(ordinals) else 'next'} is {part}"
        for i, part in enumerate(parts)
    )

    return f"It's split into {len(parts)} shipments: {detail}."


def show_order_details(customer_id, order_number, db):
    order = get_order(
        customer_id=customer_id,
        order_number=order_number,
        db=db,
    )

    items = get_field(order, "items") or []
    shipments = get_field(order, "shipments") or []
    status = get_field(order, "status")

    lines = [
        f"Order {order_number}, placed on "
        f"{format_date(get_field(order, 'order_date'))}, "
        f"is {readable_status(status).lower()}."
    ]

    item_texts = [
        f"{get_field(item, 'quantity')} "
        f"{get_field(item, 'product_name')} at "
        f"{spoken_money(get_field(item, 'unit_price'))}"
        for item in items
    ]

    if item_texts:
        word = "item" if len(item_texts) == 1 else "items"
        lines.append(
            f"It has {len(item_texts)} {word}: "
            + ", ".join(item_texts) + "."
        )

    lines.append(
        f"The total is {spoken_money(get_field(order, 'total_amount'))}, "
        f"and payment is "
        f"{readable_status(get_field(order, 'payment_status')).lower()}."
    )

    address = ", ".join(
        part
        for part in (
            get_field(order, "delivery_address_line1"),
            get_field(order, "delivery_address_line2"),
            get_field(order, "delivery_city"),
            get_field(order, "delivery_state"),
            get_field(order, "delivery_postal_code"),
        )
        if part
    )

    recipient = get_field(order, "delivery_recipient_name")

    if address:
        lines.append(
            f"It's going to {recipient}, {address}."
            if recipient
            else f"It's going to {address}."
        )

    lines.append(describe_shipments(status, shipments))

    return "\n".join(lines)


def explain_no_shipments(customer_id, order_number, db):
    try:
        order = get_order(
            customer_id=customer_id,
            order_number=order_number,
            db=db,
        )
    except HTTPException:
        return (
            f"No shipment information is available yet "
            f"for order {order_number}."
        )

    status = get_field(order, "status")

    if status == "cancelled":
        return (
            f"Order {order_number} was cancelled, so it won't be "
            f"shipped. I can check the refund status if you'd like."
        )

    if status in ("pending", "confirmed", "processing"):
        return (
            f"Order {order_number} hasn't shipped yet. It's "
            f"{readable_status(status).lower()} and being prepared. "
            f"Tracking will be available once it ships."
        )

    return (
        f"No shipment information is available yet "
        f"for order {order_number}."
    )


def show_tracking(customer_id, order_number, db, check_delay=False):
    result = get_shipment_tracking(
        db=db,
        customer_id=customer_id,
        order_number=order_number,
    )

    if not result["success"]:
        raise HTTPException(
            status_code=404,
            detail=result["error"],
        )

    shipments = result["shipments"]

    if not shipments:
        return explain_no_shipments(customer_id, order_number, db)

    lines = [f"Shipment information for order {order_number}:"]

    for index, shipment in enumerate(shipments, start=1):

        status = shipment.get(
            "status",
            shipment.get("shipment_status", "unknown"),
        )

        eta = shipment.get("estimated_delivery_at")
        actual = shipment.get("actual_delivery_at")

        lines.append(
            f"\nShipment {index}\n"
            f"Status: {readable_status(status)}\n"
            f"Carrier: {shipment.get('carrier') or 'Not available'}\n"
            f"Tracking number: "
            f"{shipment.get('tracking_number') or 'Not available'}"
        )

        if status == "delivered":
            lines.append(
                f"Delivered on: {format_date(actual)}"
            )
        else:
            lines.append(
                f"Estimated delivery: {format_date(eta)}"
            )

        events = shipment.get("tracking_events") or []

        if events:
            latest = max(
                events,
                key=lambda event: str(
                    event.get("occurred_at") or ""
                ),
            )

            if latest.get("description"):
                lines.append(
                    f"Latest update: {latest['description']}"
                )

            if latest.get("location"):
                lines.append(
                    f"Location: {latest['location']}"
                )

        if check_delay:
            if status == "delivered":
                lines.append(
                    "This shipment has already been delivered."
                )

            elif status in ("cancelled", "canceled", "returned"):
                lines.append(
                    "This shipment is no longer in active delivery."
                )

            elif not eta:
                lines.append(
                    "There is no estimated delivery date, "
                    "so I cannot determine whether it is delayed."
                )

            elif is_overdue(eta) is True:
                lines.append(
                    "This shipment has passed its estimated "
                    "delivery time. I'm sorry about the delay. "
                    "You can request customer support for "
                    "further assistance."
                )

            elif is_overdue(eta) is None:
                lines.append(
                    "The delivery time zone is unavailable, "
                    "so I cannot reliably determine the delay."
                )

            else:
                lines.append(
                    "The estimated delivery time has not passed yet."
                )

    return "\n".join(lines)


def show_refunds(customer_id, order_number, db):
    refunds = get_order_refunds(
        customer_id=customer_id,
        order_number=order_number,
        db=db,
    )

    if not refunds:
        return (
            f"No refund records are currently available "
            f"for order {order_number}."
        )

    lines = [f"Refund information for order {order_number}:"]

    for refund in refunds:
        lines.append(
            f"\nRefund ID: {refund.refund_id}\n"
            f"Status: {readable_status(refund.status)}\n"
            f"Initiated on: {format_date(refund.initiated_at)}"
        )

        amount = getattr(refund, "amount", None)

        if amount is None:
            amount = getattr(refund, "refund_amount", None)

        if amount is not None:
            lines.append(f"Refund amount: {amount}")

        completed_at = getattr(refund, "completed_at", None)

        if completed_at:
            lines.append(
                f"Completed on: {format_date(completed_at)}"
            )

    return "\n".join(lines)


def show_delivery_information(customer_id, order_number, db):
    shipments = get_delivery_information(
        customer_id=customer_id,
        order_number=order_number,
        db=db,
    )

    if not shipments:
        return (
            f"No delivery information is available "
            f"for order {order_number}."
        )

    lines = [f"Delivery information for order {order_number}:"]

    for index, shipment in enumerate(shipments, start=1):

        lines.append(
            f"\nShipment {index}\n"
            f"Status: "
            f"{readable_status(shipment['shipment_status'])}\n"
            f"Carrier: {shipment['carrier'] or 'Not available'}"
        )

        actual = shipment.get("actual_delivery_at")

        if actual:
            lines.append(
                f"Delivered on: {format_date(actual)}"
            )
        else:
            lines.append(
                f"Estimated delivery: "
                f"{format_date(shipment.get('estimated_delivery_at'))}"
            )

        confirmation = shipment.get("delivery_confirmation")

        if confirmation:

            if confirmation.get("description"):
                lines.append(
                    f"Delivery update: {confirmation['description']}"
                )

            if confirmation.get("location"):
                lines.append(
                    f"Delivery location: {confirmation['location']}"
                )

        else:
            lines.append(
                "No delivery confirmation event is available."
            )

    return "\n".join(lines)


def handle_read_workflow(
    state: ConversationState,
    extracted: ExtractedInformation,
    db: Session,
) -> str:

    if extracted.order_number:
        state.order_number = extracted.order_number

    if state.intent == Intent.ORDER_HISTORY:

        reply = show_order_history(
            customer_id=state.customer_id,
            db=db,
        )

        complete_read(state)
        return reply

    if not state.order_number:
        state.stage = ConversationStage.COLLECTING
        state.missing_fields = ["order_number"]
        state.revision += 1

        return "Could you tell me your order number?"

    try:

        if state.intent == Intent.ORDER_DETAILS:
            reply = show_order_details(
                state.customer_id,
                state.order_number,
                db,
            )

        elif state.intent == Intent.TRACK_ORDER:
            reply = show_tracking(
                state.customer_id,
                state.order_number,
                db,
            )

        elif state.intent == Intent.DELIVERY_DELAY:
            reply = show_tracking(
                state.customer_id,
                state.order_number,
                db,
                check_delay=True,
            )

        elif state.intent == Intent.REFUND_STATUS:
            reply = show_refunds(
                state.customer_id,
                state.order_number,
                db,
            )

        elif state.intent == Intent.DELIVERY_INFORMATION:
            reply = show_delivery_information(
                state.customer_id,
                state.order_number,
                db,
            )

        else:
            raise ValueError("Unsupported read-only intent.")

    except HTTPException as exc:

        if exc.status_code != 404:
            raise

        state.order_number = None
        state.stage = ConversationStage.COLLECTING
        state.missing_fields = ["order_number"]
        state.last_error = str(exc.detail)
        state.revision += 1

        return (
            "I couldn't find that order in your account. "
            "Could you check the order number?"
        )

    complete_read(state)

    return reply