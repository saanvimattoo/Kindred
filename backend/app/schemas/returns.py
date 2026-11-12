
from pydantic import BaseModel, Field


class ReturnItemRequest(BaseModel):
    order_item_id: int
    quantity: int = Field(gt=0)
    reason: str


class ReturnRequest(BaseModel):
    items: list[ReturnItemRequest] = Field(min_length=1)
    confirmed: bool


class ReturnEligibilityResponse(BaseModel):
    order_number: str
    eligible: bool
    reason: str


class ReturnResponse(BaseModel):
    return_id: int
    order_number: str
    status: str
    message: str
