# ADR-006: Frontend Framework and Technology Selection

## 1. Status

**Frontend framework:** React — Selected as the project direction.

**Frontend language:** TypeScript — Selected.

**Implementation:** Pending.

The choices are based on project requirements, ecosystem suitability and full-stack engineering learning value.

## 2. Context

The application is a voice-first conversational e-commerce support agent.

The frontend is not simply an interface for displaying order information. It is responsible for delivering the primary conversational experience.

Customers should be able to:
- Start and resume support conversations.
- Speak naturally through their browser.
- See live transcription and agent responses.
- Hear generated speech.
- Interrupt the agent while it is speaking.
- Switch topics without losing relevant context.
- Confirm or cancel consequential actions.
- View order and shipment information.
- Recover from connection interruptions.

The frontend must communicate with a Python/FastAPI backend using REST APIs and WebSockets.

We also want practical experience with technologies relevant to full-stack engineering roles.

## 3. Requirements

The frontend technology should support:

1. A responsive web application.
2. Browser microphone access.
3. Audio capture and playback.
4. Real-time WebSocket communication.
5. Conversation and session state management.
6. Live transcription and streaming responses.
7. Interruption and playback cancellation.
8. Authentication and protected application routes.
9. Accessible and understandable UI components.
10. Type-safe communication with backend APIs.
11. Maintainable component architecture.
12. Zero-cost local development.

The application should initially support desktop and mobile browsers, with the conversation interface in the foreground. Background audio and phone-call-style behaviour are outside the initial scope.

## 4. Alternatives Considered

### Option A: React + TypeScript

React is a component-based frontend library, while TypeScript adds static typing to JavaScript.

**Advantages**
- Large ecosystem and extensive documentation.
- Component-based architecture suits reusable conversation UI elements.
- Strong support for real-time frontend applications.
- Extensive ecosystem for WebSocket and browser audio integration.
- TypeScript helps define and validate API data contracts at development time.
- Strong compatibility with modern frontend tooling.
- Practical experience relevant to full-stack and frontend engineering roles.

**Disadvantages**
- Requires deliberate state-management and component-architecture decisions.
- React itself does not provide every application feature.
- The ecosystem contains many optional libraries, which can lead to unnecessary dependencies.
- Incorrect component lifecycle and state handling can create problems in real-time applications.

### Option B: Vue + TypeScript

Vue is a progressive frontend framework with a component-based development model.

**Advantages**
- Accessible learning curve.
- Built-in reactivity model.
- Component-based architecture.
- TypeScript support.
- Suitable for interactive and real-time web applications.
- Provides an integrated framework experience for many common frontend needs.

**Disadvantages**
- Smaller ecosystem and hiring footprint than React in some markets.
- Fewer reasons to choose it over React for this particular project.
- Some third-party integrations and examples may be more readily available in React.

Vue remains a technically valid alternative.

### Option C: Angular + TypeScript

Angular is a comprehensive frontend framework with an integrated application architecture.

**Advantages**
- Strong TypeScript integration.
- Structured application architecture.
- Dependency injection and established patterns.
- Built-in routing and other application facilities.
- Suitable for large enterprise frontend applications.

**Disadvantages**
- More framework concepts and conventions to learn.
- Greater initial complexity than needed for our application.
- Its comprehensive structure may introduce unnecessary overhead for a solo project.

Angular is a strong option for applications that benefit from its opinionated enterprise architecture, but it is not necessary for our initial requirements.

### Option D: Vanilla JavaScript and HTML/CSS

Build the frontend without a major UI framework.

**Advantages**
- Minimal dependencies.
- Direct access to browser APIs.
- Useful for understanding browser fundamentals.
- Simple initial setup.

**Disadvantages**
- More manual work for component reuse and UI organisation.
- Application state management becomes harder as interactions grow.
- Maintaining a complex conversational interface becomes less convenient.
- Less direct experience with a widely used modern frontend framework.

This could work for a small prototype, but our application has enough interactive behaviour to justify a frontend framework.

## 5. Comparison

| Criterion | React + TypeScript | Vue + TypeScript | Angular | Vanilla JavaScript |
|---|---|---|---|---|
| Component architecture | Strong | Strong | Strong | Manual |
| TypeScript support | Strong | Strong | Built-in | Requires additional setup |
| Ecosystem | Very large | Large | Large | Browser ecosystem |
| Initial complexity | Moderate | Low to moderate | Higher | Low initially |
| Application structure | Flexible | Integrated conventions | Opinionated | Self-managed |
| Real-time UI suitability | Strong | Strong | Strong | Possible |
| Hiring relevance | Strong | Market-dependent | Strong | Foundational skill |
| Fit for our project | Strong | Strong alternative | More than needed | Less suitable as project grows |

