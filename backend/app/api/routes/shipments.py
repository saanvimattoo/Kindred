
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Order, Shipment, TrackingEvent
from app.schemas.shipment import ShipmentTrackingResponse


router = APIRouter(
    prefix="/customers/{customer_id}/orders/{order_number}/shipments",
    tags=["Shipment Tracking"],
)


@router.get("", response_model=list[ShipmentTrackingResponse])
def get_order_shipments(
    customer_id: int,
    order_number: str,
    db: Session = Depends(get_db),
):
    # Verify that the order belongs to the specified customer.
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

    # Retrieve all shipments associated with the order.
    shipments = db.scalars(
        select(Shipment)
        .where(Shipment.order_id == order.order_id)
        .order_by(Shipment.shipment_id)
    ).all()

    if not shipments:
        return []

    # Retrieve tracking events for all shipments in one query.
    shipment_ids = [shipment.shipment_id for shipment in shipments]

    tracking_events = db.scalars(
        select(TrackingEvent)
        .where(TrackingEvent.shipment_id.in_(shipment_ids))
        .order_by(
            TrackingEvent.occurred_at,
            TrackingEvent.event_id,
        )
    ).all()

    # Group tracking events by shipment ID.
    tracking_event_map = {}

    for event in tracking_events:
        tracking_event_map.setdefault(
            event.shipment_id, []
        ).append(event)

    # Assemble the response.
    results = []

    for shipment in shipments:
        results.append(
            {
                "shipment_id": shipment.shipment_id,
                "carrier": shipment.carrier,
                "tracking_number": shipment.tracking_number,
                "status": shipment.status,
                "estimated_delivery_at": shipment.estimated_delivery_at,
                "actual_delivery_at": shipment.actual_delivery_at,
                "tracking_events": tracking_event_map.get(
                    shipment.shipment_id, []
                ),
            }
        )

    return results
