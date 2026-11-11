# ADR-005: Application Architecture — Modular Monolith vs Microservices

## 1. Status

**Decision:** Modular monolith — Chosen.

**Implementation:** Pending.

The initial application will run as one backend application, organised into clearly separated internal modules.

## 2. Context

The application combines several responsibilities:

- Customer and authentication management.
- Order and shipment management.
- Returns and refunds.
- Conversation and session management.
- AI agent orchestration through LangGraph.
- Speech processing.
- Tool execution.
- Database persistence.
- Logging and evaluation.

These responsibilities need clear boundaries, but they do not necessarily need independent services.

The project is initially being developed by one person, with zero-cost local development as a hard constraint.

We need an architecture that is maintainable, testable and capable of handling multiple customers without introducing unnecessary infrastructure.

## 3. Requirements

The architecture should:

1. Separate business responsibilities into logical modules.
2. Support multiple concurrent customer conversations.
3. Keep AI orchestration separate from business logic.
4. Protect transactional operations.
5. Support independent testing of application modules.
6. Allow future extraction of services when justified.
7. Run locally without paid infrastructure.
8. Avoid unnecessary deployment and operational complexity.
9. Remain understandable and maintainable for a solo developer.

## 4. Alternatives Considered

### Option A: Monolithic Application Without Strong Module Boundaries

Build the entire backend as one application with minimal internal separation.

**Advantages**
- Simple initial setup.
- Easy to run locally.
- Fewer architectural concepts.
- Straightforward deployment.

**Disadvantages**
- Business logic can become tightly coupled.
- Route handlers and services can grow excessively.
- AI orchestration can become mixed with business rules.
- Changes in one area may affect unrelated functionality.
- Testing individual responsibilities becomes harder as the project grows.

This is simple initially but can become difficult to maintain.

### Option B: Modular Monolith

Build one backend application with clearly separated internal modules.

Each module owns a specific responsibility and exposes well-defined interfaces to other modules.

Possible modules include:
- Authentication and customers.
- Orders and shipments.
- Returns and refunds.
- Conversations and sessions.
- Agent orchestration.
- Voice processing.
- Tool execution.
- Persistence and infrastructure.
- Observability and evaluation.

**Advantages**
- Clear separation of responsibilities.
- One application to develop and run.
- Easier local development.
- No requirement for service-to-service networking.
- Shared database transactions where appropriate.
- Easier testing than a loosely structured monolith.
- Individual modules can potentially be extracted later.

**Disadvantages**
- Requires discipline to preserve module boundaries.
- Modules can become coupled if dependencies are poorly managed.
- Individual modules cannot be independently deployed.
- One application deployment can affect the entire backend.

### Option C: Microservices

Split responsibilities into independently deployable services.

For example:
- Customer and order service.
- Conversation service.
- AI agent service.
- Voice processing service.
- Notification service.

**Advantages**
- Independent deployment and scaling.
- Separate technology choices where justified.
- Better isolation of certain service failures.
- Teams can own services independently.
- Different workloads can be scaled separately.

**Disadvantages**
- Requires service-to-service communication.
- Introduces network failure and retry concerns.
- Distributed transactions become more complicated.
- Requires additional deployment and monitoring infrastructure.
- More complex local development.
- Greater operational overhead.
- Not justified by our current team size or workload.

Microservices are useful for organisations with appropriate scale and independent service requirements. They are not automatically a better architecture.

## 5. Comparison

| Criterion | Simple monolith | Modular monolith | Microservices |
|---|---|---|---|
| Initial complexity | Low | Moderate | High |
| Internal separation | Weak unless enforced | Strong | Strong service boundaries |
| Local development | Easy | Easy | More complex |
| Deployment | Simple | Simple | Multiple deployments |
| Independent scaling | Limited | Limited | Strong |
| Distributed transactions | Not normally needed | Not normally needed | More complex |
| Operational overhead | Low | Low to moderate | High |
| Solo developer suitability | Good initially | Strong | Poor initial fit |
| Future service extraction | Requires restructuring | Easier with good boundaries | Already separated |

