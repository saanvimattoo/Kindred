
import json
import re
from datetime import datetime
from typing import Any

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.services.llm import chat_completion
from app.services.shipment_tool import get_shipment_tracking

from app.api.routes.cancellation import (
    check_cancellation_eligibility,
    cancel_order,
)
from app.schemas.cancellation import CancelOrderRequest

from app.api.routes.address_change import (
    check_address_change_eligibility,
    update_delivery_address,
)
from app.schemas.address_change import AddressChangeRequest
from app.services.return_workflow import (
    is_return_request,
    has_pending_return,
    handle_return,
)

MAX_TOOL_ROUNDS = 3

ORDER_NUMBER_PATTERN = re.compile(
    r"\b[A-Z0-9]+-ORD-\d+\b",
    re.IGNORECASE,
)

AFFIRMATIVE_PATTERN = re.compile(
    r"^(yes|yeah|yep|sure|confirm|confirmed|"
    r"go ahead|please do|do it|proceed|"
    r"yes please|yes,? please|yes,? cancel it|"
    r"yes,? update it|please proceed)[.! ]*$",
    re.IGNORECASE,
)

NEGATIVE_PATTERN = re.compile(
    r"^(no|nope|nah|don't|do not|"
    r"no,? don't|no,? cancel nothing)"
    r"[.! ]*$",
    re.IGNORECASE,
)

CANCELLATION_TERMS = (
    "cancel",
    "cancellation",
    "cancelled",
)

ADDRESS_TERMS = (
    "change address",
    "update address",
    "delivery address",
    "shipping address",
    "new address",
    "change my address",
    "update my address",
)

TRACKING_TERMS = (
    "track",
    "tracking",
    "shipment",
    "delivery status",
    "where is my order",
    "order status",
    "when will my order",
    "when is my order",
    "package",
    "sorting facility",
    "reached the",
    "arrived at",
    "has it reached",
)

AGENT_SYSTEM_PROMPT = """
You are Kindred, a warm and helpful e-commerce post-purchase
support assistant.

You can help customers with:
- Order enquiries
- Shipment tracking
- Delivery delays
- Cancellations
- Delivery address changes
- Returns and refunds

Rules:
- Never invent order or shipment information.
- Only communicate information returned by the backend.
- Never claim an operation has been completed unless the
  backend confirms it.
- Require explicit confirmation before consequential actions.
- Communicate naturally, warmly, and concisely.
"""

TRACKING_RESPONSE_PROMPT = """
You are Kindred, an e-commerce support assistant.

The application has retrieved verified shipment information
from the backend.

Use ONLY the supplied backend information.

Important accuracy rules:
- Distinguish shipment status from tracking event location.
- A location in a tracking event does NOT automatically mean
  the package has arrived or been delivered there.
- Do not invent tracking events or dates.
- Use shipment status for current status questions.

Formatting:
- Use readable dates without milliseconds or timezone offsets.
- Keep answers concise and conversational.
- Never expose raw JSON.
"""

AVAILABLE_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_shipment_tracking",
            "description": (
                "Retrieve shipment tracking information for an "
                "order belonging to the current customer."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "order_number": {
                        "type": "string",
                        "description": "The exact order number.",
                    }
                },
                "required": ["order_number"],
            },
        },
    }
]


def find_order_number(messages: list[dict[str, Any]]) -> str | None:
    for message in reversed(messages):
        if message.get("role") == "user":
            match = ORDER_NUMBER_PATTERN.search(
                message.get("content", "")
            )
            if match:
                return match.group(0)

    return None


def latest_user_message(messages: list[dict[str, Any]]) -> str:
    return next(
        (
            message.get("content", "").strip()
            for message in reversed(messages)
            if message.get("role") == "user"
        ),
        "",
    )


def is_cancellation_request(message: str) -> bool:
    text = message.lower()

    if any(
        phrase in text
        for phrase in (
            "don't cancel",
            "do not cancel",
            "not cancel",
            "stop cancellation",
        )
    ):
        return False

    return any(term in text for term in CANCELLATION_TERMS)


def is_address_request(message: str) -> bool:
    text = message.lower()
    return any(term in text for term in ADDRESS_TERMS)


