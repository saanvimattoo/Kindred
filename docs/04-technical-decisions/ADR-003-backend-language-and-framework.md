# ADR-003: Backend Language and Framework

## 1. Status

**Backend language:** Python — Chosen.

**Backend framework:** FastAPI — Selected as the project direction.

**Implementation:** Pending.

The language choice is confirmed. FastAPI is our selected framework, subject to validating the architecture during implementation.

## 2. Context

The application is a voice-first, AI-powered e-commerce support agent.

Its backend must coordinate:
- Customer authentication and authorization.
- Order and shipment management.
- Conversation and session persistence.
- LangGraph agent orchestration.
- LLM integration and tool execution.
- Speech-to-text and text-to-speech components.
- Real-time voice communication.
- Database transactions and business rules.
- Logging, monitoring and evaluation.

The backend is therefore both a conventional application backend and the integration layer for several AI components.

We need a language and framework that support these responsibilities without introducing unnecessary complexity.

## 3. Requirements

The backend technology should support:

1. Integration with LangGraph and LangChain.
2. Local LLM inference and model integrations.
3. Speech processing libraries and tooling.
4. REST API development.
5. WebSocket communication.
6. Asynchronous request handling.
7. PostgreSQL integration.
8. Authentication and authorization.
9. Reliable database transactions.
10. Testing and maintainable modular code.
11. Zero-cost local development.
12. Future deployment without major architectural changes.

Additional considerations:
- The developer is currently most comfortable with Python.
- The development machine has 8 GB RAM.
- The initial architecture is a modular monolith.
- The frontend will use React and TypeScript.

## 4. Alternatives Considered

### Option A: Python + FastAPI

Python is the backend language, with FastAPI providing the API framework.

**Advantages**
- Strong ecosystem for AI and machine learning.
- Direct compatibility with LangGraph and LangChain.
- Extensive speech-processing and model-integration libraries.
- FastAPI supports REST APIs and WebSockets.
- Pydantic supports structured request and response validation.
- Automatic API documentation.
- Asynchronous request-handling capabilities.
- Python is already familiar to the developer.

**Disadvantages**
- CPU-intensive inference can block application execution if not handled carefully.
- Python generally has higher runtime overhead than some compiled alternatives.
- Async and synchronous code must be integrated carefully.
- Resource-heavy model execution needs separate management from ordinary API requests.

### Option B: TypeScript + Node.js

Use TypeScript with Node.js and a framework such as Express or NestJS.

**Advantages**
- One primary language can be used across frontend and backend.
- Strong typing helps maintain API contracts.
- Good support for asynchronous I/O.
- Suitable for real-time communication and WebSocket applications.
- Established backend ecosystem.
- Useful experience for full-stack engineering roles.

**Disadvantages**
- Python has a more direct ecosystem fit for many AI and speech-processing libraries.
- Some AI integrations may require additional services or Python-based components.
- Introducing separate Python services for AI processing could increase architectural complexity.
- Using TypeScript throughout does not automatically simplify local model inference.

TypeScript remains a strong choice, particularly for applications where full-stack consistency is a major priority.

### Option C: Java + Spring Boot

Use Java with Spring Boot for backend development.

**Advantages**
- Mature enterprise backend ecosystem.
- Strong typing and structured application architecture.
- Good support for transactions, security and concurrency.
- Widely used for large business applications.
- Strong tooling for production backend development.

**Disadvantages**
- Less direct alignment with our Python-based AI and speech-processing ecosystem.
- Additional integration complexity may be required for some AI components.
- More framework and configuration concepts to learn.
- Potentially more overhead than necessary for our initial solo project.

Java remains a strong enterprise backend choice, but it is not the most convenient fit for this particular project.

## 5. Comparison

