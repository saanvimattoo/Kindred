# Order Cancellation API

## 1. Purpose

Implements a controlled order cancellation workflow with a separate eligibility check and explicit customer confirmation.

## 2. Endpoints

### Check cancellation eligibility

`GET /customers/{customer_id}/orders/{order_number}/cancellation-eligibility`

- Verifies that the order belongs to the specified customer.
- Allows cancellation only when the order status is `processing`.
- Returns eligibility, current status and an explanatory reason.
- Does not modify the order.

### Execute cancellation

`POST /customers/{customer_id}/orders/{order_number}/cancel`

Accepts:
- `confirmed`: explicit confirmation flag.
- `reason`: optional cancellation reason.

The operation rejects requests without confirmation and rechecks the order's current status before proceeding.

## 3. Transaction and Concurrency Safety

- The order row is locked using `SELECT FOR UPDATE`.
- The order status is revalidated while holding the lock.
- The order status update and audit event insertion happen in one database transaction.
- If either operation fails, the transaction is rolled back.
- Concurrent cancellation attempts cannot both successfully cancel the same order.

## 4. Audit Trail

Each successful cancellation creates an `OrderEvent` containing:

- Event type: `order_cancelled`
- Previous status
- New status
- Description
- Automatically generated timestamp

## 5. Manual Testing

Tested through FastAPI Swagger UI.

- Order: `DEMO-ORD-1001`
- Customer ID: `2`
- Initial status: `processing`
- Cancellation request: explicitly confirmed
- POST response: HTTP 200
- Final status: `cancelled`
- Follow-up eligibility check: `eligible = false`

## 6. Limitations and Future Improvements

- Authentication and authorization are not yet implemented; customer ID is currently supplied through the URL.
- Refund initiation is a separate workflow and is not performed by cancellation.
- Idempotency keys and automated concurrency tests are future improvements.
- Cancellation policy is currently simplified to allow only `processing` orders.

## 7. Current Status

Implemented and manually tested locally.
