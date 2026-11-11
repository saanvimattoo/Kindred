# ADR-007: Frontend–Backend Communication Architecture

## 1. Status

**REST APIs:** Selected for standard application communication.

**WebSockets:** Selected as the initial transport for active voice conversations.

**WebRTC:** Deferred as a potential alternative for real-time audio transport.

**Implementation:** Pending.

## 2. Context

The application has two distinct communication requirements.

First, it must support ordinary application operations such as authentication, retrieving orders, loading conversation history and accessing customer information.

Second, it must support a continuous, interactive voice conversation between the browser and the backend.

These requirements have different communication characteristics.

Ordinary application requests are generally independent request-response operations.

Voice interactions require persistent, bidirectional communication, audio streaming, real-time events and interruption handling.

We need a communication architecture that supports both without introducing unnecessary infrastructure.

## 3. Requirements

The communication architecture should support:

1. Standard request-response APIs.
2. Authentication and protected operations.
3. Retrieval of orders and conversation history.
4. Persistent bidirectional communication.
5. Streaming microphone audio.
6. Streaming generated audio.
7. Partial transcription and agent status events.
8. Interruption and cancellation events.
9. Connection failure detection and recovery.
10. Multiple concurrent customer sessions.
11. Browser compatibility.
12. Zero-cost local development.
13. A future path towards more advanced real-time media transport.

## 4. Alternatives Considered

### Option A: REST APIs Only

Use HTTP request-response communication for all frontend/backend interactions.

**Advantages**
- Simple and widely understood.
- Easy to implement with FastAPI.
- Stateless request handling.
- Straightforward authentication and API testing.
- Suitable for standard application operations.

**Disadvantages**
- Repeated requests or polling would be required for ongoing updates.
- Less suitable for continuous bidirectional communication.
- Audio streaming and interruption handling would require additional mechanisms.
- Polling introduces unnecessary requests and potentially delayed updates.

REST is suitable for ordinary application operations, but it is not our preferred transport for the active voice interaction.

### Option B: REST APIs + WebSockets

Use REST for ordinary application operations and WebSockets for active conversational communication.

A WebSocket connection remains open and supports bidirectional communication between the browser and backend.

**Advantages**
- Supports continuous two-way communication.
- Can transmit binary audio chunks and structured control events.
- Integrates with FastAPI.
- Relatively straightforward to develop and debug.
- Does not require a separate media server for our initial architecture.
- Suitable for streaming transcription, agent events and generated audio.

**Disadvantages**
- Runs over TCP, so retransmission and head-of-line blocking can affect latency.
- Audio chunking, buffering and playback coordination must be implemented.
- Reconnection and session recovery require application logic.
- Does not automatically provide audio-specific media handling.

### Option C: REST APIs + WebRTC

Use REST for standard application operations and WebRTC for real-time audio communication.

WebRTC is designed for real-time audio and video transport.

**Advantages**
- Designed for real-time media.
- Provides media-oriented buffering and jitter handling.
- Supports browser audio capture and playback.
- Uses media transport mechanisms suited to interactive communication.
- Can be a strong foundation for advanced real-time voice experiences.

**Disadvantages**
- More complicated connection establishment.
- Requires signalling to establish the media connection.
- May require STUN and TURN infrastructure depending on network conditions.
- Requires compatible backend media handling.
- More complex debugging and local development.
- Introduces additional components that may not be justified initially.

WebRTC does not automatically require a paid service. Its infrastructure can be self-hosted, but this introduces additional operational work.

### Option D: REST + WebSockets + WebRTC

Use REST for application operations, WebSockets for signalling or control events, and WebRTC for media transport.

**Advantages**
- Separates ordinary APIs, control communication and media transport.
- Provides flexibility for sophisticated real-time interactions.
- Allows media and application control to use appropriate protocols.

**Disadvantages**
- More moving parts.
- Additional connection and failure-handling logic.
- Greater development and testing complexity.
- Not justified until we establish a real need for WebRTC.

## 5. Important Technical Distinction

REST, WebSockets and WebRTC are not interchangeable technologies.

### REST
A request-response application communication pattern over HTTP.

Examples:
- Login.
- Retrieve orders.
- Load conversation history.
- Retrieve shipment status.

### WebSockets
A persistent, bidirectional communication channel.

Examples:
- Send microphone audio chunks.
- Receive partial transcripts.
- Receive agent status updates.
- Stream generated audio.
- Send interruption and cancellation events.

### WebRTC
A real-time communication technology designed for audio and video media.

Examples:
- Real-time microphone audio transport.
- Real-time generated audio transport.
- Media handling designed for interactive communication.

WebRTC can also be used with separate signalling and application control channels.

## 6. Comparison

| Criterion | REST only | REST + WebSockets | REST + WebRTC |
|---|---|---|---|
| Standard application APIs | Strong | Strong | Strong |
| Bidirectional communication | Limited | Strong | Strong |
| Audio streaming | Requires additional mechanisms | Supported through custom streaming | Media-oriented |
| Audio buffering and jitter handling | Application-managed | Application-managed | Media capabilities provided |
| Implementation complexity | Low initially | Moderate | Higher |
| Interruption logic | Application-managed | Application-managed | Application-managed |
| Browser support | Strong | Strong | Strong in modern browsers |
| Initial project suitability | Insufficient alone | Strong | Potentially excessive initially |

