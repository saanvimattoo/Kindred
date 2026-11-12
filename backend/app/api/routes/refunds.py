
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Order, Refund
from app.schemas.refund import RefundResponse


router = APIRouter(
    prefix="/customers/{customer_id}/orders",
    tags=["Refunds"],
)


@router.get(
    "/{order_number}/refunds",
    response_model=list[RefundResponse],
)
def get_order_refunds(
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

    refunds = db.scalars(
        select(Refund)
        .where(Refund.order_id == order.order_id)
        .order_by(Refund.initiated_at.desc(), Refund.refund_id.desc())
    ).all()

    return refunds