| Criterion | Python/FastAPI | TypeScript/Node.js | Java/Spring Boot |
|---|---|---|---|
| AI ecosystem integration | Strong | Good, sometimes indirect | Good, sometimes indirect |
| LangGraph integration | Direct Python ecosystem | Additional integration considerations | Additional integration considerations |
| Speech-processing ecosystem | Strong | More limited | More limited |
| REST API development | Strong | Strong | Strong |
| WebSocket support | Supported | Supported | Supported |
| Async I/O | Supported | Native event-driven model | Supported |
| Type safety | Type hints and Pydantic | Strong static typing | Strong static typing |
| Enterprise backend maturity | Strong | Strong | Very strong |
| Learning fit | High | Depends on experience | Depends on experience |
| Project suitability | Strong | Strong alternative | Less direct fit |

These are qualitative comparisons for our requirements, not universal performance rankings.

## 6. Decision

We will use **Python with FastAPI** for the backend.

Python was selected because:

1. It provides direct integration with our planned LangGraph agent.
2. It has a strong ecosystem for local LLM inference and speech processing.
3. It allows the backend and AI orchestration layers to share the same language.
4. FastAPI supports the REST and WebSocket communication patterns we require.
5. It aligns with the developer's existing Python familiarity.
6. It reduces the need for additional language bridges or separate AI services.

## 7. Why Not Use Python for Everything?

The frontend will use React with TypeScript.

We are not choosing a single language across the entire application simply for consistency.

The frontend and backend have different responsibilities:

- TypeScript provides a strong fit for the browser interface and frontend interactions.
- Python provides a strong fit for AI orchestration, speech processing and backend integration.

They will communicate through clearly defined API contracts.

This separation allows each layer to use the tools most appropriate for its responsibilities.

## 8. Backend Framework Responsibilities

FastAPI will handle:

- REST endpoints.
- WebSocket endpoints.
- Request and response validation.
- Authentication integration.
- Application-level dependency management.
- Routing requests to internal application services.
- API documentation.

It will not contain all business logic directly inside route handlers.

Business operations will be organised into separate application modules and services.

## 9. Asynchronous Processing Considerations

Our application will handle multiple conversations and potentially long-running model operations.

We must distinguish between:
- Asynchronous network operations.
- CPU-intensive model inference.
- Database operations.
- Long-running background tasks.

FastAPI's asynchronous capabilities do not automatically make CPU-intensive inference non-blocking.

We will evaluate whether model inference should run:
- In a separate process.
- Through a dedicated local inference runtime.
- Through a controlled background worker.
- Within the application process for lightweight workloads.

The implementation should avoid blocking unrelated customer requests while a model is generating a response.

## 10. Consequences

### Positive consequences
- A unified Python ecosystem for backend and agent orchestration.
- Easier integration with speech and AI libraries.
- Lower initial integration complexity.
- Practical experience with FastAPI.
- Clear separation between frontend and backend responsibilities.

### Trade-offs
- We must manage Python's synchronous and asynchronous execution carefully.
- CPU-intensive workloads may require separate processes.
- The frontend and backend will use different programming languages.
- Model inference performance must be measured independently of API performance.

## 11. Reconsideration Criteria

We should reconsider the framework or language if:

- AI processing becomes easier to operate as a separate service.
- Performance measurements reveal a significant bottleneck that cannot be addressed through appropriate process separation or optimisation.
- Deployment requirements introduce constraints that materially favour another technology.
- The application evolves into a substantially different workload.

A language change should be based on demonstrated technical requirements, not simply preference for a different framework.

## 12. Related Documentation

- `docs/03-system-design/architecture.md`
- `docs/03-system-design/agent-orchestration.md`
- `docs/03-system-design/voice-architecture.md`
- `docs/03-system-design/tool-catalog.md`
- `docs/04-technical-decisions/ADR-001-voice-architecture-and-model-strategy.md`
- `docs/04-technical-decisions/ADR-002-agent-orchestration-framework.md`

## 13. Final Technology Selection

| Layer | Technology | Status |
|---|---|---|
| Backend language | Python | Chosen |
| Backend framework | FastAPI | Selected |
| Agent orchestration | LangGraph | Chosen |
| AI integrations | Selective LangChain components | Proposed |
| Frontend language | TypeScript | Proposed |
| Frontend framework | React | Proposed |
| Database | PostgreSQL | Chosen |

The final implementation will be validated through testing and measured performance.