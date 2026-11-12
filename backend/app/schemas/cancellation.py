
from pydantic import BaseModel, ConfigDict, Field


class CancellationEligibilityResponse(BaseModel):
    order_number: str
    order_status: str
    eligible: bool
    reason: str


class CancelOrderRequest(BaseModel):
    confirmed: bool
    reason: str | None = Field(default=None, max_length=500)


class CancelOrderResponse(BaseModel):
    order_number: str
    previous_status: str
    current_status: str
    message: str

    model_config = ConfigDict(from_attributes=True)
