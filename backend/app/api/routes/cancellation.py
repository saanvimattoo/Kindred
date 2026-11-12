
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.models import OrderEvent
from app.schemas.cancellation import CancelOrderRequest, CancelOrderResponse
from app.database import get_db
from app.models import Order
from app.schemas.cancellation import CancellationEligibilityResponse


router = APIRouter(
    prefix="/customers/{customer_id}/orders",
    tags=["Cancellation"],
)


@router.get(
    "/{order_number}/cancellation-eligibility",
    response_model=CancellationEligibilityResponse,
)
def check_cancellation_eligibility(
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

    eligible = order.status == "processing"

    if eligible:
        reason = "This order can be cancelled."
    else:
        reason = (
            f"This order cannot be cancelled because its "
            f"current status is '{order.status}'."
        )

    return {
        "order_number": order.order_number,
        "order_status": order.status,
        "eligible": eligible,
        "reason": reason,
    }

@router.post(
    "/{order_number}/cancel",
    response_model=CancelOrderResponse,
)
def cancel_order(
    customer_id: int,
    order_number: str,
    request: CancelOrderRequest,
    db: Session = Depends(get_db),
):
    if not request.confirmed:
        raise HTTPException(
            status_code=400,
            detail="Explicit cancellation confirmation is required.",
        )

    # Lock the order row to prevent concurrent cancellation attempts.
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

    if order.status != "processing":
        raise HTTPException(
            status_code=409,
            detail=f"Order cannot be cancelled in its current status: {order.status}.",
        )

    previous_status = order.status

    try:
        order.status = "cancelled"

        event = OrderEvent(
            order_id=order.order_id,
            event_type="order_cancelled",
            previous_value=previous_status,
            new_value="cancelled",
            description=request.reason or "Order cancelled by customer.",
        )

        db.add(event)
        db.commit()

    except Exception:
        db.rollback()
        raise

    return {
        "order_number": order.order_number,
        "previous_status": previous_status,
        "current_status": order.status,
        "message": "Order cancelled successfully.",
    }
