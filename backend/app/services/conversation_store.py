from sqlalchemy import select, update, delete
from sqlalchemy.exc import IntegrityError
from fastapi import HTTPException

from app.database import SessionLocal
from app.models.conversation import Conversation
from app.schemas.conversation import ConversationState
from app.services.conversation_state import create_state


class ConversationStore:

    def create(
        self,
        customer_id: int,
    ) -> ConversationState:

        state = create_state(customer_id)

        with SessionLocal() as db:

            record = Conversation(
                conversation_id=state.conversation_id,
                customer_id=customer_id,
                revision=state.revision,
                state=state.model_dump(mode="json"),
            )

            db.add(record)

            try:
                db.commit()

            except IntegrityError as exc:
                db.rollback()

                raise HTTPException(
                    status_code=409,
                    detail="Could not create conversation. "
                    "Verify that the customer exists.",
                ) from exc

        return state

    def get(
        self,
        conversation_id: str,
        customer_id: int,
    ) -> ConversationState:

        with SessionLocal() as db:

            record = db.scalar(
                select(Conversation).where(
                    Conversation.conversation_id
                    == conversation_id,
                    Conversation.customer_id
                    == customer_id,
                )
            )

            if record is None:
                raise KeyError("Conversation not found.")

            state = ConversationState.model_validate(
                record.state
            )

            if (
                state.revision != record.revision
                or state.customer_id != record.customer_id
                or state.conversation_id
                != record.conversation_id
            ):
                raise RuntimeError(
                    "Conversation state is inconsistent."
                )

            return state

    def save(
        self,
        state: ConversationState,
        expected_revision: int,
    ) -> None:

        if state.revision <= expected_revision:
            raise ValueError("Invalid state revision.")

        with SessionLocal() as db:

            result = db.execute(
                update(Conversation)
                .where(
                    Conversation.conversation_id
                    == state.conversation_id,
                    Conversation.customer_id
                    == state.customer_id,
                    Conversation.revision
                    == expected_revision,
                )
                .values(
                    revision=state.revision,
                    state=state.model_dump(mode="json"),
                )
            )

            if result.rowcount != 1:
                db.rollback()

                raise ValueError(
                    "Conversation state conflict."
                )

            db.commit()

    def delete(
        self,
        conversation_id: str,
        customer_id: int,
    ) -> None:

        with SessionLocal() as db:

            result = db.execute(
                delete(Conversation).where(
                    Conversation.conversation_id
                    == conversation_id,
                    Conversation.customer_id
                    == customer_id,
                )
            )

            if result.rowcount != 1:
                db.rollback()

                raise KeyError(
                    "Conversation not found."
                )

            db.commit()


conversation_store = ConversationStore()