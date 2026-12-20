from fastapi import HTTPException
from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.schemas.conversation import (
    ConversationState,
    ConversationStage,
    Intent,
)
from app.schemas.extraction import ExtractedInformation

from app.schemas.cancellation import CancelOrderRequest
from app.schemas.address_change import AddressChangeRequest
from app.schemas.support_ticket import SupportTicketCreate

from app.api.routes.cancellation import (
    check_cancellation_eligibility,
    cancel_order,
)
from app.api.routes.address_change import (
    check_address_change_eligibility,
    update_delivery_address,
)
from app.api.routes.support_tickets import create_support_ticket
from app.api.routes.orders import get_order

from app.services.conversation_state import (
    update_fields,
    prepare_confirmation,
)


ACTION_INTENTS = {
    Intent.CANCEL_ORDER,
    Intent.CHANGE_ADDRESS,
    Intent.SUPPORT_TICKET,
}


ADDRESS_FIELDS = [
    "recipient_name",
    "phone",
    "address_line1",
    "address_line2",
    "city",
    "state",
    "postal_code",
    "country",
]

REQUIRED_ADDRESS_FIELDS = [
    field for field in ADDRESS_FIELDS
    if field != "address_line2"
]

FIELD_LABELS = {
    "recipient_name": "recipient name",
    "phone": "phone number",
    "address_line1": "street address",
    "address_line2": "additional address details",
    "city": "city",
    "state": "state",
    "postal_code": "postal code",
    "country": "country",
    "reason": "cancellation reason",
    "issue_description": "description of the issue",
}


def reset_pending(state):
    state.pending_action = None
    state.stage = ConversationStage.COLLECTING
    state.revision += 1


def handle_missing_order(state):
    state.missing_fields = ["order_number"]
    state.stage = ConversationStage.COLLECTING
    state.revision += 1

    return "Could you tell me your order number?"


def handle_order_error(state, exc):
    if exc.status_code != 404:
        raise exc

    state.order_number = None
    state.collected_fields = {}
    state.missing_fields = ["order_number"]
    state.last_error = str(exc.detail)

    reset_pending(state)

    return (
        "I couldn't find that order in your account. "
        "Could you check the order number?"
    )


def collect_cancellation(state, extracted, db):

    result = check_cancellation_eligibility(
        customer_id=state.customer_id,
        order_number=state.order_number,
        db=db,
    )

    if not result["eligible"]:
        reset_pending(state)
        state.stage = ConversationStage.FAILED
        state.last_error = result["reason"]
        return result["reason"]

    update_fields(
        state,
        {"reason": extracted.reason},
        [],
    )

    try:
        CancelOrderRequest(
            confirmed=False,
            reason=state.collected_fields.get("reason"),
        )

    except ValidationError:
        state.collected_fields.pop("reason", None)
        return "Please provide a shorter cancellation reason."

    prepare_confirmation(state)

    reason = state.collected_fields.get("reason")

    summary = (
        "Your order is eligible for cancellation.\n\n"
        f"Order: {state.order_number}\n"
        f"Current status: {result['order_status']}\n"
    )

    if reason:
        summary += f"Reason: {reason}\n"

    return (
        summary
        + "\nWould you like me to cancel this order? "
        "Reply yes to confirm or no to discard."
    )


def collect_address_change(state, extracted, db):

    result = check_address_change_eligibility(
        customer_id=state.customer_id,
        order_number=state.order_number,
        db=db,
    )

    if not result["eligible"]:
        reset_pending(state)
        state.stage = ConversationStage.FAILED
        state.last_error = result["reason"]
        return result["reason"]

    fields = extracted.model_dump(
        include=set(ADDRESS_FIELDS),
        exclude_none=True,
    )

    fields = {
        key: value.strip()
        for key, value in fields.items()
        if isinstance(value, str)
    }

    update_fields(
        state,
        fields,
        REQUIRED_ADDRESS_FIELDS,
    )

    if state.missing_fields:
        missing = "\n".join(
            f"- {FIELD_LABELS[field].capitalize()}"
            for field in state.missing_fields
        )

        return (
            "Please provide the following details "
            "for your new delivery address:\n\n"
            + missing
        )

    parameters = {
        field: state.collected_fields.get(field)
        for field in ADDRESS_FIELDS
    }

    try:
        AddressChangeRequest(
            **parameters,
            confirmed=False,
        )

    except ValidationError as exc:

        invalid_fields = []

        for error in exc.errors():
            field = error["loc"][0]

            if field in ADDRESS_FIELDS:
                state.collected_fields.pop(field, None)
                invalid_fields.append(field)

        state.missing_fields = invalid_fields
        state.revision += 1

        labels = ", ".join(
            FIELD_LABELS.get(field, field)
            for field in invalid_fields
        )

        return f"Please check these address details: {labels}."

    prepare_confirmation(state)

    lines = [
        "Here is your updated delivery address:",
        "",
        f"Order: {state.order_number}",
    ]

    for field in ADDRESS_FIELDS:
        value = parameters.get(field)

        if value:
            lines.append(
                f"{FIELD_LABELS[field].capitalize()}: {value}"
            )

    lines.append(
        "\nShall I update your delivery address? "
        "Reply yes to confirm or no to discard."
    )

    return "\n".join(lines)


