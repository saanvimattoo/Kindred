# Support Ticket API

## 1. Purpose

The Support Ticket API allows customers to create support requests related to an order or a general issue, and retrieve their existing tickets.

It provides a fallback when the AI agent cannot resolve an issue automatically or when a customer requests human assistance.

## 2. Database Model

A `SupportTicket` record contains:

| Field | Description |
|---|---|
| `ticket_id` | Unique ticket identifier |
| `customer_id` | Customer who created the ticket |
| `order_id` | Related order, optional |
| `subject` | Short description of the issue |
| `description` | Detailed explanation |
| `category` | Issue category |
| `priority` | low, normal, or high |
| `status` | Current ticket status |
| `created_at` | Creation timestamp |
| `updated_at` | Last update timestamp |
| `resolved_at` | Resolution timestamp, optional |

Supported statuses:

- `open`
- `in_progress`
- `waiting_on_customer`
- `resolved`
- `closed`

The ticket belongs to a customer and may optionally reference an order.

## 3. API Endpoints

### Create a support ticket

`POST /customers/{customer_id}/support-tickets`

Creates a ticket after explicit customer confirmation.

The request can include an order number to associate the ticket with a particular order. If supplied, the backend verifies that the order belongs to the specified customer.

The backend validates the confirmation and priority before creating the ticket.

Returns `201 Created` with the newly created ticket.

### Retrieve customer tickets

`GET /customers/{customer_id}/support-tickets`

Returns the customer's tickets, ordered by creation time, newest first.

### Retrieve an individual ticket

`GET /customers/{customer_id}/support-tickets/{ticket_id}`

Returns a specific ticket belonging to the customer.

Returns `404 Not Found` if the ticket does not exist or does not belong to that customer.

## 4. Implementation Details

- SQLAlchemy model for support ticket persistence.
- Alembic migration to create the `support_tickets` table.
- Pydantic request and response schemas.
- FastAPI routes for creation and retrieval.
- Optional association with an order.
- Explicit confirmation required before ticket creation.
- Customer ownership checked when associating an order and retrieving tickets.

## 5. Testing Performed

The following operations were tested successfully through Swagger:

| Operation | Expected result | Outcome |
|---|---|---|
| Create support ticket | 201 Created | Passed |
| Retrieve customer's tickets | 200 OK | Passed |
| Retrieve individual ticket | 200 OK | Passed |

The creation test used customer ID `3` and order `DEMO-ORD-1004`.

## 6. Current Limitations

The initial implementation supports ticket creation and retrieval.

The following are deferred:

- Support-agent interface for managing tickets.
- Ticket status transition endpoints.
- Assignment to individual support agents.
- Ticket conversation and reply history.
- Notifications when ticket status changes.
- Authentication and role-based authorization.

The customer ID in the URL is currently used for development and testing. In the authenticated application, customer identity must come from the verified session rather than a customer-supplied ID.

## 7. Integration with the AI Agent

The AI agent can use ticket creation as an escalation tool.

A typical flow:

1. Identify that the issue requires human assistance.
2. Summarize the customer's problem and relevant order context.
3. Present the proposed ticket details to the customer.
4. Obtain explicit confirmation.
5. Create the ticket through the backend.
6. Return the ticket reference to the customer.

The backend remains responsible for validating and persisting the ticket. The LLM must not claim a ticket was created until the backend confirms success.

## 8. Future Improvements

Ticket status management and agent assignment can be added when the human-support workflow is implemented. These operations should be protected by staff authentication and role-based permissions.