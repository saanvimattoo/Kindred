
from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field


class SupportTicketCreate(BaseModel):
    order_number: str | None = None
    subject: str = Field(min_length=3, max_length=200)
    description: str = Field(min_length=5)
    category: str = Field(min_length=2, max_length=50)
    priority: str = "normal"
    confirmed: bool


class SupportTicketResponse(BaseModel):
    ticket_id: int
    customer_id: int
    order_id: int | None
    subject: str
    description: str
    category: str
    priority: str
    status: str
    created_at: datetime
    updated_at: datetime
    resolved_at: datetime | None

    model_config = ConfigDict(from_attributes=True)