def collect_support_ticket(state, extracted, db):

    get_order(
        customer_id=state.customer_id,
        order_number=state.order_number,
        db=db,
    )

    description = extracted.issue_description

    if description is not None:
        description = description.strip()

    update_fields(
        state,
        {"issue_description": description},
        ["issue_description"],
    )

    if state.missing_fields:
        return (
            "Could you briefly describe the issue "
            "you need customer support to help with?"
        )

    description = state.collected_fields["issue_description"]

    try:
        SupportTicketCreate(
            order_number=state.order_number,
            subject=f"Support request for {state.order_number}",
            description=description,
            category="order_support",
            priority="normal",
            confirmed=False,
        )

    except ValidationError:
        state.collected_fields.pop("issue_description", None)
        state.missing_fields = ["issue_description"]
        state.revision += 1

        return "Please provide a little more detail about the issue."

    prepare_confirmation(state)

    return (
        "Here is your support request summary:\n\n"
        f"Order: {state.order_number}\n"
        f"Issue: {description}\n"
        "Priority: Normal\n\n"
        "Shall I create a support ticket? "
        "Reply yes to confirm or no to discard."
    )


def collect_action_information(
    state: ConversationState,
    extracted: ExtractedInformation,
    db: Session,
) -> str:

    if extracted.order_number:
        if state.order_number != extracted.order_number:

            if state.order_number is not None:
                state.collected_fields = {}

            state.order_number = extracted.order_number
            reset_pending(state)

    if state.intent == Intent.CHANGE_ADDRESS:
        fields = extracted.model_dump(
            include=set(ADDRESS_FIELDS),
            exclude_none=True,
        )
        required = REQUIRED_ADDRESS_FIELDS

    elif state.intent == Intent.SUPPORT_TICKET:
        fields = {
            "issue_description": extracted.issue_description
        }
        required = ["issue_description"]

    else:
        fields = {"reason": extracted.reason}
        required = []

    has_updates = any(
        value is not None
        for value in fields.values()
    )

    if state.stage == ConversationStage.AWAITING_CONFIRMATION:

        if not has_updates:
            return (
                "Your request is awaiting confirmation. "
                "Say yes to proceed, no to discard, "
                "or tell me what you want to change."
            )

        reset_pending(state)

    if not state.order_number:
        update_fields(state, fields, required)
        return handle_missing_order(state)

    try:

        if state.intent == Intent.CANCEL_ORDER:
            return collect_cancellation(
                state, extracted, db
            )

        if state.intent == Intent.CHANGE_ADDRESS:
            return collect_address_change(
                state, extracted, db
            )

        if state.intent == Intent.SUPPORT_TICKET:
            return collect_support_ticket(
                state, extracted, db
            )

        raise ValueError("Unsupported action intent.")

    except HTTPException as exc:
        return handle_order_error(state, exc)


def execute_action(
    intent: Intent,
    customer_id: int,
    order_number: str,
    parameters: dict,
    db: Session,
) -> str:

    if intent == Intent.CANCEL_ORDER:

        request = CancelOrderRequest(
            confirmed=True,
            reason=parameters.get("reason"),
        )

        result = cancel_order(
            customer_id=customer_id,
            order_number=order_number,
            request=request,
            db=db,
        )

        return (
            f"Your order {order_number} has been "
            "cancelled successfully.\n\n"
            f"Status: {result['current_status']}\n"
            "You can check your refund status separately."
        )

    if intent == Intent.CHANGE_ADDRESS:

        request = AddressChangeRequest(
            **{
                field: parameters.get(field)
                for field in ADDRESS_FIELDS
            },
            confirmed=True,
        )

        update_delivery_address(
            customer_id=customer_id,
            order_number=order_number,
            request=request,
            db=db,
        )

        return (
            f"The delivery address for order {order_number} "
            "has been updated successfully."
        )

    if intent == Intent.SUPPORT_TICKET:

        request = SupportTicketCreate(
            order_number=order_number,
            subject=f"Support request for {order_number}",
            description=parameters["issue_description"],
            category="order_support",
            priority="normal",
            confirmed=True,
        )

        ticket = create_support_ticket(
            customer_id=customer_id,
            request=request,
            db=db,
        )

        return (
            "Your support ticket has been created successfully.\n\n"
            f"Ticket ID: {ticket.ticket_id}\n"
            f"Order: {order_number}\n"
            f"Status: {ticket.status}\n"
            f"Priority: {ticket.priority}\n\n"
            "Your issue has been recorded for customer support."
        )

    raise ValueError("Unsupported action intent.")