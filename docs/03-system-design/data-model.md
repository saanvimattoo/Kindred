# E-commerce Data Model

## 1. Purpose

This document defines the proposed data model for the simulated e-commerce system.

The data model will support realistic post-purchase customer support workflows, including order enquiries, shipment tracking, cancellations, address changes, returns, refunds and human escalation.

The model is designed to support multiple customers, multiple orders per customer, multiple items per order and potentially multiple shipments per order.

This is a conceptual design. Physical PostgreSQL tables and constraints will be defined after reviewing the relationships.

## 2. Design Principles

- Every customer must have an independent set of orders and addresses.
- An order can contain multiple individual items.
- Shipment information must be separate from order information.
- Tracking history must preserve individual delivery events.
- Returns and refunds must be represented independently.
- Transactional actions must be traceable.
- The backend must enforce ownership and business rules.
- The model should support realistic scenarios without unnecessary complexity.

## 3. Core Entities

### 3.1 Customer

Represents a registered customer.

Proposed attributes:
- Customer ID
- Name
- Email
- Phone number
- Account status
- Created timestamp

A customer can have multiple addresses, orders and support conversations.

### 3.2 Address

Represents a customer's saved delivery address.

Proposed attributes:
- Address ID
- Customer ID
- Address label (Home, Office, Other)
- Recipient name
- Phone number
- Address lines
- City
- State
- Postal code
- Country
- Default address indicator

A customer can have multiple saved addresses.

Orders should preserve the delivery address used at the time of purchase. Later changes to a customer's saved address must not silently modify historical orders.

### 3.3 Product

Represents a product available in the simulated store.

Proposed attributes:
- Product ID
- Product name
- Description
- SKU
- Current price
- Product status

A product can appear in multiple order items.

Historical order items should preserve the product name and purchase price at the time of purchase rather than relying exclusively on the current product record.

### 3.4 Order

Represents a customer's purchase.

Proposed attributes:
- Order ID
- Customer ID
- Order number
- Order status
- Order date
- Total amount
- Delivery address snapshot
- Payment status

A customer can have multiple orders.

An order can contain multiple order items and potentially multiple shipments.

### 3.5 Order Item

Represents an individual product included in an order.

Proposed attributes:
- Order Item ID
- Order ID
- Product ID
- Product name snapshot
- Quantity
- Unit price at purchase
- Item status

An order item belongs to one order.

This entity allows individual items to be returned or tracked through their associated shipment.

### 3.6 Shipment

Represents the delivery of one or more order items.

Proposed attributes:
- Shipment ID
- Order ID
- Tracking number
- Carrier
- Shipment status
- Estimated delivery date
- Actual delivery timestamp
- Shipment creation timestamp

An order can have multiple shipments. A shipment can contain multiple order items.

This supports partial shipments, where items from one order are delivered separately.

### 3.7 Tracking Event

Represents an individual update in a shipment's tracking history.

Proposed attributes:
- Tracking Event ID
- Shipment ID
- Event status
- Event description
- Event location
- Event timestamp

A shipment can have multiple tracking events.

Tracking events should be preserved as historical records rather than overwritten by the latest shipment status.

### ### 3.8 Return and Return Item

**Return** represents an overall customer return request.

Proposed attributes:
- Return ID
- Order ID
- Return status
- Request timestamp
- Resolution timestamp

**Return Item** represents an individual order item and quantity included in a return request.

Proposed attributes:
- Return Item ID
- Return ID
- Order Item ID
- Quantity
- Return reason
- Item-level return status

A return request can contain multiple return items.

An order item can appear in multiple return requests over time, subject to business rules. The cumulative approved or completed return quantity must never exceed the quantity purchased.

### 3.9  Refund

Represents a refund operation associated with an order.
Proposed attributes:
Refund ID
Order ID
Return ID (optional)
Amount
Refund status
Refund method
Initiation timestamp
Completion timestamp

