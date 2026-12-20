from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Order, OrderItem, Return as OrderReturn, ReturnItem


def get_returnable_items(
    db: Session,
    customer_id: int,
    order_number: str,
) -> dict:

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

    if order.status != "delivered":
        return {
            "order_number": order_number,
            "eligible": False,
            "reason": "Only delivered orders can be returned.",
            "items": [],
        }

    order_items = db.scalars(
        select(OrderItem)
        .where(OrderItem.order_id == order.order_id)
        .order_by(OrderItem.order_item_id)
    ).all()

    item_ids = [item.order_item_id for item in order_items]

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

    returned_quantities = {
        item_id: quantity
        for item_id, quantity in previous_returns
    }

    items = []

    for item in order_items:
        already_returned = int(
            returned_quantities.get(item.order_item_id, 0)
        )

        remaining = max(
            0, item.quantity - already_returned
        )

        items.append({
            "order_item_id": item.order_item_id,
            "product_name": item.product_name,
            "sku": item.sku,
            "purchased_quantity": item.quantity,
            "already_returned_quantity": already_returned,
            "returnable_quantity": remaining,
        })

    eligible = any(
        item["returnable_quantity"] > 0
        for item in items
    )

    return {
        "order_number": order_number,
        "eligible": eligible,
        "reason": (
            "Items are available for return."
            if eligible
            else "No remaining items are available for return."
        ),
        "items": items,
        "allowed_reasons": ["wrong_item", "defective"],
    }