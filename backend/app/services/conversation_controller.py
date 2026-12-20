from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.schemas.conversation import (
    Intent,
    ConversationStage,
)
from app.schemas.extraction import ConversationSignal
from app.services.conversation_store import conversation_store
from app.services.order_reference import resolve_order_reference
from app.services.conversation_state import (
    start_intent,
    begin_execution,
    complete_action,
    discard_action,
    fail_action,
)
from app.services.semantic_extractor import extract_semantically
from app.services.stateful_return import (
    collect_return_information,
    execute_return,
)
from app.services.stateful_read import (
    READ_ONLY_INTENTS,
    handle_read_workflow,
)
from app.services.stateful_actions import (
    ACTION_INTENTS,
    collect_action_information,
    execute_action,
)


async def process_message(
    customer_id: int,
    message: str,
    db: Session,
    conversation_id: str | None = None,
) -> dict:

    if conversation_id is None:
        state = conversation_store.create(customer_id)

    else:
        try:
            state = conversation_store.get(
                conversation_id,
                customer_id,
            )

        except KeyError as exc:
            raise HTTPException(
                status_code=404,
                detail="Conversation not found.",
            ) from exc

    original_revision = state.revision

    def persist():

        try:
            conversation_store.save(
                state,
                expected_revision=original_revision,
            )

        except ValueError as exc:
            raise HTTPException(
                status_code=409,
                detail="Conversation changed. Please try again.",
            ) from exc

    def response(reply):

        return {
            "conversation_id": state.conversation_id,
            "reply": reply,
            "intent": state.intent.value,
            "stage": state.stage.value,
            "revision": state.revision,
        }

    if state.stage == ConversationStage.EXECUTING:

        return response(
            "Your previous request is still being processed."
        )

    extracted = await extract_semantically(
        message=message,
        state=state,
    )
    if extracted.signal not in (
        ConversationSignal.CONFIRM,
        ConversationSignal.REJECT,
    ):

        expecting_order = (
            state.stage == ConversationStage.COLLECTING
            and state.order_number is None
        )

        resolved_order, resolution_error = resolve_order_reference(
            customer_id=customer_id,
            message=message,
            db=db,
            expecting_order=expecting_order,
        )

        if resolution_error:
            return response(resolution_error)

        if resolved_order:
            extracted.order_number = resolved_order

    if extracted.signal == ConversationSignal.REJECT:

        if state.stage in (
            ConversationStage.COLLECTING,
            ConversationStage.AWAITING_CONFIRMATION,
        ):

            discard_action(state)
            persist()

            return response(
                "Your request has been discarded. "
                "No action has been submitted."
            )

        return response(
            "There is no pending request to discard."
        )

    if extracted.signal == ConversationSignal.CONFIRM:

        if (
            state.stage != ConversationStage.AWAITING_CONFIRMATION
            or state.pending_action is None
        ):

            return response(
                "There is no action awaiting confirmation."
            )

        action = begin_execution(
            state,
            state.pending_action.action_id,
        )

        persist()

        execution_revision = state.revision

        try:

            if action.intent == Intent.RETURN_ORDER:

                reply = execute_return(
                    customer_id=action.customer_id,
                    order_number=action.order_number,
                    parameters=action.parameters,
                    db=db,
                )

            elif action.intent in ACTION_INTENTS:

                reply = execute_action(
                    intent=action.intent,
                    customer_id=action.customer_id,
                    order_number=action.order_number,
                    parameters=action.parameters,
                    db=db,
                )

            else:
                raise ValueError("Unsupported action.")

        except HTTPException as exc:

            db.rollback()
            fail_action(state, str(exc.detail))
            reply = str(exc.detail)

        except Exception:

            db.rollback()
            fail_action(state, "Execution outcome uncertain.")

            reply = (
                "I couldn't verify the outcome of your request. "
                "Please check your order before trying again."
            )

        else:
            complete_action(state)

        conversation_store.save(
            state,
            expected_revision=execution_revision,
        )

        return response(reply)

    active = state.stage in (
        ConversationStage.COLLECTING,
        ConversationStage.AWAITING_CONFIRMATION,
    )

    if extracted.intent != Intent.UNKNOWN:

        if extracted.intent != state.intent or not active:

            order_number = extracted.order_number

            # Keep talking about the same order unless the customer
            # names a different one. Actions still ask for an explicit
            # yes, and the confirmation message always names the order.
            if (
                order_number is None
                and extracted.intent != Intent.ORDER_HISTORY
                and state.stage != ConversationStage.DISCARDED
            ):
                order_number = state.order_number

            start_intent(
                state,
                extracted.intent,
                order_number,
            )

    elif not active:

        if (
            state.intent in READ_ONLY_INTENTS
            and extracted.order_number
        ):

            start_intent(
                state,
                state.intent,
                extracted.order_number,
            )

        else:
            return response(
                "How can I help you with your order?"
            )

    if state.intent in READ_ONLY_INTENTS:

        reply = handle_read_workflow(
            state=state,
            extracted=extracted,
            db=db,
        )

    elif state.intent == Intent.RETURN_ORDER:

        if state.stage == ConversationStage.AWAITING_CONFIRMATION:

            has_updates = any(
                value is not None
                for value in (
                    extracted.order_number,
                    extracted.product_name,
                    extracted.item_index,
                    extracted.quantity,
                    extracted.reason,
                )
            )

            if not has_updates:

                return response(
                    "Your return is awaiting confirmation. "
                    "Say yes to proceed, no to discard, "
                    "or tell me what you want to change."
                )

        reply = collect_return_information(
            state=state,
            extracted=extracted,
            db=db,
        )

    elif state.intent in ACTION_INTENTS:

        reply = collect_action_information(
            state=state,
            extracted=extracted,
            db=db,
        )

    else:
        reply = "I'm not sure how to help with that request."

    if state.revision > original_revision:
        persist()

    return response(reply)