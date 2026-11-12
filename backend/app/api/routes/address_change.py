
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Order, OrderEvent
from app.schemas.address_change import (
    AddressChangeEligibilityResponse,
    AddressChangeRequest,
    AddressChangeResponse,
)


router = APIRouter(
    prefix="/customers/{customer_id}/orders",
    tags=["Address Changes"],
)


@router.get(
    "/{order_number}/address-change-eligibility",
    response_model=AddressChangeEligibilityResponse,
)
def check_address_change_eligibility(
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

    eligible = order.status in {"pending", "confirmed", "processing"}

    reason = (
        "The delivery address can be changed."
        if eligible
        else (
            "The delivery address cannot be changed because "
            f"the order status is '{order.status}'."
        )
    )

    return {
        "order_number": order.order_number,
        "order_status": order.status,
        "eligible": eligible,
        "reason": reason,
    }


@router.put(
    "/{order_number}/address",
    response_model=AddressChangeResponse,
)
def update_delivery_address(
    customer_id: int,
    order_number: str,
    request: AddressChangeRequest,
    db: Session = Depends(get_db),
):
    if not request.confirmed:
        raise HTTPException(
            status_code=400,
            detail="Explicit address-change confirmation is required.",
        )

    order = db.scalar(
        select(Order)
        .where(
            Order.customer_id == customer_id,
            Order.order_number == order_number,
        )
        .with_for_update()
    )

    if order is None:
        raise HTTPException(
            status_code=404,
            detail="Order not found for this customer.",
        )

    if order.status not in {"pending", "confirmed", "processing"}:
        raise HTTPException(
            status_code=409,
            detail=(
                "The delivery address cannot be changed because "
                f"the order status is '{order.status}'."
            ),
        )

    previous_address = (
        f"{order.delivery_recipient_name}, "
        f"{order.delivery_phone}, "
        f"{order.delivery_address_line1}, "
        f"{order.delivery_address_line2 or ''}, "
        f"{order.delivery_city}, "
        f"{order.delivery_state}, "
        f"{order.delivery_postal_code}, "
        f"{order.delivery_country}"
    )

    new_address = (
        f"{request.recipient_name}, "
        f"{request.phone}, "
        f"{request.address_line1}, "
        f"{request.address_line2 or ''}, "
        f"{request.city}, "
        f"{request.state}, "
        f"{request.postal_code}, "
        f"{request.country}"
    )

    try:
        order.delivery_recipient_name = request.recipient_name
        order.delivery_phone = request.phone
        order.delivery_address_line1 = request.address_line1
        order.delivery_address_line2 = request.address_line2
        order.delivery_city = request.city
        order.delivery_state = request.state
        order.delivery_postal_code = request.postal_code
        order.delivery_country = request.country

        db.add(
            OrderEvent(
                order_id=order.order_id,
                event_type="delivery_address_changed",
                previous_value=previous_address,
                new_value=new_address,
                description="Delivery address updated after customer confirmation.",
            )
        )

        db.commit()

    except Exception:
        db.rollback()
        raise

    return {
        "order_number": order.order_number,
        "message": "Delivery address updated successfully.",
        "updated": True,
    }
