# Refund Status API

## 1. Overview

Implemented a read-only API to retrieve refund records associated with an order.

The endpoint supports multiple refunds per order, including partial refunds and refunds associated with return requests or other operations such as order cancellation.

## 2. Endpoint

`GET /customers/{customer_id}/orders/{order_number}/refunds`

Returns all refunds associated with the specified order, ordered by initiation time (newest first).

## 3. Response fields

- `refund_id`
- `return_id` (nullable)
- `amount`
- `status`
- `method` (nullable)
- `initiated_at`
- `completed_at` (nullable)

## 4. Validation

- The order must exist and belong to the specified customer.
- Returns `404` if the order is not found.
- Returns an empty array if the order has no refund records.

## 5. Refund statuses

- `pending`
- `processing`
- `completed`
- `failed`

## 6. Current limitations

- This endpoint only retrieves refund information.
- Refund initiation and processing are not implemented.
- Authentication and authorization through the logged-in customer session remain future work.
- Automated tests are pending.

## 7. Next steps

Implement delivery estimate and proof-of-delivery capabilities, followed by support ticket creation.