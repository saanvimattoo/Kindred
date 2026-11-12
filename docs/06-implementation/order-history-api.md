# Order History API

## 1. Purpose

The Order History API retrieves all orders belonging to a customer.

It allows the support agent to inspect a customer's recent orders and identify the correct order when a customer refers to an order without providing its order number.

## 2. Endpoint

`GET /customers/{customer_id}/orders`

### Path parameter

- `customer_id`: ID of the customer whose orders should be retrieved.

### Response

Returns a list of order summaries containing:

- Order ID
- Order number
- Order date
- Order status
- Total amount
- Payment status
- Shipment statuses

Each order contains a list of shipment statuses because an order may be fulfilled through multiple shipments.

## 3. Implementation

**Route:** `backend/app/api/routes/orders.py`

**Response schema:** `backend/app/schemas/order.py`

The endpoint:

1. Retrieves all orders belonging to the specified customer.
2. Sorts orders by order date, newest first.
3. Collects the IDs of the retrieved orders.
4. Retrieves shipment statuses for all those orders in one batched query.
5. Groups shipment statuses by order ID.
6. Constructs and returns the order summaries.

If the customer has no orders, the endpoint returns an empty list.

## 4. Database Query Optimisation

The initial implementation retrieved shipment statuses separately for every order.

This introduced an N+1 query problem:

- One query to retrieve orders.
- One additional query for every order to retrieve its shipment statuses.

The implementation was improved to use a batched shipment query.

The final implementation uses:

- One query to retrieve the customer's orders.
- One query to retrieve shipment statuses for all retrieved orders.

This keeps the number of queries constant regardless of the number of orders returned.

## 5. Manual Testing

The endpoint was tested through FastAPI Swagger UI.

| Test | Expected result | Result |
|---|---|---|
| Retrieve Alex's order history | HTTP 200 with order summaries | Passed |
| Verify multiple orders | Both demo orders returned | Passed |
| Verify optimised implementation | HTTP 200 with order data preserved | Passed |

## 6. Current Limitations

- Customer identity is supplied through the URL rather than derived from an authenticated session.
- Authentication and customer-level authorization are not yet implemented.
- Automated API tests are deferred.
- Pagination is not implemented; the endpoint currently returns all matching orders.
- Shipment statuses are returned as a list and are not yet presented as a consolidated order-level delivery status.

## 7. Current Status

Implemented and manually tested locally.

The endpoint is ready for integration with the AI agent's order-identification and context-resolution workflows, subject to the remaining authentication and testing work.