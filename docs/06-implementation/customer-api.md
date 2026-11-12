# Customer API — Initial Implementation

## 1. Purpose

This document records the first working API endpoint in the E-commerce AI Support Agent backend.

The endpoint retrieves a customer by their database ID and returns the result as JSON.

## 2. Implementation

**Endpoint:** `GET /customers/{customer_id}`

**Implementation file:** `backend/app/api/routes/customers.py`

**Response schema:** `backend/app/schemas/customer.py`

**Database model:** `backend/app/models/customer.py`

The endpoint uses:
- FastAPI's `APIRouter` to organize customer routes.
- SQLAlchemy's `Session` to retrieve customer records.
- FastAPI's `Depends` to provide and manage database sessions.
- Pydantic's `CustomerResponse` to validate the response structure.

## 3. Request and response behaviour

### Successful lookup

When a customer exists, the endpoint returns:

- Customer ID
- Name
- Email
- Phone
- Status

HTTP status: `200 OK`

### Customer not found

When the requested ID does not exist, the endpoint returns:

```json
{
  "detail": "Customer not found"
}
```

HTTP status: `404 Not Found`

## 4. Verification performed

The following tests were completed manually:

| Test | Result |
|---|---|
| FastAPI starts successfully | Passed |
| Customer router appears in `/docs` | Passed |
| Existing customer lookup (`/customers/2`) | Passed |
| Non-existent customer lookup (`/customers/999999`) | Passed |
| PostgreSQL connectivity | Passed |

A synthetic customer was inserted through pgAdmin for testing.

## 5. Current limitations

- Customer authentication and authorization are not implemented yet.
- Only retrieval by customer ID is supported.
- No customer creation, update, or deletion endpoints exist yet.
- The endpoint has been tested locally, not under concurrent load.
- The database currently requires an explicit status value when inserting through raw SQL; the SQLAlchemy model's Python-side default does not automatically create a PostgreSQL server-side default.

## 6. Current status

The first database-to-API vertical slice is implemented and manually verified.

This establishes the pattern for implementing additional resource APIs, such as orders, shipments, returns and refunds.