def is_tracking_request(message: str) -> bool:
    text = message.lower()

    if any(
        term in text
        for term in (
            "address",
            "cancel",
            "return",
            "refund",
        )
    ):
        return False

    return any(term in text for term in TRACKING_TERMS)


def has_pending_confirmation(
    messages: list[dict[str, Any]],
    keyword: str,
) -> bool:
    for message in reversed(messages[:-1]):
        if message.get("role") == "assistant":
            content = message.get("content", "").lower()

            return (
                keyword in content
                and any(
                    phrase in content
                    for phrase in (
                        "please reply yes",
                        "reply yes",
                        "please confirm",
                        "would you like",
                        "shall i",
                    )
                )
            )

    return False


def has_pending_address_collection(messages: list[dict[str, Any]]) -> bool:
    for message in reversed(messages[:-1]):
        if message.get("role") == "assistant":
            return "the new details in this format" in message.get("content", "").lower()
    return False


def parse_address(message: str) -> dict[str, str] | None:
    """
    Parse a clearly labelled address supplied by the customer.

    Required labels:
    Recipient name:
    Phone:
    Address line 1:
    City:
    State:
    Postal code:
    Country:

    Address line 2 is optional.
    """

    fields = {}

    labels = {
        "recipient_name": r"recipient\s*name",
        "phone": r"phone",
        "address_line1": r"address\s*line\s*1",
        "address_line2": r"address\s*line\s*2",
        "city": r"city",
        "state": r"state",
        "postal_code": r"postal\s*code",
        "country": r"country",
    }

    for field, label in labels.items():
        pattern = (
            rf"(?im)^\s*{label}\s*:\s*(.*?)\s*$"
        )
        match = re.search(pattern, message)

        if match:
            fields[field] = match.group(1).strip()

    required = (
        "recipient_name",
        "phone",
        "address_line1",
        "city",
        "state",
        "postal_code",
        "country",
    )

    if not all(fields.get(field) for field in required):
        return None

    fields.setdefault("address_line2", "")

    return fields


def find_address_in_history(
    messages: list[dict[str, Any]],
) -> dict[str, str] | None:
    for message in reversed(messages):
        if message.get("role") == "user":
            parsed = parse_address(
                message.get("content", "")
            )

            if parsed:
                return parsed

    return None


def format_address(address: dict[str, str]) -> str:
    lines = [
        address["recipient_name"],
        address["phone"],
        address["address_line1"],
    ]

    if address.get("address_line2"):
        lines.append(address["address_line2"])

    lines.extend([
        address["city"],
        address["state"],
        address["postal_code"],
        address["country"],
    ])

    return "\n".join(lines)


def handle_cancellation(
    messages: list[dict[str, Any]],
    customer_id: int,
    db: Session,
    order_number: str | None,
) -> str:
    message = latest_user_message(messages)

    if not order_number:
        return (
            "Which order would you like me to cancel? "
            "Please share your order number."
        )

    pending = has_pending_confirmation(
        messages,
        "cancel",
    )

    if pending and AFFIRMATIVE_PATTERN.fullmatch(message):
        try:
            result = cancel_order(
                customer_id=customer_id,
                order_number=order_number,
                request=CancelOrderRequest(
                    confirmed=True,
                    reason=(
                        "Customer confirmed cancellation "
                        "through Kindred."
                    ),
                ),
                db=db,
            )
        except HTTPException as exc:
            return str(exc.detail)

        if result.get("current_status") != "cancelled":
            return (
                "The cancellation could not be verified. "
                "Please check your order status."
            )

        return (
            f"Your order {order_number} has been cancelled "
            "successfully. I've verified its current status."
        )

    if pending and NEGATIVE_PATTERN.fullmatch(message):
        return "No problem. I haven't cancelled your order."

    try:
        eligibility = check_cancellation_eligibility(
            customer_id=customer_id,
            order_number=order_number,
            db=db,
        )
    except HTTPException as exc:
        return str(exc.detail)

    if not eligibility.get("eligible"):
        return eligibility.get(
            "reason",
            "This order is not eligible for cancellation.",
        )

    return (
        f"Your order {order_number} is currently "
        f"{eligibility.get('order_status')} and is eligible "
        "for cancellation. Would you like me to cancel it? "
        "Please reply yes to confirm."
    )


