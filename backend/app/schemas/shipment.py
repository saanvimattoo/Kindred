
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class TrackingEventResponse(BaseModel):
    event_id: int
    status: str
    description: str | None
    location: str | None
    occurred_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ShipmentTrackingResponse(BaseModel):
    shipment_id: int
    carrier: str
    tracking_number: str
    status: str
    estimated_delivery_at: datetime | None
    actual_delivery_at: datetime | None
    tracking_events: list[TrackingEventResponse]

    model_config = ConfigDict(from_attributes=True)