The combined REST + WebSockets + WebRTC architecture is also possible, but it adds complexity beyond our initial requirements.

## 7. Decision

We will use **REST APIs and WebSockets** for the initial implementation.

### REST Responsibilities

FastAPI REST endpoints will handle:
- Authentication-related operations.
- Customer information retrieval.
- Order and shipment retrieval.
- Conversation creation.
- Conversation history retrieval.
- Conversation resumption.
- Other ordinary application operations.

### WebSocket Responsibilities

The WebSocket connection will handle active voice communication:
- Microphone audio input.
- Audio chunks.
- Partial transcription events.
- Agent processing status.
- Generated audio output.
- Interruption events.
- Playback cancellation events.
- Connection errors and recovery events.

The exact message schemas and audio format will be defined during implementation.

## 8. Voice Communication Flow

The initial communication flow will be:

1. Customer opens the conversation interface.
2. Frontend obtains microphone permission.
3. Frontend establishes an authenticated WebSocket connection.
4. Audio is captured and transmitted in chunks.
5. Backend processes the incoming audio.
6. The agent receives the recognised customer input.
7. LangGraph coordinates the response and any required tools.
8. Generated speech is returned through the WebSocket.
9. Frontend plays the audio.
10. If the customer interrupts, the frontend and backend coordinate cancellation of unnecessary processing and playback.

The application must distinguish between cancelling audio generation and cancelling an already-executing business transaction.

## 9. WebSocket Reliability and Recovery

A persistent connection can fail because of:
- Network interruptions.
- Browser suspension or navigation.
- Backend restarts.
- Temporary server overload.
- Authentication expiry.

The application must therefore distinguish between a conversation and an active connection.

A conversation can outlive multiple WebSocket sessions.

On reconnection:
- Authenticate the customer again as required.
- Associate the connection with the correct conversation.
- Restore relevant conversation state.
- Avoid blindly replaying old audio.
- Check the status of any uncertain action before retrying it.

WebSocket reconnection must not automatically imply that a business transaction should be repeated.

## 10. Interruption Handling

Neither WebSockets nor WebRTC automatically implements intelligent conversational interruption handling.

Our application must coordinate:

- Voice activity detection.
- New speech detection.
- Cancellation of current audio playback.
- Cancellation of unnecessary generation.
- Processing of the new customer request.
- LangGraph workflow interruption or resumption.
- Preservation of relevant conversation context.
- Verification of already-executing backend actions.

Transport-level interruption and agent workflow interruption are separate responsibilities.

## 11. Why WebRTC Is Deferred

WebRTC is a credible future option, not a technology we are rejecting.

We are deferring it because:

1. Our initial implementation is a local development environment.
2. WebSockets are sufficient to validate the complete voice-agent workflow.
3. We want to establish baseline latency and reliability first.
4. We can avoid introducing media-server and signalling complexity prematurely.
5. Our current priority is correct conversational behaviour and transactional reliability.

We will keep the voice processing and transport layers sufficiently separated so that a future WebRTC implementation does not require rewriting the agent or business backend.

## 12. Consequences

### Positive consequences
- Clear separation between ordinary application requests and active voice communication.
- Straightforward initial implementation with FastAPI.
- Bidirectional streaming support.
- Lower initial infrastructure complexity.
- A path towards WebRTC if future measurements justify it.

### Trade-offs
- Audio buffering and streaming coordination require application-level work.
- TCP behaviour can affect latency.
- WebSocket lifecycle and reconnection need careful handling.
- The initial architecture may need additional media infrastructure if requirements grow.

## 13. Reconsideration Criteria

We should evaluate WebRTC if:

- Measured audio latency is unacceptable.
- Network jitter significantly affects the conversation.
- WebSocket audio transport becomes a bottleneck.
- More sophisticated real-time media handling is required.
- A self-hosted WebRTC solution provides a meaningful performance advantage.

The decision should be supported by measured performance, not assumptions that WebRTC is automatically faster in every deployment.

## 14. Related Documentation

- `docs/03-system-design/architecture.md`
- `docs/03-system-design/voice-architecture.md`
- `docs/03-system-design/agent-orchestration.md`
- `docs/03-system-design/conversation-state-model.md`
- `docs/04-technical-decisions/ADR-001-voice-architecture-and-model-strategy.md`
- `docs/04-technical-decisions/ADR-003-backend-language-and-framework.md`
- `docs/04-technical-decisions/ADR-005-application-architecture.md`
- `docs/04-technical-decisions/ADR-006-frontend-framework-and-technology.md`

## 15. Final Communication Technology Selection

| Responsibility | Technology | Status |
|---|---|---|
| Standard application communication | REST APIs | Selected |
| Active voice communication | WebSockets | Selected initially |
| Real-time media transport alternative | WebRTC | Deferred |
| Backend communication framework | FastAPI | Selected |
| Frontend communication client | React and TypeScript | Selected |

The implementation must be validated through connection-recovery tests, concurrent-session tests, streaming performance measurements and interruption tests.