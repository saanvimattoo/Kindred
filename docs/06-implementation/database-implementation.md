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

## 5. Completed Database Models

The initial database schema has been implemented using SQLAlchemy
and PostgreSQL.

### Tables created

| Table | Purpose |
|---|---|
| customers | Customer account information |
| addresses | Customer's saved addresses |
| products | Product catalogue |
| orders | Customer orders and delivery address snapshots |
| order_items | Products and quantities in each order |
| shipments | Shipment and carrier information |
| shipment_items | Items assigned to shipments |
| tracking_events | Shipment tracking history |
| returns | Return requests |
| return_items | Individual items in return requests |
| refunds | Refund records |
| order_events | Order activity and audit history |

### Migration management

All schema changes are managed through Alembic.

- Migrations are generated using autogeneration.
- Generated migration files are reviewed before application.
- Migrations are applied using `alembic upgrade head`.
- Previous migrations are retained rather than overwritten.
- Alembic tracks the current migration revision in `alembic_version`.

### Important data modelling decisions

- BIGINT identity columns are used for primary keys.
- Monetary values use NUMERIC(12, 2).
- Timestamps use timezone-aware PostgreSQL columns.
- Historical product and delivery address snapshots are preserved.
- Shipment and return items support partial quantities.
- Refunds belong to orders and may optionally reference a return.
- Order events preserve an audit history.

### Current status

All 12 application tables have been created in the local PostgreSQL database.

The database schema is ready for the next implementation phase, subject to further validation and refinement during application development.