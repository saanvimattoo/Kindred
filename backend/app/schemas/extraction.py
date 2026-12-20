from enum import Enum

from pydantic import BaseModel, Field

from app.schemas.conversation import Intent


class ConversationSignal(str, Enum):
    NONE = "none"
    CONFIRM = "confirm"
    REJECT = "reject"
    CORRECT = "correct"


class ExtractedInformation(BaseModel):
    intent: Intent = Intent.UNKNOWN
    signal: ConversationSignal = ConversationSignal.NONE

    order_number: str | None = None
    product_name: str | None = None
    item_index: int | None = Field(default=None, gt=0)
    quantity: int | None = Field(default=None, gt=0)
    reason: str | None = None

    recipient_name: str | None = None
    phone: str | None = None
    address_line1: str | None = None
    address_line2: str | None = None
    city: str | None = None
    state: str | None = None
    postal_code: str | None = None
    country: str | None = None

    issue_description: str | None = None