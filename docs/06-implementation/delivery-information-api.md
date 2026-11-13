# Delivery Information API

## 1. Overview

Implemented an API that retrieves delivery estimates and available delivery confirmation details for all shipments belonging to an order.

## 2. Endpoint

`GET /customers/{customer_id}/orders/{order_number}/delivery`

Returns delivery information for each shipment associated with the specified order.

## 3. Response fields

- `shipment_id`
- `carrier`
- `tracking_number`
- `shipment_status`
- `estimated_delivery_at`
- `actual_delivery_at`
- `delivery_confirmation`

The delivery confirmation contains:
- `description`
- `location`
- `occurred_at`

## 4. Implementation

- Verifies that the order belongs to the specified customer.
- Retrieves all shipments associated with the order.
- Retrieves delivered tracking events in a single query.
- Selects the latest delivered event for each shipment.
- Returns an empty list when the order has no shipments.

## 5. Important distinction

The current implementation exposes delivery confirmation details from tracking events. It does not provide independently verified proof of delivery, such as a recipient signature, photograph, or delivery document.

A dedicated proof-of-delivery capability remains future work.

## 6. Testing

The delivery endpoint was registered in FastAPI and located successfully in Swagger. The endpoint was executed against the delivered demo order `DEMO-ORD-1004`.

## 7. Current limitations

- Customer authentication and authorization are not yet integrated.
- Automated tests are pending.
- Dedicated proof-of-delivery records are not implemented.

## 8. Next steps

Implement support ticket creation and retrieval so the agent can escalate unresolved customer issues.