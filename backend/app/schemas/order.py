
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict


class OrderItemResponse(BaseModel):
    order_item_id: int
    product_id: int
    product_name: str
    sku: str
    quantity: int
    unit_price: Decimal

    model_config = ConfigDict(from_attributes=True)


class ShipmentItemResponse(BaseModel):
    order_item_id: int
    quantity: int


class TrackingEventResponse(BaseModel):
    event_id: int
    status: str
    description: str | None
    location: str | None
    occurred_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ShipmentResponse(BaseModel):
    shipment_id: int
    carrier: str
    tracking_number: str
    status: str
    estimated_delivery_at: datetime | None
    actual_delivery_at: datetime | None
    items: list[ShipmentItemResponse]
    tracking_events: list[TrackingEventResponse]


class OrderDetailResponse(BaseModel):
    order_id: int
    customer_id: int
    order_number: str
    status: str
    order_date: datetime
    total_amount: Decimal
    payment_status: str

    delivery_recipient_name: str
    delivery_phone: str
    delivery_address_line1: str
    delivery_address_line2: str | None
    delivery_city: str
    delivery_state: str
    delivery_postal_code: str
    delivery_country: str

    items: list[OrderItemResponse]
    shipments: list[ShipmentResponse]

class OrderHistoryItemResponse(BaseModel):
    order_id: int
    order_number: str
    order_date: datetime
    status: str
    total_amount: Decimal
    payment_status: str
    shipment_statuses: list[str]

    model_config = ConfigDict(from_attributes=True)