def handle_address_change(
    messages: list[dict[str, Any]],
    customer_id: int,
    db: Session,
    order_number: str | None,
) -> str:
    message = latest_user_message(messages)

    if not order_number:
        return (
            "Which order would you like to change the delivery "
            "address for? Please share your order number."
        )

    pending = has_pending_confirmation(
        messages,
        "address",
    )

    # Customer confirms the previously reviewed address.
    if pending and AFFIRMATIVE_PATTERN.fullmatch(message):
        address = find_address_in_history(messages)

        if not address:
            return (
                "I couldn't recover the address details. "
                "Please send the new address again."
            )

        try:
            result = update_delivery_address(
                customer_id=customer_id,
                order_number=order_number,
                request=AddressChangeRequest(
                    recipient_name=address["recipient_name"],
                    phone=address["phone"],
                    address_line1=address["address_line1"],
                    address_line2=(
                        address.get("address_line2") or None
                    ),
                    city=address["city"],
                    state=address["state"],
                    postal_code=address["postal_code"],
                    country=address["country"],
                    confirmed=True,
                ),
                db=db,
            )
        except HTTPException as exc:
            return str(exc.detail)

        if not result.get("updated"):
            return (
                "I couldn't verify that the delivery address "
                "was updated. Please check your order."
            )

        return (
            f"The delivery address for order {order_number} "
            "has been updated successfully."
        )

    if pending and NEGATIVE_PATTERN.fullmatch(message):
        return (
            "No problem. I haven't changed the delivery address."
        )

    # Check whether the customer has supplied all address fields.
    address = parse_address(message)

    if address is None:
        # If this is the initial request, check eligibility first.
        if is_address_request(message):
            try:
                eligibility = check_address_change_eligibility(
                    customer_id=customer_id,
                    order_number=order_number,
                    db=db,
                )
            except HTTPException as exc:
                return str(exc.detail)

            if not eligibility.get("eligible"):
                return eligibility.get(
                    "reason",
                    "This order is not eligible for an address change.",
                )

        return (
            "I can help update the delivery address. Please send "
            "the new details in this format:\n\n"
            "Recipient name: ...\n"
            "Phone: ...\n"
            "Address line 1: ...\n"
            "Address line 2: ... (optional)\n"
            "City: ...\n"
            "State: ...\n"
            "Postal code: ...\n"
            "Country: ..."
        )

    # Verify eligibility before presenting the address for confirmation.
    try:
        eligibility = check_address_change_eligibility(
            customer_id=customer_id,
            order_number=order_number,
            db=db,
        )
    except HTTPException as exc:
        return str(exc.detail)

    if not eligibility.get("eligible"):
        return eligibility.get(
            "reason",
            "This order is not eligible for an address change.",
        )

    return (
        f"The new delivery address for order {order_number} "
        "will be:\n\n"
        f"{format_address(address)}\n\n"
        "Would you like me to update the address to these details? "
        "Please reply yes to confirm."
    )


def format_datetime(value: str | None) -> str | None:
    if not value:
        return None

    try:
        parsed = datetime.fromisoformat(value)
        return parsed.strftime("%d %b %Y, %I:%M %p")
    except (ValueError, TypeError):
        return value


def prepare_tracking_context(
    result: dict[str, Any],
) -> dict[str, Any]:
    shipments = []

    for shipment in result.get("shipments", []):
        events = []

        for event in shipment.get("tracking_events", []):
            events.append({
                **event,
                "occurred_at": format_datetime(
                    event.get("occurred_at")
                ),
            })

        shipments.append({
            **shipment,
            "estimated_delivery_at": format_datetime(
                shipment.get("estimated_delivery_at")
            ),
            "actual_delivery_at": format_datetime(
                shipment.get("actual_delivery_at")
            ),
            "tracking_events": events,
        })

    return {
        "success": result.get("success"),
        "order_number": result.get("order_number"),
        "shipments": shipments,
    }


def answer_location_question(
    result: dict[str, Any],
) -> str:
    events = [
        event
        for shipment in result.get("shipments", [])
        for event in shipment.get("tracking_events", [])
    ]

    if not events:
        return (
            "I couldn't find a recent location update "
            "for your package."
        )

    latest = max(
        events,
        key=lambda event: event.get("occurred_at") or "",
    )

    location = latest.get("location") or "an unknown location"
    description = latest.get("description") or (
        "No further details are available."
    )
    event_date = format_datetime(latest.get("occurred_at"))

    response = (
        f"The latest tracking update is from {location}. "
        f"The carrier reports: {description}"
    )

    if event_date:
        response += f" This update was recorded on {event_date}."

    response += (
        " The update does not explicitly confirm that "
        "the package has arrived at that facility."
    )

    return response


