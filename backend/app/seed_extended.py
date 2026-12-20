import random
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from sqlalchemy import select, text

from app.database import SessionLocal
from app.models import (
    Customer,
    Address,
    Product,
    Order,
    OrderItem,
    Shipment,
    ShipmentItem,
    TrackingEvent,
    Return,
    ReturnItem,
    Refund,
    OrderEvent,
    SupportTicket,
)


rng = random.Random(42)
NOW = datetime.now(timezone.utc)

FIRST_NAMES = [
    "Aarav", "Ananya", "Rohan", "Meera", "Kabir",
    "Ishita", "Arjun", "Diya", "Rahul", "Naina",
    "Aditya", "Riya", "Karan", "Tara", "Dev",
    "Aditi", "Vikram", "Sara", "Neel", "Maya",
]

LAST_NAMES = [
    "Sharma", "Mehta", "Kapoor", "Rao", "Verma",
    "Shah", "Malhotra", "Patel", "Gupta", "Singh",
]

CITIES = [
    ("Hyderabad", "Telangana", "500081"),
    ("Mumbai", "Maharashtra", "400053"),
    ("Bengaluru", "Karnataka", "560034"),
    ("New Delhi", "Delhi", "110016"),
    ("Pune", "Maharashtra", "411014"),
    ("Jaipur", "Rajasthan", "302017"),
    ("Chennai", "Tamil Nadu", "600028"),
    ("Ghaziabad", "Uttar Pradesh", "201014"),
]

CATALOG = [
    ("Wireless Headphones", 2499),
    ("Bluetooth Speaker", 1799),
    ("Mechanical Keyboard", 3299),
    ("Wireless Mouse", 899),
    ("USB-C Charging Cable", 399),
    ("Power Bank", 1499),
    ("Laptop Stand", 1299),
    ("Phone Stand", 499),
    ("Desk Lamp", 1199),
    ("Wireless Earbuds", 1999),
    ("Canvas Tote Bag", 699),
    ("Travel Backpack", 1899),
    ("Laptop Sleeve", 899),
    ("Crossbody Bag", 1299),
    ("Travel Pouch", 499),
    ("Card Holder", 399),
    ("Classic Sunglasses", 999),
    ("Cotton Cap", 599),
    ("Everyday Wallet", 799),
    ("Travel Organizer", 699),
    ("Ceramic Coffee Mug", 449),
    ("Insulated Water Bottle", 899),
    ("Glass Tumbler", 599),
    ("Stainless Steel Flask", 1099),
    ("Reusable Lunch Box", 799),
    ("Ceramic Dinner Plate", 649),
    ("Bamboo Cutlery Set", 399),
    ("French Press", 1299),
    ("Tea Infuser", 349),
    ("Coffee Travel Cup", 799),
    ("Scented Candle", 599),
    ("Reed Diffuser", 899),
    ("Cotton Cushion Cover", 499),
    ("Woven Throw Blanket", 1499),
    ("Decorative Vase", 799),
    ("Storage Basket", 699),
    ("Wall Clock", 1199),
    ("Bedside Organizer", 599),
    ("Table Planter", 449),
    ("Wooden Photo Frame", 549),
    ("Hardcover Journal", 499),
    ("Weekly Planner", 599),
    ("Gel Pen Set", 299),
    ("Desk Organizer", 699),
    ("Sketchbook", 449),
    ("Notebook Set", 549),
    ("Pencil Case", 349),
    ("Bookmark Set", 199),
    ("Reading Light", 699),
    ("Drawing Kit", 999),
]

CARRIERS = [
    "Kindred Express",
    "SwiftParcel",
    "ParcelRoute",
]

SCENARIOS = [
    "processing",
    "delayed",
    "delivered",
    "in_transit",
    "pending_refund",
    "completed_refund",
    "partial_return",
    "split_shipment",
    "cancelled",
    "confirmed",
]