These are qualitative comparisons, not claims that one framework is universally superior.

## 6. Decision

We will use **React with TypeScript** for the frontend.

Reasons:

1. React's component model fits our conversational interface.
2. It supports the interactive state changes required for live voice conversations.
3. It has a mature ecosystem for browser audio and WebSocket integration.
4. TypeScript provides clearer contracts between the frontend and FastAPI backend.
5. It offers useful full-stack engineering experience.
6. It provides enough flexibility without requiring a highly opinionated application framework.

## 7. Frontend Responsibilities

The frontend will handle:

### Conversation Interface
- Starting and resuming conversations.
- Displaying conversation messages.
- Showing live transcription.
- Displaying agent status and responses.
- Allowing customers to change topics.

### Voice Interface
- Microphone permissions.
- Audio capture.
- Streaming audio to the backend.
- Playing generated speech.
- Stopping playback when interrupted.
- Displaying microphone and connection status.
- Handling voice failures.

### Customer Interface
- Authentication and sign-in.
- Order and shipment information.
- Address selection.
- Action confirmation.
- Cancellation and return status.
- Support escalation.

### Application State
- Active conversation and session information.
- Temporary UI state.
- Connection status.
- Audio playback state.
- Pending confirmation presentation.

The backend remains authoritative for authentication, authorization, business rules and transactional outcomes.

## 8. Frontend and Backend Integration

The frontend will communicate with FastAPI through two primary mechanisms.

### REST APIs

Used for ordinary application operations, including:
- Authentication-related requests.
- Retrieving orders.
- Loading conversation history.
- Starting and resuming conversations.
- Retrieving customer information.

### WebSockets

Used for the active voice interaction:
- Audio input streaming.
- Partial transcription events.
- Agent response events.
- Audio output chunks.
- Interruption and cancellation events.
- Connection and error notifications.

The exact event schemas and audio transport format will be defined separately.

## 9. TypeScript and API Contracts

We will use TypeScript types to describe API request and response structures.

However, frontend TypeScript types do not validate incoming network data at runtime.

The backend remains responsible for request validation and authorization.

We will evaluate a shared or generated API contract approach when the API schemas are defined, rather than manually maintaining duplicate definitions indefinitely.

## 10. UI Architecture Considerations

The frontend should be organised around meaningful responsibilities.

Potential areas include:
- Authentication.
- Conversation.
- Voice interaction.
- Order information.
- Customer actions.
- Shared UI components.
- API and WebSocket clients.

We should avoid placing all application logic inside large React components.

Real-time audio processing, connection management and business-facing UI state should have clear boundaries.

We will choose additional libraries only when their benefits justify the dependency.

## 11. Consequences

### Positive consequences
- Reusable frontend components.
- Strong ecosystem for interactive web applications.
- Type-safe application development.
- Good fit for the voice-first interface.
- Practical React and TypeScript experience.

### Trade-offs
- We must design state management carefully.
- Real-time audio introduces browser-specific complexity.
- TypeScript does not replace backend validation.
- We need to manage WebSocket lifecycle and reconnection behaviour.

## 12. Reconsideration Criteria

We should reconsider the frontend choice if:
- Browser audio requirements cannot be supported reliably.
- The project evolves into a fundamentally different interface.
- Another framework demonstrates a meaningful advantage for the requirements.
- Measured maintainability or performance issues justify a change.

We will not change frameworks merely to follow trends.

## 13. Related Documentation

- `docs/03-system-design/architecture.md`
- `docs/03-system-design/voice-architecture.md`
- `docs/03-system-design/agent-orchestration.md`
- `docs/04-technical-decisions/ADR-003-backend-language-and-framework.md`
- `docs/04-technical-decisions/ADR-005-application-architecture.md`

## 14. Final Technology Selection

| Layer | Technology | Status |
|---|---|---|
| Frontend framework | React | Selected |
| Frontend language | TypeScript | Selected |
| Backend language | Python | Chosen |
| Backend framework | FastAPI | Selected |
| Agent orchestration | LangGraph | Chosen |
| Primary database | PostgreSQL | Chosen |
| Frontend/backend communication | REST + WebSockets | Initial direction |

The frontend implementation will be validated through browser compatibility, accessibility, voice interaction and real-time performance testing.