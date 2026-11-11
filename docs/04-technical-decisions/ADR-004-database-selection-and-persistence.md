# ADR-004: Database Selection and Persistence Strategy

## 1. Status

**Primary database:** PostgreSQL — Chosen.

**Database deployment:** Local PostgreSQL instance for development.

**LangGraph checkpoint storage:** PostgreSQL-backed persistence is the leading approach; implementation pending.

## 2. Context

The application requires persistent storage for both conventional e-commerce data and conversational AI workflows.

The database will store information such as:

- Customers and authentication-related references.
- Orders and order items.
- Shipments and tracking events.
- Delivery addresses.
- Returns and refunds.
- Conversations and messages.
- Intents and entities.
- Actions and their execution statuses.
- Audit records.

The application must support multiple customers and concurrent conversations, while preserving data integrity during consequential operations such as cancellations and address changes.

It must also support reliable recovery when an application or agent workflow is interrupted.

## 3. Requirements

The database solution should support:

1. Relational data modelling.
2. Foreign keys and referential integrity.
3. Reliable transactions.
4. Concurrent customer operations.
5. Constraints preventing invalid data.
6. Indexing and efficient queries.
7. Database-level protection against duplicate actions where appropriate.
8. Persistent conversation and action records.
9. Integration with Python and FastAPI.
10. Local zero-cost development.
11. Potential integration with LangGraph checkpoint storage.
12. A reasonable migration path for future deployment.

## 4. Alternatives Considered

### Option A: PostgreSQL

PostgreSQL is an open-source relational database management system.

**Advantages**
- Strong transactional guarantees.
- Mature concurrency control through MVCC and row-level locking.
- Foreign keys, unique constraints and check constraints.
- Rich querying and indexing capabilities.
- Good support for structured application data.
- Strong Python ecosystem integration.
- Supports concurrent application workloads.
- Can be used for application data and LangGraph checkpoint persistence.

**Disadvantages**
- Requires running a database server.
- Requires initial installation and configuration.
- More operational overhead than an embedded database.
- Uses more system resources than SQLite.

### Option B: SQLite

SQLite is an embedded relational database that stores data in a local file.

**Advantages**
- Very easy to install and use.
- No separate database server.
- Very low resource requirements.
- Transaction support.
- Suitable for prototypes and lightweight applications.
- Convenient for automated tests.

**Disadvantages**
- Write concurrency is more constrained because writes are serialised.
- Less suitable for demonstrating a multi-user server database environment.
- Some operational capabilities differ from a database-server deployment.
- Concurrent write-heavy workloads may encounter contention.

SQLite is a valid database for many production applications. It is not inherently unreliable, but PostgreSQL is a better fit for the concurrency and transactional requirements we want to demonstrate.

### Option C: MySQL

MySQL is another widely used relational database.

**Advantages**
- Mature database ecosystem.
- Widely used in web applications.
- Transaction support through InnoDB.
- Good tooling and application integration.
- Suitable for concurrent relational workloads.

**Disadvantages**
- PostgreSQL provides a particularly strong fit for our planned relational constraints and querying needs.
- No compelling project-specific advantage over PostgreSQL has been identified.
- Choosing it would not simplify our AI or LangGraph architecture.

MySQL remains a viable alternative, but we currently have no requirement that makes it preferable to PostgreSQL.

## 5. Comparison

| Criterion | PostgreSQL | SQLite | MySQL |
|---|---|---|---|
| Relational modelling | Strong | Strong | Strong |
| Transactions | Strong | Supported | Strong with InnoDB |
| Concurrent writes | Strong | More constrained | Strong |
| Foreign keys | Supported | Supported | Supported |
| Server deployment | Yes | No separate server | Yes |
| Local setup | Moderate | Very easy | Moderate |
| Resource usage | Higher | Very low | Higher |
| Python integration | Strong | Strong | Strong |
| Fit for our project | Strong | Good for tests/prototypes | Strong alternative |

## 6. Decision

PostgreSQL will be the primary database.

Reasons:

1. Our application needs reliable transactional behaviour.
2. Multiple customers may use the system simultaneously.
3. We need strong relational integrity between customers, orders, items, shipments and actions.
4. PostgreSQL provides mature concurrency-control mechanisms.
5. It is a good fit for a FastAPI-based backend.
6. It supports the persistence requirements of our application.
7. It can potentially support LangGraph checkpoint storage without introducing another database server.

