# Database Implementation Progress

## 1. Database Setup

- Database: PostgreSQL
- Database name: `ecommerce_agent_dev`
- ORM: SQLAlchemy 2.x
- Migration tool: Alembic
- Database driver: Psycopg

## 2. Initial Models Implemented

### Customer
- Internal BIGINT primary key
- Name
- Unique email
- Optional phone number
- Account status

### Address
- Internal BIGINT primary key
- Customer foreign key
- Recipient and contact details
- Address lines, city, state, postal code and country
- Default-address indicator

Relationship: One customer can have multiple saved addresses. Each address belongs to one customer.

## 3. Initial Migration

Migration: Create customers and addresses

- Generated using Alembic autogenerate.
- Reviewed before execution.
- Successfully applied to PostgreSQL.
- Verified in pgAdmin.

Tables created:
- `customers`
- `addresses`
- `alembic_version`

## 4. Development Workflow

For future schema changes:

1. Update SQLAlchemy models.
2. Generate a migration using Alembic autogenerate.
3. Inspect the generated migration.
4. Apply it using `alembic upgrade head`.
5. Verify the resulting database changes.

Migrations are version-controlled and should not be edited or deleted casually after being applied.

## 5. Current Progress

Completed:
- PostgreSQL connection from FastAPI.
- SQLAlchemy base configuration.
- Alembic initialisation.
- Customer model.
- Address model and relationship.
- First database migration.

Next:
- Implement Product.
- Implement Order and Order Item.
- Continue with shipment, return, refund and event models.