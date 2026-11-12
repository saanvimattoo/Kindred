# Demo Data Seeding

## 1. Purpose

A repeatable database seeding script provides realistic synthetic e-commerce data for local development, API testing, and AI agent evaluation.

The script uses the existing SQLAlchemy models and PostgreSQL database.

## 2. Implementation

**File:** `backend/app/seed.py`

The script uses the application's `SessionLocal` database session and existing models.

It creates records for:

- Customers
- Saved addresses
- Products
- Orders
- Order items
- Shipments
- Shipment-item associations
- Tracking events
- Order events

## 3. Demo Scenarios

| Order number | Customer | Order status | Shipment status |
|---|---|---|---|
| DEMO-ORD-1001 | Alex Morgan | Processing | Not shipped |
| DEMO-ORD-1002 | Alex Morgan | Shipped | In transit |
| DEMO-ORD-1003 | Priya Sharma | Shipped | Delayed |
| DEMO-ORD-1004 | Priya Sharma | Delivered | Delivered |

These scenarios support testing order enquiries, shipment tracking, delivery delays, and delivery confirmation.

All records use synthetic customer and order information.

## 4. Repeatability and Data Integrity

The script checks for existing records before creating new ones.

It uses:
- Customer email to identify customers.
- Product SKU to identify products.
- Order number to identify orders.
- Carrier and tracking number to identify shipments.
- Relevant parent and identifying fields to check child records.

The script does not overwrite existing records. This avoids unexpectedly changing data during repeated development runs.

The seed operation runs inside a database transaction using `SessionLocal.begin()`.

If an error occurs, the transaction is rolled back rather than leaving a partially seeded dataset.

## 5. Running the Script

From the `backend` directory:

```powershell
python -m app.seed
```

Expected output:

```text
Demo data seeded successfully.
Customers: alex.morgan@example.com, priya.sharma@example.com
Orders: DEMO-ORD-1001 through DEMO-ORD-1004
```

The script can be executed repeatedly without creating duplicate demo records.

## 6. Verification

The seeded data was verified in pgAdmin using SQL queries joining orders, customers, shipments, and tracking events.

The checks confirmed:
- Four expected demo orders exist.
- Each order belongs to the expected customer.
- Shipment statuses match the intended scenarios.
- Tracking history exists for shipped orders.
- The processing order has no shipment yet.

The script was executed twice successfully, confirming repeatability for the tested dataset.

## 7. Current Limitations

- The dataset is intentionally small and designed for local development.
- Existing records are not updated by the script.
- The script does not currently remove demo data.
- The dataset does not yet cover every business scenario, such as partial shipments, returns, refunds, cancellation, or failed delivery.
- Demo data is not production customer data.

Additional scenarios can be added as the corresponding APIs and agent workflows are implemented.

## 8. Current Status

Initial demo-data seeding is implemented and verified.

The database now contains the sample records needed for the first order retrieval and shipment tracking APIs.