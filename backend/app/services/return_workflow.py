import re

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.services.return_tool import get_returnable_items
from app.api.routes.returns import create_return
from app.schemas.returns import ReturnRequest, ReturnItemRequest


RETURN_TERMS = (
    "return",
    "send back",
    "wrong item",
    "defective",
    "damaged",
    "broken",
)

DETAILS_MARKER = "Please provide the return details"
CONFIRMATION_MARKER = "Please confirm this return"


def is_return_request(message: str) -> bool:
    return any(
        re.search(r"\b" + re.escape(term) + r"\b", message.lower())
        for term in RETURN_TERMS
    )


def latest_assistant_message(messages: list[dict]) -> str:
    for message in reversed(messages[:-1]):
        if message["role"] == "assistant":
            return message["content"]
    return ""


def has_pending_return(messages: list[dict]) -> bool:
    previous = latest_assistant_message(messages)

    return (
        DETAILS_MARKER in previous
        or CONFIRMATION_MARKER in previous
    )


def parse_reason(message: str) -> str | None:
    message = message.lower()

    if any(term in message for term in (
        "defective", "damaged", "broken",
        "not working", "faulty"
    )):
        return "defective"

    if any(term in message for term in (
        "wrong item", "wrong product",
        "incorrect item", "wrong_item"
    )):
        return "wrong_item"

    return None


def format_items(items: list[dict]) -> str:
    lines = []

    for index, item in enumerate(items, start=1):
        lines.append(
            f"{index}. {item['product_name']} "
            f"(SKU: {item['sku']}) - "
            f"{item['returnable_quantity']} available for return"
        )

    return "\n".join(lines)


def parse_details(
    message: str,
    items: list[dict],
) -> dict | None:

    item_match = re.search(
        r"\bitem\s*:\s*(\d+)\b",
        message,
        re.IGNORECASE,
    )

    quantity_match = re.search(
        r"\bquantity\s*:\s*(\d+)\b",
        message,
        re.IGNORECASE,
    )

    reason = parse_reason(message)

    if not item_match or not quantity_match or not reason:
        return None

    index = int(item_match.group(1)) - 1
    quantity = int(quantity_match.group(1))

    if index < 0 or index >= len(items):
        return None

    item = items[index]

    if quantity <= 0 or quantity > item["returnable_quantity"]:
        return None

    return {
        "order_item_id": item["order_item_id"],
        "product_name": item["product_name"],
        "quantity": quantity,
        "reason": reason,
    }


def request_details(items: list[dict]) -> str:
    return (
        "Here are the items in your order:\n\n"
        f"{format_items(items)}\n\n"
        f"{DETAILS_MARKER} in this format:\n"
        "Item: 1\n"
        "Quantity: 1\n"
        "Reason: defective or wrong item"
    )


def handle_return(
    messages: list[dict],
    db: Session,
    customer_id: int,
    order_number: str,
) -> str:

    current_message = messages[-1]["content"].strip()
    previous = latest_assistant_message(messages)

    try:
        result = get_returnable_items(
            db=db,
            customer_id=customer_id,
            order_number=order_number,
        )

        if not result["eligible"]:
            return result["reason"]

        items = result["items"]

        if CONFIRMATION_MARKER in previous:

            if current_message.lower().rstrip(".!") in (
                "no", "cancel", "never mind", "no thanks"
            ):
                return (
                    "Your return request has been discarded. "
                    "No return has been submitted."
                )

            if current_message.lower().rstrip(".!") not in (
                "yes", "confirm", "yes please", "confirmed"
            ):
                return (
                    f"{previous}\n\n"
                    "Reply yes to proceed or no to discard."
                )

            details = None

            if len(messages) >= 3 and messages[-3]["role"] == "user":
                details = parse_details(
                    messages[-3]["content"],
                    items,
                )

            if details is None:
                return request_details(items)

            expected_summary = (
                f"Order: {order_number}\n"
                f"Product: {details['product_name']}\n"
                f"Order item ID: {details['order_item_id']}\n"
                f"Quantity: {details['quantity']}\n"
                f"Reason: {details['reason']}"
            )

            if expected_summary not in previous:
                return request_details(items)

            request = ReturnRequest(
                items=[
                    ReturnItemRequest(
                        order_item_id=details["order_item_id"],
                        quantity=details["quantity"],
                        reason=details["reason"],
                    )
                ],
                confirmed=True,
            )

            response = create_return(
                customer_id=customer_id,
                order_number=order_number,
                request=request,
                db=db,
            )

            return (
                "Your return request has been submitted "
                "successfully.\n"
                f"Return ID: {response['return_id']}\n"
                f"Order: {order_number}\n"
                f"Status: {response['status']}\n\n"
                "A refund has not been issued yet."
            )

        if DETAILS_MARKER in previous:

            details = parse_details(current_message, items)

            if details is None:
                return (
                    "The return details are incomplete or invalid.\n\n"
                    + request_details(items)
                )

            return (
                "Here is your return summary:\n\n"
                f"Order: {order_number}\n"
                f"Product: {details['product_name']}\n"
                f"Order item ID: {details['order_item_id']}\n"
                f"Quantity: {details['quantity']}\n"
                f"Reason: {details['reason']}\n\n"
                f"{CONFIRMATION_MARKER}. "
                "Reply yes to proceed or no to discard."
            )

        return request_details(items)

    except HTTPException as exc:
        return str(exc.detail)