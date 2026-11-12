
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from sqlalchemy import select

from app.database import SessionLocal
from app.models import (
    Address,
    Customer,
    Order,
    OrderEvent,
    OrderItem,
    Product,
    Shipment,
    ShipmentItem,
    TrackingEvent,
)


def get_or_create_customer(db, name, email, phone):
    customer = db.scalar(
        select(Customer).where(Customer.email == email)
    )

    if customer is None:
        customer = Customer(
            name=name,
            email=email,
            phone=phone,
            status="active",
        )
        db.add(customer)
        db.flush()

    return customer


def get_or_create_address(db, customer, address_data):
    address = db.scalar(
        select(Address).where(
            Address.customer_id == customer.customer_id,
            Address.label == address_data["label"],
            Address.address_line1 == address_data["address_line1"],
        )
    )

    if address is None:
        address = Address(
            customer_id=customer.customer_id,
            **address_data,
        )
        db.add(address)
        db.flush()

    return address


def get_or_create_product(db, sku, name, description, price):
    product = db.scalar(
        select(Product).where(Product.sku == sku)
    )

    if product is None:
        product = Product(
            sku=sku,
            name=name,
            description=description,
            current_price=Decimal(price),
            status="active",
        )
        db.add(product)
        db.flush()

    return product


def get_or_create_order(
    db,
    customer,
    order_number,
    status,
    order_date,
    total_amount,
    address,
):
    order = db.scalar(
        select(Order).where(Order.order_number == order_number)
    )

    if order is None:
        order = Order(
            customer_id=customer.customer_id,
            order_number=order_number,
            status=status,
            order_date=order_date,
            total_amount=Decimal(total_amount),
            payment_status="paid",
            delivery_recipient_name=address.recipient_name,
            delivery_phone=address.phone,
            delivery_address_line1=address.address_line1,
            delivery_address_line2=address.address_line2,
            delivery_city=address.city,
            delivery_state=address.state,
            delivery_postal_code=address.postal_code,
            delivery_country=address.country,
        )
        db.add(order)
        db.flush()

    elif order.customer_id != customer.customer_id:
        raise ValueError(
            f"Order number {order_number} already belongs to another customer."
        )

    return order


def ensure_order_item(db, order, product, quantity, unit_price):
    item = db.scalar(
        select(OrderItem).where(
            OrderItem.order_id == order.order_id,
            OrderItem.product_id == product.product_id,
        )
    )

    if item is None:
        item = OrderItem(
            order_id=order.order_id,
            product_id=product.product_id,
            product_name=product.name,
            sku=product.sku,
            quantity=quantity,
            unit_price=Decimal(unit_price),
        )
        db.add(item)
        db.flush()

    return item


def ensure_order_event(db, order, event_type, new_value, description):
    event = db.scalar(
        select(OrderEvent).where(
            OrderEvent.order_id == order.order_id,
            OrderEvent.event_type == event_type,
            OrderEvent.new_value == new_value,
        )
    )

    if event is None:
        db.add(
            OrderEvent(
                order_id=order.order_id,
                event_type=event_type,
                new_value=new_value,
                description=description,
            )
        )


def get_or_create_shipment(
    db,
    order,
    carrier,
    tracking_number,
    status,
    estimated_delivery_at,
    actual_delivery_at=None,
):
    shipment = db.scalar(
        select(Shipment).where(
            Shipment.carrier == carrier,
            Shipment.tracking_number == tracking_number,
        )
    )

    if shipment is None:
        shipment = Shipment(
            order_id=order.order_id,
            carrier=carrier,
            tracking_number=tracking_number,
            status=status,
            estimated_delivery_at=estimated_delivery_at,
            actual_delivery_at=actual_delivery_at,
        )
        db.add(shipment)
        db.flush()

    elif shipment.order_id != order.order_id:
        raise ValueError(
            f"Tracking number {tracking_number} belongs to another order."
        )

    return shipment


def ensure_shipment_item(db, shipment, order_item, quantity):
    existing = db.get(
        ShipmentItem,
        (shipment.shipment_id, order_item.order_item_id),
    )

    if existing is None:
        db.add(
            ShipmentItem(
                shipment_id=shipment.shipment_id,
                order_item_id=order_item.order_item_id,
                quantity=quantity,
            )
        )


def ensure_tracking_event(
    db, shipment, status, description, location, occurred_at
):
    event = db.scalar(
        select(TrackingEvent).where(
            TrackingEvent.shipment_id == shipment.shipment_id,
            TrackingEvent.status == status,
            TrackingEvent.description == description,
            TrackingEvent.location == location,
        )
    )

    if event is None:
        db.add(
            TrackingEvent(
                shipment_id=shipment.shipment_id,
                status=status,
                description=description,
                location=location,
                occurred_at=occurred_at,
            )
        )