ADDRESS_FIELDS = [
    "recipient_name",
    "phone",
    "address_line1",
    "address_line2",
    "city",
    "state",
    "postal_code",
    "country",
]


def days_ago(days):
    return NOW - timedelta(days=days)


def add_record(db, model, **values):
    record = model(**values)
    db.add(record)
    db.flush()
    return record


def get_or_create(db, model, lookup, values):

    record = db.scalar(
        select(model).filter_by(**lookup)
    )

    if record is not None:
        return record

    return add_record(
        db, model, **lookup, **values
    )


def create_customers(db):

    customers = []

    for i, first_name in enumerate(FIRST_NAMES, start=1):

        name = (
            f"{first_name} "
            f"{LAST_NAMES[(i - 1) % len(LAST_NAMES)]}"
        )

        customer = get_or_create(
            db,
            Customer,
            {
                "email": f"customer{i:02d}@kindred.example"
            },
            {
                "name": name,
                "phone": f"000000{i:04d}",
                "status": "active",
            },
        )

        city, state, postal_code = CITIES[
            (i - 1) % len(CITIES)
        ]

        addresses = []

        for label in ["Home", "Work"]:

            address = get_or_create(
                db,
                Address,
                {
                    "customer_id": customer.customer_id,
                    "label": label,
                },
                {
                    "recipient_name": customer.name,
                    "phone": customer.phone,
                    "address_line1": (
                        f"{i * 7} Sample "
                        f"{'Residency' if label == 'Home' else 'Business Park'}"
                    ),
                    "address_line2": "Demo District",
                    "city": city,
                    "state": state,
                    "postal_code": postal_code,
                    "country": "India",
                    "is_default": label == "Home",
                },
            )

            addresses.append(address)

        customers.append((customer, addresses))

    return customers


def create_products(db):

    products = []

    for i, (name, price) in enumerate(CATALOG, start=1):

        product = get_or_create(
            db,
            Product,
            {"sku": f"KND-SKU-{i:04d}"},
            {
                "name": name,
                "description": (
                    f"{name} from the Kindred demo collection."
                ),
                "current_price": Decimal(str(price)),
                "status": "active",
            },
        )

        products.append(product)

    return products


def add_order_event(
    db, order, event_type, previous,
    current, description, occurred_at
):

    add_record(
        db,
        OrderEvent,
        order_id=order.order_id,
        event_type=event_type,
        previous_value=previous,
        new_value=current,
        description=description,
        created_at=occurred_at,
    )


def create_shipment(
    db, order, items, status, index=1
):

    placed = order.order_date

    eta = placed + timedelta(days=5)
    actual = None

    if status == "delivered":
        actual = placed + timedelta(days=4)

    shipment = add_record(
        db,
        Shipment,
        order_id=order.order_id,
        carrier=rng.choice(CARRIERS),
        tracking_number=(
            f"KND-TRK-{order.order_number.split('-')[-1]}"
            f"-{index}"
        ),
        status=status,
        estimated_delivery_at=eta,
        actual_delivery_at=actual,
    )

    for item in items:

        add_record(
            db,
            ShipmentItem,
            shipment_id=shipment.shipment_id,
            order_item_id=item.order_item_id,
            quantity=item.quantity,
        )

    events = [
        (
            "created",
            "Shipment information received.",
            "Fulfilment Centre",
            placed + timedelta(hours=2),
        ),
        (
            "packed",
            "Package packed and ready for dispatch.",
            "Fulfilment Centre",
            placed + timedelta(hours=12),
        ),
        (
            "shipped",
            "Package handed over to the carrier.",
            "Origin Sorting Facility",
            placed + timedelta(days=1),
        ),
        (
            "in_transit",
            "Package moving through the carrier network.",
            "Regional Sorting Facility",
            placed + timedelta(days=2),
        ),
    ]

    if status == "delayed":

        events.append((
            "delayed",
            "Delivery delayed due to an operational issue.",
            "Regional Sorting Facility",
            placed + timedelta(days=6),
        ))

    elif status == "delivered":

        events.extend([
            (
                "out_for_delivery",
                "Package is out for delivery.",
                order.delivery_city,
                actual - timedelta(hours=6),
            ),
            (
                "delivered",
                "Package delivered successfully.",
                "Customer delivery address",
                actual,
            ),
        ])

    for event_status, description, location, occurred in events:

        add_record(
            db,
            TrackingEvent,
            shipment_id=shipment.shipment_id,
            status=event_status,
            description=description,
            location=location,
            occurred_at=occurred,
        )

    return shipment


