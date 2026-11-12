# Return Workflow API

## 1. Overview

Implemented APIs for checking return eligibility and creating return requests.

The initial MVP supports returns for wrong or defective items. Exchanges and change-of-mind returns are excluded.

## 2. Endpoints

### Check return eligibility

`GET /customers/{customer_id}/orders/{order_number}/return-eligibility`

Checks whether the order is eligible for a return. Only delivered orders are eligible in the initial implementation.

### Create a return

`POST /customers/{customer_id}/orders/{order_number}/returns`

Accepts one or more order items, their quantities, and return reasons. Explicit customer confirmation is required.

## 3. Validation and business rules

- The order must belong to the specified customer.
- Only delivered orders can be returned.
- Each requested item must belong to the specified order.
- Duplicate order-item IDs in one request are rejected.
- Return reasons are restricted to `wrong_item` and `defective`.
- Requested quantities must be positive.
- Previously requested, approved, received, and completed quantities are considered when checking the remaining returnable quantity.
- Rejected and cancelled return quantities are excluded.
- The order row is locked during creation to help prevent concurrent requests from exceeding purchased quantities.

## 4. Database operations

A successful request creates:

- One `Return` record with status `requested`.
- One `ReturnItem` record per requested item.
- One `OrderEvent` record documenting the return request.

These records are committed in a single database transaction.

## 5. Testing

- Return eligibility for `DEMO-ORD-1004` returned `eligible: true`.
- Created a return for order item `5`, quantity `1`, reason `wrong_item`.
- API returned return ID `1` with status `requested`.

## 6. Current limitations

- Customer ID is still supplied through the URL; authentication and ownership enforcement through the authenticated session remain future work.
- Return approval, rejection, receipt, and completion workflows are not implemented.
- Refund processing is separate from return creation.
- Automated tests and broader concurrency testing remain pending.
- The address-change API has been implemented separately; its write operation has not yet been manually tested.

## 7. Next steps

Implement refund-status retrieval, followed by the remaining delivery-support capabilities.