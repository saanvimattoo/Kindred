
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.database import get_db
from app.services.agent_service import run_agent


router = APIRouter(prefix="/conversations", tags=["Conversations"])


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=4000)


class ConversationRequest(BaseModel):
    customer_id: int
    message: str = Field(min_length=1, max_length=4000)
    history: list[ChatMessage] = Field(default_factory=list)


class ConversationResponse(BaseModel):
    reply: str


@router.post("/chat", response_model=ConversationResponse)
async def chat(
    request: ConversationRequest,
    db: Session = Depends(get_db),
):
    messages = [
        message.model_dump()
        for message in request.history[-20:]
    ]

    messages.append({
        "role": "user",
        "content": request.message,
    })

    try:
        reply = await run_agent(
            messages=messages,
            db=db,
            customer_id=request.customer_id,
        )

        return ConversationResponse(reply=reply)

    except RuntimeError as exc:
        raise HTTPException(
            status_code=503,
            detail=str(exc),
        ) from exc
from app.services.conversation_controller import process_message


class StatefulConversationRequest(BaseModel):
    customer_id: int
    conversation_id: str | None = None
    message: str = Field(min_length=1, max_length=4000)


class StatefulConversationResponse(BaseModel):
    conversation_id: str
    reply: str
    intent: str
    stage: str
    revision: int


@router.post(
    "/stateful-chat",
    response_model=StatefulConversationResponse,
)
async def stateful_chat(
    request: StatefulConversationRequest,
    db: Session = Depends(get_db),
):
    return await process_message(
        customer_id=request.customer_id,
        conversation_id=request.conversation_id,
        message=request.message,
        db=db,
    )