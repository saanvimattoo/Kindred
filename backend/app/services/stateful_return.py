import re

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.api.routes.returns import create_return
from app.schemas.returns import ReturnRequest, ReturnItemRequest
from app.schemas.conversation import ConversationState
from app.schemas.extraction import ExtractedInformation

from app.services.return_tool import get_returnable_items
from app.services.conversation_state import (
    update_fields,
    prepare_confirmation,
)


REQUIRED_FIELDS = [
    "order_item_id",
    "product_name",
    "quantity",
    "reason",
]


def normalize_product(value: str) -> set[str]:
    words = re.findall(r"[a-z0-9]+", value.lower())
    return {word.rstrip("s") for word in words}


def resolve_product(
    product_name: str,
    items: list[dict],
) -> dict | None:

    requested = normalize_product(product_name)

    if not requested:
        return None

    matches = [
        item for item in items
        if requested.issubset(
            normalize_product(item["product_name"])
        )
    ]

    if len(matches) == 1:
        return matches[0]

    return None


def format_available_items(items: list[dict]) -> str:
    return "\n".join(
        f"{index}. {item['product_name']} "
        f"({item['returnable_quantity']} available)"
        for index, item in enumerate(items, start=1)
    )


def collect_return_information(
    state: ConversationState,
    extracted: ExtractedInformation,
    db: Session,
) -> str:

    if extracted.order_number:
        if state.order_number != extracted.order_number:
            state.order_number = extracted.order_number
            state.collected_fields = {}
            state.pending_action = None
            state.revision += 1

    if not state.order_number:
        fields = extracted.model_dump(
            include={
                "product_name",
                "item_index",
                "quantity",
                "reason",
            },
            exclude_none=True,
        )

        update_fields(state, fields, REQUIRED_FIELDS)

        return "Could you tell me your order number?"

    try:
        result = get_returnable_items(
            db=db,
            customer_id=state.customer_id,
            order_number=state.order_number,
        )

    except HTTPException as exc:
        return str(exc.detail)

    if not result["eligible"]:
        return result["reason"]

    items = [
        item for item in result["items"]
        if item["returnable_quantity"] > 0
    ]

    fields = dict(state.collected_fields)

    if extracted.quantity is not None:
        fields["quantity"] = extracted.quantity

    if extracted.reason is not None:
        fields["reason"] = extracted.reason

    if extracted.product_name is not None:
        fields["product_name"] = extracted.product_name
        fields.pop("order_item_id", None)
        fields.pop("item_index", None)

    if extracted.item_index is not None:
        fields["item_index"] = extracted.item_index
        fields.pop("order_item_id", None)
        fields.pop("product_name", None)

    selected_item = None

    if fields.get("item_index") is not None:
        index = fields["item_index"] - 1

        if 0 <= index < len(items):
            selected_item = items[index]

    elif fields.get("order_item_id") is not None:
        selected_item = next(
            (
                item for item in items
                if item["order_item_id"]
                == fields["order_item_id"]
            ),
            None,
        )

    elif fields.get("product_name"):
        selected_item = resolve_product(
            fields["product_name"],
            items,
        )

    elif len(items) == 1:
        selected_item = items[0]

    if selected_item is not None:
        fields["order_item_id"] = selected_item["order_item_id"]
        fields["product_name"] = selected_item["product_name"]
        fields.pop("item_index", None)

    else:
        fields.pop("order_item_id", None)

    state.collected_fields = {}

    update_fields(state, fields, REQUIRED_FIELDS)

    if selected_item is None:
        return (
            "Which item would you like to return?\n\n"
            + format_available_items(items)
        )

    quantity = fields.get("quantity")

    if quantity is None:
        return (
            f"How many units of "
            f"{selected_item['product_name']} "
            f"would you like to return?"
        )

    available = selected_item["returnable_quantity"]

    if quantity <= 0 or quantity > available:
        return (
            f"You can return up to {available} unit(s) "
            f"of this product. How many would you like "
            f"to return?"
        )

    reason = fields.get("reason")

    if reason not in result["allowed_reasons"]:
        return (
            "What is the reason for your return? "
            "Was the item defective, or did you receive "
            "the wrong product?"
        )

    prepare_confirmation(state)

    readable_reason = reason.replace("_", " ")

    return (
        "Here is your return summary:\n\n"
        f"Order: {state.order_number}\n"
        f"Product: {selected_item['product_name']}\n"
        f"Quantity: {quantity}\n"
        f"Reason: {readable_reason}\n\n"
        "Shall I submit this return request? "
        "Reply yes to confirm or no to discard."
    )


def execute_return(
    customer_id: int,
    order_number: str,
    parameters: dict,
    db: Session,
) -> str:

    request = ReturnRequest(
        items=[
            ReturnItemRequest(
                order_item_id=parameters["order_item_id"],
                quantity=parameters["quantity"],
                reason=parameters["reason"],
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
        "Your return request has been submitted successfully.\n"
        f"Return ID: {response['return_id']}\n"
        f"Order: {order_number}\n"
        f"Status: {response['status']}\n\n"
        "A refund has not been issued yet."
    )