def create_return(db, order, item, status):

    requested = order.order_date + timedelta(days=6)

    return_record = add_record(
        db,
        Return,
        order_id=order.order_id,
        status=status,
        requested_at=requested,
        resolved_at=(
            requested + timedelta(days=4)
            if status == "completed"
            else None
        ),
    )

    add_record(
        db,
        ReturnItem,
        return_id=return_record.return_id,
        order_item_id=item.order_item_id,
        quantity=1,
        reason=rng.choice(["defective", "wrong_item"]),
        status=status,
    )

    add_order_event(
        db,
        order,
        "return_requested",
        None,
        "requested",
        f"Return {return_record.return_id} requested.",
        requested,
    )

    return return_record


def create_refund(
    db, order, amount, status, return_id=None
):

    initiated = (
        order.order_date + timedelta(days=10)
        if return_id
        else order.order_date + timedelta(days=1)
    )

    completed = (
        initiated + timedelta(days=3)
        if status == "completed"
        else None
    )

    refund = add_record(
        db,
        Refund,
        order_id=order.order_id,
        return_id=return_id,
        amount=amount,
        status=status,
        method="original_payment_method",
        initiated_at=initiated,
        completed_at=completed,
    )

    if status == "completed":

        order.payment_status = (
            "refunded"
            if amount == order.total_amount
            else "partially_refunded"
        )

    add_order_event(
        db,
        order,
        "refund_initiated",
        None,
        "pending",
        f"Refund {refund.refund_id} initiated.",
        initiated,
    )

    if completed:

        add_order_event(
            db,
            order,
            "refund_completed",
            "pending",
            "completed",
            f"Refund {refund.refund_id} completed.",
            completed,
        )

    return refund


def create_ticket(db, order, scenario):

    if scenario == "delayed":

        subject = "Delayed shipment"
        description = (
            "The estimated delivery date has passed "
            "and the package has not arrived."
        )
        category = "delivery_delay"
        priority = "high"
        created = order.order_date + timedelta(days=7)

    else:

        subject = "Refund follow-up"
        description = (
            "Customer is waiting for the refund "
            "to reach the original payment method."
        )
        category = "refund"
        priority = "normal"
        created = order.order_date + timedelta(days=11)

    add_record(
        db,
        SupportTicket,
        customer_id=order.customer_id,
        order_id=order.order_id,
        subject=subject,
        description=description,
        category=category,
        priority=priority,
        status="open",
        created_at=created,
        updated_at=created,
    )


