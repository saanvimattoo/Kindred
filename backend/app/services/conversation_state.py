from uuid import uuid4

from app.schemas.conversation import (
    ConversationState,
    ConversationStage,
    Intent,
    PendingAction,
)


def create_state(customer_id: int) -> ConversationState:
    return ConversationState(
        conversation_id=str(uuid4()),
        customer_id=customer_id,
    )


def start_intent(
    state: ConversationState,
    intent: Intent,
    order_number: str | None = None,
) -> ConversationState:
    state.intent = intent
    state.stage = ConversationStage.COLLECTING
    state.order_number = order_number
    state.collected_fields = {}
    state.missing_fields = []
    state.pending_action = None
    state.last_error = None
    state.revision += 1

    return state


def update_fields(
    state: ConversationState,
    fields: dict,
    required_fields: list[str],
) -> ConversationState:
    if state.stage not in (
        ConversationStage.COLLECTING,
        ConversationStage.AWAITING_CONFIRMATION,
    ):
        raise ValueError("Conversation is not collecting information.")

    for key, value in fields.items():
        if value is not None:
            state.collected_fields[key] = value

    state.missing_fields = [
        field
        for field in required_fields
        if state.collected_fields.get(field) is None
        or state.collected_fields.get(field) == ""
    ]

    state.pending_action = None
    state.stage = ConversationStage.COLLECTING
    state.revision += 1

    return state


def prepare_confirmation(
    state: ConversationState,
) -> PendingAction:
    if state.stage != ConversationStage.COLLECTING:
        raise ValueError("Invalid conversation stage.")

    if state.missing_fields:
        raise ValueError("Required information is missing.")

    if not state.order_number:
        raise ValueError("Order number is missing.")

    if state.intent == Intent.UNKNOWN:
        raise ValueError("Action intent is missing.")

    action = PendingAction(
        action_id=str(uuid4()),
        intent=state.intent,
        customer_id=state.customer_id,
        order_number=state.order_number,
        parameters=state.model_copy(
            deep=True
        ).collected_fields,
    )

    state.pending_action = action
    state.stage = ConversationStage.AWAITING_CONFIRMATION
    state.revision += 1

    return action


def discard_action(
    state: ConversationState,
) -> ConversationState:
    state.pending_action = None
    state.collected_fields = {}
    state.missing_fields = []
    state.stage = ConversationStage.DISCARDED
    state.revision += 1

    return state


def complete_action(
    state: ConversationState,
) -> ConversationState:
    if state.stage != ConversationStage.EXECUTING:
        raise ValueError("No action is being executed.")

    state.pending_action = None
    state.stage = ConversationStage.COMPLETED
    state.revision += 1

    return state


def fail_action(
    state: ConversationState,
    error: str,
) -> ConversationState:
    state.pending_action = None
    state.stage = ConversationStage.FAILED
    state.last_error = error
    state.revision += 1

    return state
def begin_execution(
    state: ConversationState,
    action_id: str,
) -> PendingAction:

    if state.stage != ConversationStage.AWAITING_CONFIRMATION:
        raise ValueError("No action is awaiting confirmation.")

    action = state.pending_action

    if action is None:
        raise ValueError("Pending action not found.")

    if action.action_id != action_id:
        raise ValueError("Action confirmation mismatch.")

    if action.customer_id != state.customer_id:
        raise ValueError("Customer mismatch.")

    if action.order_number != state.order_number:
        raise ValueError("Order mismatch.")

    if action.intent != state.intent:
        raise ValueError("Intent mismatch.")

    state.stage = ConversationStage.EXECUTING
    state.revision += 1

    return action.model_copy(deep=True)