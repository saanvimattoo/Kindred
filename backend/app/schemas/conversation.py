from enum import Enum
from typing import Any
from pydantic import BaseModel, Field


class Intent(str, Enum):
    UNKNOWN = "unknown"
    ORDER_HISTORY = "order_history"
    ORDER_DETAILS = "order_details"
    TRACK_ORDER = "track_order"
    DELIVERY_DELAY = "delivery_delay"
    CANCEL_ORDER = "cancel_order"
    CHANGE_ADDRESS = "change_address"
    RETURN_ORDER = "return_order"
    REFUND_STATUS = "refund_status"
    DELIVERY_INFORMATION = "delivery_information"
    SUPPORT_TICKET = "support_ticket"


class ConversationStage(str, Enum):
    IDLE = "idle"
    COLLECTING = "collecting"
    AWAITING_CONFIRMATION = "awaiting_confirmation"
    EXECUTING = "executing"
    COMPLETED = "completed"
    DISCARDED = "discarded"
    FAILED = "failed"


class PendingAction(BaseModel):
    action_id: str
    intent: Intent
    customer_id: int
    order_number: str
    parameters: dict[str, Any] = Field(default_factory=dict)


class ConversationState(BaseModel):
    conversation_id: str
    customer_id: int
    intent: Intent = Intent.UNKNOWN
    stage: ConversationStage = ConversationStage.IDLE
    order_number: str | None = None
    collected_fields: dict[str, Any] = Field(default_factory=dict)
    missing_fields: list[str] = Field(default_factory=list)
    pending_action: PendingAction | None = None
    last_error: str | None = None
    revision: int = 0