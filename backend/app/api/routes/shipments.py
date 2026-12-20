
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.shipment import ShipmentTrackingResponse
from app.services.shipment_service import (
    OrderNotFoundError,
    get_shipments_for_order,
)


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
    try:
        return get_shipments_for_order(
            db=db,
            customer_id=customer_id,
            order_number=order_number,
        )

    except OrderNotFoundError as exc:
        raise HTTPException(
            status_code=404,
            detail=str(exc),
        ) from exc
