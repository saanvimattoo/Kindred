
from datetime import datetime

from pydantic import BaseModel


class DeliveryConfirmationResponse(BaseModel):
    description: str | None
    location: str | None
    occurred_at: datetime


class ShipmentDeliveryResponse(BaseModel):
    shipment_id: int
    carrier: str
    tracking_number: str
    shipment_status: str
    estimated_delivery_at: datetime | None
    actual_delivery_at: datetime | None
    delivery_confirmation: DeliveryConfirmationResponse | None