def create_order(
    db, customer, address, products, number, scenario
):

    order_number = f"KND-ORD-{number:04d}"

    existing = db.scalar(
        select(Order).where(
            Order.order_number == order_number
        )
    )

    if existing is not None:
        return False

    status_map = {
        "processing": "processing",
        "delayed": "shipped",
        "delivered": "delivered",
        "in_transit": "shipped",
        "pending_refund": "delivered",
        "completed_refund": "delivered",
        "partial_return": "delivered",
        "split_shipment": "shipped",
        "cancelled": "cancelled",
        "confirmed": "confirmed",
    }

    age_map = {
        "processing": 1,
        "delayed": 9,
        "delivered": 8,
        "in_transit": 3,
        "pending_refund": 15,
        "completed_refund": 20,
        "partial_return": 12,
        "split_shipment": 4,
        "cancelled": 7,
        "confirmed": 1,
    }

    placed = days_ago(age_map[scenario])

    selected_products = rng.sample(
        products,
        rng.randint(2, 4),
    )

    quantities = [
        rng.randint(1, 3)
        for _ in selected_products
    ]

    if scenario == "partial_return":
        quantities[0] = 3

    total = sum(
        product.current_price * quantity
        for product, quantity in zip(
            selected_products, quantities
        )
    )

    snapshot = {
        f"delivery_{field}": getattr(address, field)
        for field in ADDRESS_FIELDS
    }

    order = add_record(
        db,
        Order,
        customer_id=customer.customer_id,
        order_number=order_number,
        status=status_map[scenario],
        order_date=placed,
        total_amount=total,
        payment_status="paid",
        **snapshot,
    )

    items = []

    for product, quantity in zip(
        selected_products, quantities
    ):

        item = add_record(
            db,
            OrderItem,
            order_id=order.order_id,
            product_id=product.product_id,
            product_name=product.name,
            sku=product.sku,
            quantity=quantity,
            unit_price=product.current_price,
        )

        items.append(item)

    add_order_event(
        db,
        order,
        "order_placed",
        None,
        "confirmed",
        "Order placed successfully.",
        placed,
    )

    if scenario == "delayed":

        create_shipment(
            db, order, items, "delayed"
        )

        if number % 4 == 0:
            create_ticket(db, order, scenario)

    elif scenario == "in_transit":

        create_shipment(
            db, order, items, "in_transit"
        )

    elif scenario == "split_shipment":

        create_shipment(
            db, order, items[:1], "delivered", 1
        )

        create_shipment(
            db, order, items[1:], "in_transit", 2
        )

    elif scenario in (
        "delivered",
        "pending_refund",
        "completed_refund",
        "partial_return",
    ):

        create_shipment(
            db, order, items, "delivered"
        )

        if scenario == "partial_return":

            create_return(
                db, order, items[0], "requested"
            )

        elif scenario in (
            "pending_refund",
            "completed_refund",
        ):

            return_record = create_return(
                db, order, items[0], "completed"
            )

            refund_status = (
                "completed"
                if scenario == "completed_refund"
                else "pending"
            )

            create_refund(
                db,
                order,
                items[0].unit_price,
                refund_status,
                return_record.return_id,
            )

            if scenario == "pending_refund":
                create_ticket(db, order, scenario)

    elif scenario == "cancelled":

        add_order_event(
            db,
            order,
            "order_cancelled",
            "processing",
            "cancelled",
            "Order cancelled by customer.",
            placed + timedelta(hours=12),
        )

        create_refund(
            db,
            order,
            order.total_amount,
            "completed",
        )

    return True


def seed():

    with SessionLocal() as db:

        try:

            db.execute(
                text("SELECT pg_advisory_xact_lock(482019)")
            )

            customers = create_customers(db)
            products = create_products(db)

            created = 0
            skipped = 0

            for i, (customer, addresses) in enumerate(customers):

                for j in range(5):

                    number = i * 5 + j + 1

                    scenario = SCENARIOS[
                        (number - 1) % len(SCENARIOS)
                    ]

                    was_created = create_order(
                        db,
                        customer,
                        addresses[j % 2],
                        products,
                        number,
                        scenario,
                    )

                    if was_created:
                        created += 1
                    else:
                        skipped += 1

            db.commit()

            print("\nExtended database seeding complete.")
            print(f"Demo customers: {len(customers)}")
            print(f"Demo products: {len(products)}")
            print(f"New orders: {created}")
            print(f"Existing orders skipped: {skipped}")

            print("\nDemo customer IDs:")

            for customer, _ in customers:

                print(
                    f"{customer.customer_id}: "
                    f"{customer.name} "
                    f"({customer.email})"
                )

        except Exception:

            db.rollback()
            raise


if __name__ == "__main__":
    seed()