## 6. Decision

We will use a **modular monolith** for the initial application.

The backend will run as one FastAPI application with clearly separated modules.

The architecture will enforce separation between:
- API and transport handling.
- Application workflows.
- Domain and business rules.
- AI orchestration.
- Infrastructure and persistence.

Modules should communicate through defined interfaces rather than directly accessing unrelated internal implementation details.

## 7. Proposed Module Responsibilities

### Authentication and Customer Module
- Authenticated customer context.
- Customer-related operations.
- Authorization integration.

### Orders and Fulfilment Module
- Order retrieval.
- Order item information.
- Shipment status.
- Tracking events.
- Delivery estimates and proof of delivery.

### Returns and Refunds Module
- Return eligibility.
- Return initiation.
- Refund status and information.

### Conversation Module
- Conversation lifecycle.
- Session association.
- Message persistence.
- Conversation recovery.

### Agent Module
- LangGraph workflow.
- Context assembly.
- Intent orchestration.
- Tool selection and routing.

### Voice Module
- Audio input handling.
- Speech-to-text integration.
- Text-to-speech integration.
- Audio streaming and interruption handling.

### Tool Execution Module
- Validated application interfaces for agent tools.
- Authorization and eligibility checks.
- Confirmation handling.
- Idempotency and execution tracking.

### Observability Module
- Structured application logs.
- Action audit records.
- Performance measurements.
- Evaluation instrumentation.

These are logical boundaries. They do not imply that each module must immediately become a separate Python package or process.

## 8. Database Strategy

The initial modules will use the same PostgreSQL database.

However, shared database access must not become unrestricted cross-module access.

Each module should own its data and expose appropriate application interfaces.

Database transactions will be used for operations that require atomic updates.

We will define exact ownership and transaction boundaries during implementation.

## 9. Communication Between Modules

Inside the modular monolith:

- Use direct Python interfaces for ordinary internal operations.
- Avoid unnecessary HTTP calls between modules.
- Use asynchronous execution where it provides a genuine benefit.
- Keep the WebSocket and REST interfaces at the application boundary.
- Use explicit interfaces between the agent and business operations.

We do not need a message broker merely to make the architecture look distributed.

## 10. Consequences

### Positive consequences
- Lower initial infrastructure complexity.
- Clear separation of application responsibilities.
- Easier development and debugging.
- Suitable for local, zero-cost development.
- Supports a gradual evolution toward independently deployable services.

### Trade-offs
- Modules share a deployment lifecycle.
- Module boundaries must be enforced through code structure and testing.
- Independent scaling is not available initially.
- Poorly designed internal dependencies could create a tightly coupled application.

## 11. Reconsideration Criteria

We should consider extracting a module into an independent service when evidence demonstrates a genuine need, such as:

- A workload requires independent scaling.
- A module needs a different deployment lifecycle.
- Resource-intensive voice processing interferes with ordinary API requests.
- A service needs independent fault isolation.
- Multiple developers or teams need independent ownership.
- Operational measurements show that the current architecture creates a meaningful bottleneck.

We will not introduce microservices simply because the application has multiple logical modules.

## 12. Related Documentation

- `docs/03-system-design/architecture.md`
- `docs/03-system-design/agent-orchestration.md`
- `docs/03-system-design/voice-architecture.md`
- `docs/03-system-design/tool-catalog.md`
- `docs/04-technical-decisions/ADR-003-backend-language-and-framework.md`
- `docs/04-technical-decisions/ADR-004-database-selection-and-persistence.md`

## 13. Final Decision Summary

| Area | Choice | Status |
|---|---|---|
| Application architecture | Modular monolith | Chosen |
| Backend runtime | One FastAPI application | Selected |
| Internal communication | Direct module interfaces | Proposed |
| Database | Shared PostgreSQL instance with module ownership boundaries | Chosen direction |
| Microservices | Deferred until justified by evidence | Deferred |
| Message broker | Not required initially | Deferred |

The objective is to establish good architectural boundaries without introducing infrastructure that the current project does not need.