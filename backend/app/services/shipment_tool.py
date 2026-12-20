from sqlalchemy.orm import Session

from app.services.shipment_service import (
    OrderNotFoundError,
    get_shipments_for_order,
)


def get_shipment_tracking(
    db: Session,
    customer_id: int,
    order_number: str,
) -> dict:
    """
    Retrieve shipment tracking information for a customer's order.

    The shipment service verifies that the order belongs to
    the specified customer before returning any information.
    """

    try:
        shipments = get_shipments_for_order(
            db=db,
            customer_id=customer_id,
            order_number=order_number,
        )

        return {
            "success": True,
            "order_number": order_number,
            "shipments": [
                shipment.model_dump(mode="json")
                for shipment in shipments
            ],
        }

    except OrderNotFoundError:
        return {
            "success": False,
            "error": "Order not found for this customer.",
        }