def seed_database():
    now = datetime.now(timezone.utc)

    with SessionLocal.begin() as db:
        # 1. Customers
        alex = get_or_create_customer(
            db,
            "Alex Morgan",
            "alex.morgan@example.com",
            "9876543210",
        )

        priya = get_or_create_customer(
            db,
            "Priya Sharma",
            "priya.sharma@example.com",
            "9876543211",
        )

        # 2. Saved addresses
        alex_address = get_or_create_address(
            db,
            alex,
            {
                "label": "Home",
                "recipient_name": "Alex Morgan",
                "phone": "9876543210",
                "address_line1": "12 Example Street",
                "address_line2": "Madhapur",
                "city": "Hyderabad",
                "state": "Telangana",
                "postal_code": "500081",
                "country": "India",
                "is_default": True,
            },
        )

        priya_address = get_or_create_address(
            db,
            priya,
            {
                "label": "Home",
                "recipient_name": "Priya Sharma",
                "phone": "9876543211",
                "address_line1": "24 Sample Road",
                "address_line2": "Banjara Hills",
                "city": "Hyderabad",
                "state": "Telangana",
                "postal_code": "500034",
                "country": "India",
                "is_default": True,
            },
        )

        # 3. Products
        headphones = get_or_create_product(
            db,
            "DEMO-AUDIO-001",
            "Wireless Headphones",
            "Over-ear wireless headphones",
            "2499.00",
        )

        bottle = get_or_create_product(
            db,
            "DEMO-HOME-001",
            "Insulated Water Bottle",
            "Stainless steel insulated bottle",
            "799.00",
        )

        keyboard = get_or_create_product(
            db,
            "DEMO-TECH-001",
            "Mechanical Keyboard",
            "Compact mechanical keyboard",
            "1899.00",
        )

        backpack = get_or_create_product(
            db,
            "DEMO-BAG-001",
            "Everyday Backpack",
            "Water-resistant everyday backpack",
            "1599.00",
        )

        # 4. Order 1: Processing, not yet shipped
        order1 = get_or_create_order(
            db, alex, "DEMO-ORD-1001", "processing",
            now - timedelta(days=1), "3298.00", alex_address,
        )

        ensure_order_item(db, order1, headphones, 1, "2499.00")
        ensure_order_item(db, order1, bottle, 1, "799.00")
        ensure_order_event(
            db, order1, "status_changed", "processing",
            "Order is being prepared for dispatch.",
        )

        # 5. Order 2: Shipped and in transit
        order2 = get_or_create_order(
            db, alex, "DEMO-ORD-1002", "shipped",
            now - timedelta(days=3), "1899.00", alex_address,
        )

        item2 = ensure_order_item(
            db, order2, keyboard, 1, "1899.00"
        )
        ensure_order_event(
            db, order2, "status_changed", "shipped",
            "Order has been dispatched.",
        )

        shipment2 = get_or_create_shipment(
            db, order2, "DemoExpress", "DEMO-TRK-1002",
            "in_transit", now + timedelta(days=1),
        )

        ensure_shipment_item(db, shipment2, item2, 1)

        ensure_tracking_event(
            db, shipment2, "picked_up",
            "Package picked up by carrier.",
            "Hyderabad Distribution Centre",
            order2.order_date + timedelta(hours=8),
        )

        ensure_tracking_event(
            db, shipment2, "in_transit",
            "Package is moving through the carrier network.",
            "Hyderabad Sorting Facility",
            order2.order_date + timedelta(hours=24),
        )

        # 6. Order 3: Shipment delayed
        order3 = get_or_create_order(
            db, priya, "DEMO-ORD-1003", "shipped",
            now - timedelta(days=5), "1599.00", priya_address,
        )

        item3 = ensure_order_item(
            db, order3, backpack, 1, "1599.00"
        )
        ensure_order_event(
            db, order3, "status_changed", "shipped",
            "Order has been dispatched.",
        )

        shipment3 = get_or_create_shipment(
            db, order3, "DemoExpress", "DEMO-TRK-1003",
            "delayed", now + timedelta(days=2),
        )

        ensure_shipment_item(db, shipment3, item3, 1)

        ensure_tracking_event(
            db, shipment3, "picked_up",
            "Package picked up by carrier.",
            "Hyderabad Distribution Centre",
            order3.order_date + timedelta(hours=8),
        )

        ensure_tracking_event(
            db, shipment3, "in_transit",
            "Package is moving through the carrier network.",
            "Hyderabad Sorting Facility",
            order3.order_date + timedelta(hours=24),
        )

        ensure_tracking_event(
            db, shipment3, "delayed",
            "Delivery delayed due to an operational issue.",
            "Regional Sorting Facility",
            order3.order_date + timedelta(hours=72),
        )

        # 7. Order 4: Successfully delivered
        order4 = get_or_create_order(
            db, priya, "DEMO-ORD-1004", "delivered",
            now - timedelta(days=10), "1598.00", priya_address,
        )

        item4 = ensure_order_item(
            db, order4, bottle, 2, "799.00"
        )
        ensure_order_event(
            db, order4, "status_changed", "delivered",
            "Order has been delivered.",
        )

        delivery_time = order4.order_date + timedelta(days=2)

        shipment4 = get_or_create_shipment(
            db, order4, "DemoExpress", "DEMO-TRK-1004",
            "delivered",
            order4.order_date + timedelta(days=3),
            delivery_time,
        )

        ensure_shipment_item(db, shipment4, item4, 2)

        ensure_tracking_event(
            db, shipment4, "picked_up",
            "Package picked up by carrier.",
            "Hyderabad Distribution Centre",
            order4.order_date + timedelta(hours=8),
        )

        ensure_tracking_event(
            db, shipment4, "in_transit",
            "Package is moving through the carrier network.",
            "Hyderabad Sorting Facility",
            order4.order_date + timedelta(hours=24),
        )

        ensure_tracking_event(
            db, shipment4, "out_for_delivery",
            "Package is out for delivery.",
            "Hyderabad Local Delivery Centre",
            order4.order_date + timedelta(days=1),
        )

        ensure_tracking_event(
            db, shipment4, "delivered",
            "Package delivered successfully.",
            "Customer delivery address",
            delivery_time,
        )

    print("Demo data seeded successfully.")
    print("Customers: alex.morgan@example.com, priya.sharma@example.com")
    print("Orders: DEMO-ORD-1001 through DEMO-ORD-1004")


if __name__ == "__main__":
    seed_database()
