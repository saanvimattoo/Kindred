
from pydantic import BaseModel, Field


class AddressChangeRequest(BaseModel):
    recipient_name: str = Field(min_length=1, max_length=150)
    phone: str = Field(min_length=1, max_length=20)
    address_line1: str = Field(min_length=1, max_length=255)
    address_line2: str | None = Field(default=None, max_length=255)
    city: str = Field(min_length=1, max_length=100)
    state: str = Field(min_length=1, max_length=100)
    postal_code: str = Field(min_length=1, max_length=20)
    country: str = Field(min_length=1, max_length=100)
    confirmed: bool


class AddressChangeResponse(BaseModel):
    order_number: str
    message: str
    updated: bool

class AddressChangeEligibilityResponse(BaseModel):
    order_number: str
    order_status: str
    eligible: bool
    reason: str