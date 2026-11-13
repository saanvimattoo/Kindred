
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Order, Shipment, TrackingEvent
from app.schemas.delivery import (
    DeliveryConfirmationResponse,
    ShipmentDeliveryResponse,
)


router = APIRouter(
    prefix="/customers/{customer_id}/orders",
    tags=["Delivery"],
)


@router.get(
    "/{order_number}/delivery",
    response_model=list[ShipmentDeliveryResponse],
)
def get_delivery_information(
    customer_id: int,
    order_number: str,
    db: Session = Depends(get_db),
):
    order = db.scalar(
        select(Order).where(
            Order.customer_id == customer_id,
            Order.order_number == order_number,
        )
    )

    if order is None:
        raise HTTPException(
            status_code=404,
            detail="Order not found for this customer.",
        )

    shipments = db.scalars(
        select(Shipment)
        .where(Shipment.order_id == order.order_id)
        .order_by(Shipment.shipment_id)
    ).all()

    if not shipments:
        return []

    shipment_ids = [shipment.shipment_id for shipment in shipments]

    # Retrieve delivered events for all shipments in one query.
    events = db.scalars(
        select(TrackingEvent)
        .where(
            TrackingEvent.shipment_id.in_(shipment_ids),
            TrackingEvent.status == "delivered",
        )
        .order_by(
            TrackingEvent.occurred_at.desc(),
            TrackingEvent.event_id.desc(),
        )
    ).all()

    # Keep the latest delivered event for each shipment.
    delivery_event_map = {}

    for event in events:
        if event.shipment_id not in delivery_event_map:
            delivery_event_map[event.shipment_id] = event

    results = []

    for shipment in shipments:
        event = delivery_event_map.get(shipment.shipment_id)

        confirmation = None

        if event:
            confirmation = {
                "description": event.description,
                "location": event.location,
                "occurred_at": event.occurred_at,
            }

        results.append(
            {
                "shipment_id": shipment.shipment_id,
                "carrier": shipment.carrier,
                "tracking_number": shipment.tracking_number,
                "shipment_status": shipment.status,
                "estimated_delivery_at": shipment.estimated_delivery_at,
                "actual_delivery_at": shipment.actual_delivery_at,
                "delivery_confirmation": confirmation,
            }
        )

    return results
