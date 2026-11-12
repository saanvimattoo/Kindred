
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Order, OrderEvent, OrderItem, Return as OrderReturn, ReturnItem
from app.schemas.returns import (
    ReturnEligibilityResponse,
    ReturnRequest,
    ReturnResponse,
)


router = APIRouter(
    prefix="/customers/{customer_id}/orders",
    tags=["Returns"],
)


@router.get(
    "/{order_number}/return-eligibility",
    response_model=ReturnEligibilityResponse,
)
def check_return_eligibility(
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
        raise HTTPException(404, "Order not found for this customer.")

    eligible = order.status == "delivered"

    return {
        "order_number": order.order_number,
        "eligible": eligible,
        "reason": (
            "This order is eligible for a return."
            if eligible
            else "Only delivered orders can be returned."
        ),
    }


@router.post(
    "/{order_number}/returns",
    response_model=ReturnResponse,
)
def create_return(
    customer_id: int,
    order_number: str,
    request: ReturnRequest,
    db: Session = Depends(get_db),
):
    if not request.confirmed:
        raise HTTPException(
            400, "Explicit return confirmation is required."
        )

    allowed_reasons = {"wrong_item", "defective"}

    for item in request.items:
        if item.reason not in allowed_reasons:
            raise HTTPException(
                422,
                "Return reason must be 'wrong_item' or 'defective'.",
            )

    item_ids = [item.order_item_id for item in request.items]

    if len(item_ids) != len(set(item_ids)):
        raise HTTPException(
            422, "Each order item must appear only once in a return request."
        )

    # Lock the order to serialize return requests for the same order.
    order = db.scalar(
        select(Order)
        .where(
            Order.customer_id == customer_id,
            Order.order_number == order_number,
        )
        .with_for_update()
    )

    if order is None:
        raise HTTPException(404, "Order not found for this customer.")

    if order.status != "delivered":
        raise HTTPException(
            409, "Only delivered orders can be returned."
        )

    # Ensure every requested item belongs to this order.
    order_items = db.scalars(
        select(OrderItem).where(
            OrderItem.order_id == order.order_id,
            OrderItem.order_item_id.in_(item_ids),
        )
    ).all()

    order_item_map = {
        item.order_item_id: item for item in order_items
    }

    if len(order_item_map) != len(item_ids):
        raise HTTPException(
            404, "One or more items do not belong to this order."
        )

    # Count quantities already requested, approved, received or completed.
    previous_returns = db.execute(
        select(
            ReturnItem.order_item_id,
            func.sum(ReturnItem.quantity),
        )
        .join(
            OrderReturn,
            OrderReturn.return_id == ReturnItem.return_id,
        )
        .where(
            ReturnItem.order_item_id.in_(item_ids),
            OrderReturn.status.notin_(["rejected", "cancelled"]),
            ReturnItem.status.notin_(["rejected", "cancelled"]),
        )
        .group_by(ReturnItem.order_item_id)
    ).all()

    returned_quantity_map = {
        item_id: quantity for item_id, quantity in previous_returns
    }

    # Validate requested quantities against purchased quantities.
    for requested_item in request.items:
        purchased_item = order_item_map[requested_item.order_item_id]
        already_returned = returned_quantity_map.get(
            requested_item.order_item_id, 0
        )

        if already_returned + requested_item.quantity > purchased_item.quantity:
            raise HTTPException(
                409,
                f"Requested return quantity exceeds the remaining "
                f"quantity for item {requested_item.order_item_id}.",
            )

    try:
        return_record = OrderReturn(
            order_id=order.order_id,
            status="requested",
        )

        db.add(return_record)
        db.flush()

        for requested_item in request.items:
            db.add(
                ReturnItem(
                    return_id=return_record.return_id,
                    order_item_id=requested_item.order_item_id,
                    quantity=requested_item.quantity,
                    reason=requested_item.reason,
                    status="requested",
                )
            )

        db.add(
            OrderEvent(
                order_id=order.order_id,
                event_type="return_requested",
                previous_value=None,
                new_value="requested",
                description=(
                    f"Return {return_record.return_id} requested "
                    f"for {len(request.items)} item(s)."
                ),
            )
        )

        db.commit()

    except Exception:
        db.rollback()
        raise

    return {
        "return_id": return_record.return_id,
        "order_number": order.order_number,
        "status": return_record.status,
        "message": "Return request created successfully.",
    }
