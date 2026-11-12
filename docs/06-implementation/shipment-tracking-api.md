# Shipment Tracking API

## 1. Purpose

Provides shipment and tracking information for a customer's specific order. This endpoint is designed to support the AI agent's shipment-status and tracking-history tools.

## 2. Endpoint

`GET /customers/{customer_id}/orders/{order_number}/shipments`

Returns a list of shipments associated with the specified order.

Each shipment includes:
- Shipment ID
- Carrier
- Tracking number
- Current shipment status
- Estimated delivery timestamp
- Actual delivery timestamp
- Tracking events

## 3. Implementation

- Route: `backend/app/api/routes/shipments.py`
- Schema: `backend/app/schemas/shipment.py`
- Registration: `backend/app/main.py`

The endpoint verifies the order, retrieves its shipments, fetches tracking events in a batched query, groups events by shipment ID and constructs the response.

An order without shipments returns an empty list.

## 4. Query Optimisation

Shipment records are retrieved in one query, followed by one batched query for all associated tracking events. This avoids issuing a separate tracking-event query for every shipment.

## 5. Manual Testing

Tested through FastAPI Swagger UI.

- Request: `GET /customers/2/orders/DEMO-ORD-1002/shipments`
- Expected result: HTTP 200
- Actual result: HTTP 200
- Verified shipment: DemoExpress
- Verified tracking number: DEMO-TRK-1002
- Tracking information returned successfully.

## 6. Limitations

- Customer identity is currently supplied through the URL; authentication and authorization are pending.
- Automated API tests are deferred.
- Tracking data comes from simulated local data, not a real carrier integration.

## 7. Current Status

Implemented and manually tested locally.
