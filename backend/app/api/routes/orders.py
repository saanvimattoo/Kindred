
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import (
    Order,
    OrderItem,
    Shipment,
    ShipmentItem,
    TrackingEvent,
)
from app.schemas.order import (
    OrderDetailResponse,
    OrderHistoryItemResponse,
)


router = APIRouter(
    prefix="/customers/{customer_id}/orders",
    tags=["Orders"],
)


@router.get("/{order_number}", response_model=OrderDetailResponse)
def get_order(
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

    # Retrieve the purchased items.
    order_items = db.scalars(
        select(OrderItem)
        .where(OrderItem.order_id == order.order_id)
        .order_by(OrderItem.order_item_id)
    ).all()

    # Retrieve shipments belonging to the order.
    shipments = db.scalars(
        select(Shipment)
        .where(Shipment.order_id == order.order_id)
        .order_by(Shipment.shipment_id)
    ).all()

    shipment_ids = [shipment.shipment_id for shipment in shipments]

    # Retrieve shipment-item associations and tracking events in batches.
    shipment_items = []
    tracking_events = []

    if shipment_ids:
        shipment_items = db.scalars(
            select(ShipmentItem).where(
                ShipmentItem.shipment_id.in_(shipment_ids)
            )
        ).all()

        tracking_events = db.scalars(
            select(TrackingEvent)
            .where(TrackingEvent.shipment_id.in_(shipment_ids))
            .order_by(
                TrackingEvent.occurred_at,
                TrackingEvent.event_id,
            )
        ).all()

    # Group shipment items by shipment ID.
    shipment_item_map = {}

    for item in shipment_items:
        shipment_item_map.setdefault(
            item.shipment_id, []
        ).append(
            {
                "order_item_id": item.order_item_id,
                "quantity": item.quantity,
            }
        )

    # Group tracking events by shipment ID.
    tracking_event_map = {}

    for event in tracking_events:
        tracking_event_map.setdefault(
            event.shipment_id, []
        ).append(event)

    # Assemble the shipment responses.
    shipment_responses = []

    for shipment in shipments:
        shipment_responses.append(
            {
                "shipment_id": shipment.shipment_id,
                "carrier": shipment.carrier,
                "tracking_number": shipment.tracking_number,
                "status": shipment.status,
                "estimated_delivery_at": shipment.estimated_delivery_at,
                "actual_delivery_at": shipment.actual_delivery_at,
                "items": shipment_item_map.get(
                    shipment.shipment_id, []
                ),
                "tracking_events": tracking_event_map.get(
                    shipment.shipment_id, []
                ),
            }
        )

    # Return the complete order details.
    return {
        "order_id": order.order_id,
        "customer_id": order.customer_id,
        "order_number": order.order_number,
        "status": order.status,
        "order_date": order.order_date,
        "total_amount": order.total_amount,
        "payment_status": order.payment_status,
        "delivery_recipient_name": order.delivery_recipient_name,
        "delivery_phone": order.delivery_phone,
        "delivery_address_line1": order.delivery_address_line1,
        "delivery_address_line2": order.delivery_address_line2,
        "delivery_city": order.delivery_city,
        "delivery_state": order.delivery_state,
        "delivery_postal_code": order.delivery_postal_code,
        "delivery_country": order.delivery_country,
        "items": order_items,
        "shipments": shipment_responses,
    }



@router.get("", response_model=list[OrderHistoryItemResponse])
def get_customer_orders(
    customer_id: int,
    db: Session = Depends(get_db),
):
    # Fetch all orders belonging to the customer.
    orders = db.scalars(
        select(Order)
        .where(Order.customer_id == customer_id)
        .order_by(Order.order_date.desc())
    ).all()

    if not orders:
        return []

    # Collect order IDs for a single batched shipment query.
    order_ids = [order.order_id for order in orders]

    shipment_rows = db.execute(
        select(Shipment.order_id, Shipment.status)
        .where(Shipment.order_id.in_(order_ids))
    ).all()

    # Group shipment statuses by order ID.
    shipment_status_map = {}

    for order_id, status in shipment_rows:
        shipment_status_map.setdefault(order_id, []).append(status)

    # Assemble the response.
    results = []

    for order in orders:
        results.append(
            {
                "order_id": order.order_id,
                "order_number": order.order_number,
                "order_date": order.order_date,
                "status": order.status,
                "total_amount": order.total_amount,
                "payment_status": order.payment_status,
                "shipment_statuses": shipment_status_map.get(
                    order.order_id, []
                ),
            }
        )

    return results