A refund must always belong to an order.
A refund may optionally reference a return request. This supports both return-related refunds and refunds resulting from other operations, such as order cancellation.
An order can have multiple refund records, allowing partial refunds and separate refund operations.
The backend must enforce that the total refunded amount does not exceed the refundable amount for the order. This validation must account for previously completed and in-progress refunds to prevent duplicate or excessive refunds.
For the initial MVP, each refund record represents one refund operation. Item-level refund allocation is deferred until required by the business workflows.

### 3.10 Order Event

Represents a historical event associated with an order.

Proposed attributes:
- Order Event ID
- Order ID
- Event type
- Previous value (optional)
- New value (optional)
- Event description
- Event timestamp

An order can have multiple events.

Events provide an audit trail for important changes, including order status transitions, cancellation requests and outcomes, and delivery address modifications.

The current order state remains stored on the Order entity. Order events preserve the history of how that state changed.

Events should be append-only through normal application workflows. Historical records must not be silently overwritten.

## 4. Proposed Relationships

- Customer → Address: One-to-many
- Customer → Order: One-to-many
- Product → Order Item: One-to-many
- Order → Return: One-to-many
- Order → Shipment: One-to-many
- Shipment → Tracking Event: One-to-many
- Shipment ↔ Order Item: Many-to-many, through a shipment-item association
- Order Item → Return Item: One-to-many
- Order → Refund: One-to-many
- Return → Return Item: One-to-many

## 5. Historical Data and Snapshots

Certain information must remain historically accurate even when the underlying customer or product data changes.

Examples:

- An order retains the delivery address used when it was placed.
- An order item retains the product name and purchase price.
- Tracking events preserve previous shipment updates.
- Refund records preserve the actual amount and status of the refund operation.

## 6. Data Integrity

The eventual PostgreSQL schema should enforce:

- Primary keys for all entities.
- Foreign keys for entity relationships.
- Appropriate uniqueness constraints, such as customer email and order number.
- Non-negative quantities and monetary amounts where applicable.
- Valid status values.
- Referential integrity between orders, items, shipments, returns and refunds.

Business rules that require multiple records to be considered together will be enforced in backend application logic and database transactions where appropriate.

## 7. Open Design Decisions

The following details require further design before physical schema implementation:

- Whether order and order-item statuses are independent.
- How partial shipments map to individual order items.
- How partial returns and multiple refunds are represented.
- How delivery address snapshots are stored.
- How cancellation and address-change history is audited.
- How payment information is represented without storing sensitive payment credentials.
- Which records should be soft-deleted versus retained permanently.

## 8. Decisions Confirmed for the Initial MVP

- A separate Payment entity is excluded. Payment status is stored on Order.
- No real payment gateway or sensitive payment credentials will be integrated.
- Shipment Item and Return Item association entities support partial quantities.
- Refunds belong to an Order and may optionally reference a Return.
- Order Event preserves historical order changes.
- Historical order addresses and product purchase details must remain unchanged when customer or catalogue records are updated.

These decisions define the initial implementation scope. Additional entities can be introduced when demonstrated business requirements justify them.

### Primary Key Strategy

The initial PostgreSQL schema will use auto-incrementing BIGINT primary keys.

Reasons:
- Simpler implementation and debugging.
- Smaller primary and foreign key indexes compared with UUIDs.
- Sufficient for the expected scale of this personal project.
- Avoids unnecessary identifier-generation complexity.

Customer-facing identifiers, such as order numbers, will be separate from internal database primary keys.

UUIDs may be reconsidered if future requirements introduce independently generated records, distributed services or other demonstrated needs.

A future migration must account for all foreign key relationships and external references.

## 9. Implementation Status

Status: Proposed conceptual data model.

No PostgreSQL application tables have been created from this design yet.

The relationships and constraints must be reviewed before translating this model into SQLAlchemy models and database migrations.

- Shipment ↔ Order Item: Many-to-many through a `shipment_items` association table.
- The `shipment_items` table stores the quantity of each order item allocated to a shipment.
- The total quantity allocated across shipments must not exceed the quantity purchased for that order item.