We will install and run PostgreSQL locally during development.

We will not require Docker for the initial database setup.

## 7. Transactional Integrity and Concurrency

The database must help protect important business operations.

Examples include:

- Preventing an order from being cancelled twice.
- Ensuring an address update applies to the correct order.
- Preserving valid relationships between orders and customers.
- Preventing duplicate action records.
- Protecting concurrent operations from creating inconsistent state.

We will use:
- Database transactions.
- Foreign-key constraints.
- Unique constraints.
- Appropriate indexes.
- Row-level locking or other concurrency controls where needed.
- Idempotency identifiers for consequential actions.

Application-level validation and database-level constraints serve different purposes. Both are necessary.

The exact transaction boundaries and locking strategy will be decided during implementation and testing.

## 8. Application Data and LangGraph Persistence

We may use the same PostgreSQL instance for two logical responsibilities.

### Application Database

Stores authoritative application data:
- Customers.
- Orders.
- Shipments.
- Refunds.
- Conversations.
- Messages.
- Intents.
- Actions.
- Audit records.

### LangGraph Checkpoint Persistence

Stores workflow execution state needed to:
- Resume interrupted workflows.
- Restore eligible workflow state.
- Continue multi-step agent execution.
- Recover from application restarts.

These responsibilities must remain logically separate.

LangGraph checkpoints are not a replacement for application records.

A restored workflow must still validate:
- Customer authentication.
- Order ownership.
- Action eligibility.
- Confirmation expiry.
- Actual backend transaction status.

A checkpoint must never be treated as proof that a business transaction succeeded.

## 9. Persistence and Recovery Principles

The application database is authoritative for business outcomes.

For example, if a cancellation operation times out:
1. The action is marked as having an uncertain outcome.
2. The application queries the backend/database for its actual status.
3. The operation is retried only if it is safe to do so.
4. The same idempotency identifier must be reused where applicable.
5. The customer is informed only after the actual outcome is verified.

Workflow recovery and business transaction recovery are related but separate problems.

## 10. Development and Cost

PostgreSQL is open source and can run locally without a paid hosting service.

Initial development will use:
- A locally installed PostgreSQL server.
- A dedicated application database.
- Environment-based database configuration.
- Version-controlled database migrations.
- Separate development and test data.

We will not commit passwords, database credentials or other secrets to Git.

## 11. Consequences

### Positive consequences
- Strong relational data integrity.
- Reliable transaction support.
- Suitable foundation for concurrent customer operations.
- One database technology for application persistence and potential workflow checkpoint storage.
- Practical experience with a widely used database.

### Trade-offs
- More setup than SQLite.
- Additional resource consumption.
- Requires database administration and migration practices.
- Application and workflow persistence must be designed carefully to avoid confusing their responsibilities.

## 12. Reconsideration Criteria

We should reconsider the database strategy if:

- Measured resource consumption becomes unacceptable.
- Deployment constraints require a different database.
- Workload characteristics justify separating application and workflow persistence.
- Another database provides a measurable advantage for a newly established requirement.

SQLite may still be useful for isolated unit tests or lightweight test scenarios, even though PostgreSQL remains the primary application database.

## 13. Related Documentation

- `docs/03-system-design/architecture.md`
- `docs/03-system-design/conversation-state-model.md`
- `docs/03-system-design/tool-catalog.md`
- `docs/03-system-design/agent-orchestration.md`
- `docs/04-technical-decisions/ADR-002-agent-orchestration-framework.md`
- `docs/04-technical-decisions/ADR-003-backend-language-and-framework.md`

## 14. Final Technology Selection

| Responsibility | Technology | Status |
|---|---|---|
| Primary relational database | PostgreSQL | Chosen |
| Local development database | PostgreSQL | Chosen |
| Lightweight test database | SQLite | Optional |
| LangGraph checkpoint storage | PostgreSQL-backed checkpointer | Proposed |
| Database migrations | To be selected during implementation | Pending |

The selected database and persistence strategy must be validated through actual concurrent-operation and recovery tests.