def execute_tool(
    tool_name,
    arguments,
    db,
    customer_id,
):
    if tool_name != "get_shipment_tracking":
        return {
            "success": False,
            "error": "This tool is not available.",
        }

    order_number = arguments.get("order_number")

    if not isinstance(order_number, str) or not order_number.strip():
        return {
            "success": False,
            "error": "A valid order number is required.",
        }

    return get_shipment_tracking(
        db=db,
        customer_id=customer_id,
        order_number=order_number.strip(),
    )


async def run_agent(
    messages: list[dict[str, Any]],
    db: Session,
    customer_id: int,
):
    message = latest_user_message(messages)
    order_number = find_order_number(messages)

    if has_pending_return(messages) or is_return_request(message):

        if not order_number:
            return "Please provide the order number for your return."

        return handle_return(
            messages=messages,
            db=db,
            customer_id=customer_id,
            order_number=order_number,
        )
    
    if has_pending_confirmation(messages, "address"):
        return handle_address_change(
            messages,
            customer_id,
            db,
            order_number,
        )

    if has_pending_confirmation(messages, "cancel"):
        return handle_cancellation(
            messages,
            customer_id,
            db,
            order_number,
        )

    if has_pending_address_collection(messages) or is_address_request(message):
        return handle_address_change(
            messages,
            customer_id,
            db,
            order_number,
        )

    if is_cancellation_request(message):
        return handle_cancellation(
            messages,
            customer_id,
            db,
            order_number,
        )

    if order_number and is_tracking_request(message):
        result = get_shipment_tracking(
            db=db,
            customer_id=customer_id,
            order_number=order_number,
        )

        print("AGENT TOOL RESULT:", result)

        if not result.get("success"):
            return (
                "I couldn't find a shipment for that order number. "
                "Could you check the number and try again?"
            )

        location_question_phrases = (
            "has it reached",
            "has my package reached",
            "has it arrived",
            "did it reach",
            "did it arrive",
        )

        if any(
            phrase in message.lower()
            for phrase in location_question_phrases
        ):
            return answer_location_question(result)

        tracking_context = prepare_tracking_context(result)

        response_messages = [
            {
                "role": "system",
                "content": TRACKING_RESPONSE_PROMPT,
            },
            {
                "role": "user",
                "content": (
                    f"Customer's question: {message}\n\n"
                    "Verified shipment information:\n"
                    f"{json.dumps(tracking_context, default=str)}"
                ),
            },
        ]

        assistant_message = await chat_completion(
            messages=response_messages,
            temperature=0.1,
        )

        return assistant_message.get("content") or (
            "I've retrieved your shipment information, but I'm "
            "having trouble presenting it right now."
        )

    conversation = [
        {"role": "system", "content": AGENT_SYSTEM_PROMPT},
        *messages,
    ]

    for _ in range(MAX_TOOL_ROUNDS):
        assistant_message = await chat_completion(
            messages=conversation,
            tools=AVAILABLE_TOOLS,
        )

        print("AGENT MODEL RESPONSE:", assistant_message)

        tool_calls = assistant_message.get("tool_calls") or []

        if not tool_calls:
            return assistant_message.get("content") or (
                "I'm sorry, I couldn't generate a response. Please try again."
            )

        conversation.append(assistant_message)

        for tool_call in tool_calls:
            function = tool_call.get("function", {})
            tool_name = function.get("name")
            arguments = function.get("arguments", {})

            if not isinstance(arguments, dict):
                result = {
                    "success": False,
                    "error": "Invalid tool arguments.",
                }
            else:
                result = execute_tool(
                    tool_name=tool_name,
                    arguments=arguments,
                    db=db,
                    customer_id=customer_id,
                )

            print("AGENT TOOL RESULT:", result)

            conversation.append({
                "role": "tool",
                "tool_name": tool_name,
                "content": json.dumps(result, default=str),
            })

    return (
        "I'm having trouble retrieving that information right now. "
        "Please try again."
    )
