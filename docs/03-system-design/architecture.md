# System Architecture

## 1. Product Architecture Overview

The system is a voice-first, context-aware, tool-using AI agent for e-commerce post-purchase support.

Customers interact with the agent through natural speech, with text available as an alternative interface.

The AI agent understands customer requests, maintains conversational context, selects appropriate backend tools, and coordinates actions. The backend remains responsible for authentication, authorization, business rules, transactional execution, and data integrity.

**Core architectural principle:**

Conversation should be the interface. Resolution should be the outcome.

## 2. Architectural Approach

The system will initially use a single-agent, hybrid tool-using architecture.

- A single central AI agent handles natural-language understanding, intent interpretation, contextual reasoning, and tool orchestration.
- The application manages structured conversation state independently of the LLM.
- Backend tools expose explicitly permitted operations to the agent.
- Backend services enforce business rules, eligibility, authentication, authorization, and transactional safety.
- The database stores persistent customer, order, conversation, and transaction information.
- Evaluation and observability components monitor agent behaviour and system reliability.

A multi-agent architecture is not part of the initial MVP. Specialised agents may be considered later if actual system complexity justifies them.

## 3. High-Level Architecture Components

### 3.1 Voice and Conversation Interface

Responsible for customer interaction.

Responsibilities:
- Accept spoken customer requests.
- Provide spoken agent responses.
- Support text-based interaction as a fallback and testing interface.
- Handle voice interruptions and changes in customer requests.
- Maintain the connection between the customer and their conversation session.

The exact speech architecture (real-time speech-to-speech or modular speech processing) remains undecided.

### 3.2 AI Agent Orchestrator

The central conversational intelligence component.

Responsibilities:
- Understand natural-language requests.
- Identify customer intents.
- Interpret references to orders, products, and other entities.
- Use conversation state and relevant conversation history.
- Determine when clarification is required.
- Select and invoke appropriate backend tools.
- Interpret tool results and decide the next conversational step.
- Handle multiple intents and orders within a conversation.
- Communicate results naturally to the customer.

The LLM must not independently enforce business rules or authorize transactions.

### 3.3 Conversation and Session Management

Responsible for managing customer sessions and application-owned conversation state.

Responsibilities:
- Maintain isolated sessions for different customers.
- Persist and retrieve conversation history.
- Maintain structured intent, entity, and action state.
- Track pending requests and confirmation requirements.
- Support topic switching and multiple active requests.
- Restore conversations after temporary interruptions or reconnections.
- Prevent context from leaking between customers.

The application-managed state is authoritative for operational information such as pending actions and transaction status.

### 3.4 Tool and Workflow Layer

Provides the AI agent with controlled access to backend capabilities.

Initial tools may include:
- Retrieve customer orders.
- Retrieve order and shipment details.
- Investigate shipment delays.
- Check cancellation eligibility.
- Execute eligible cancellations.
- Retrieve saved delivery addresses.
- Check address-change eligibility and serviceability.
- Execute eligible address changes.
- Create and retrieve support tickets.

Tools must have explicit input schemas, validation, permission boundaries, and defined result formats.

### 3.5 Backend Services

Responsible for deterministic business operations.

Responsibilities:
- Authentication and authorization.
- Customer and order ownership validation.
- Business-rule and eligibility checks.
- Transaction execution.
- Duplicate-action prevention.
- Transaction status verification.
- Error handling and recovery.

The LLM cannot bypass these checks.

### 3.6 Database

Stores persistent application information, including:
- Customers and authentication references.
- Products and order items.
- Orders and shipment information.
- Delivery addresses.
- Conversation history and structured state.
- Transaction and action records.
- Support tickets.
- Operational events and audit information.

The final data model and database technology will be determined during detailed design.

### 3.7 Evaluation and Observability

Responsible for monitoring system behaviour and quality.

Responsibilities:
- Track intent recognition and order identification.
- Record tool selection and execution outcomes.
- Measure conversation and tool latency.
- Capture failures and escalation events.
- Evaluate context retention and multi-intent handling.
- Maintain appropriate audit trails for consequential actions.

## 4. High-Level Request Flow

A typical customer interaction follows this flow:

1. The customer speaks or sends a text message.
2. The conversation interface passes the request to the application.
3. The application identifies the authenticated customer and retrieves the appropriate session and conversation state.
4. The AI agent receives the customer request, relevant history, and structured state.
5. The agent interprets the request and determines whether clarification or a backend operation is required.
6. If necessary, the agent selects and invokes an appropriate tool.
7. The backend validates authorization, business rules, and operation eligibility.
8. The backend executes the operation when permitted and returns a structured result.
9. The application updates conversation and action state based on verified results.
10. The agent generates a natural-language response.
11. The interface delivers the response through speech or text.

## 5. Conversation History and Structured State

The system will maintain both conversation history and structured conversation state.

**Conversation history** records what the customer and agent said.

**Structured conversation state** represents what is currently happening in the conversation.

Structured state may include:

- Customer and session references.
- Active and previously handled intents.
- Referenced order identifiers.
- Relevant entities and collected information.
- Pending actions.
- Action execution status.
- Confirmation requirements and status.
- Current conversational context.

The LLM may interpret and propose updates to conversational state, but the application validates and manages those updates.

Backend transaction records remain authoritative for actual operation outcomes.

The detailed state model will be designed separately.

## 6. Multi-Customer and Concurrent Conversation Handling

The system will support multiple customers interacting simultaneously.

- Each customer session must remain isolated.
- Conversation history and structured state must be associated with the correct customer and session.
- Every backend operation must validate customer ownership and authorization.
- Concurrent operations must not compromise transaction integrity.
- Failures in one customer's session must not interfere with another customer's conversation.

The initial implementation will demonstrate this using a controlled workload and concurrent-session tests.

## 7. Voice Architecture

Voice is a core part of the product, not an optional interface added after the AI agent is complete.

The system must account for:
- Speech input and output.
- Conversation continuity.
- Customer interruptions and barge-in.
- Speech recognition errors.
- Response latency.
- Network interruptions.
- Voice-to-text fallback.

Two approaches will be evaluated:

1. Modular pipeline: Speech-to-Text → AI Agent → Text-to-Speech.
2. Real-time speech-to-speech architecture with controlled backend tool orchestration.

The final approach will be selected after comparing conversational quality, tool control, reliability, latency, cost, and implementation complexity.

## 8. Security and Transaction Safety

- The backend enforces authentication and authorization.
- Customer data access is restricted to the authenticated customer.
- All consequential operations require appropriate customer confirmation.
- Backend business rules determine transaction eligibility.
- Duplicate transactional requests must be handled safely.
- Transaction outcomes must be verified before the agent reports success.
- Sensitive information must be protected in conversation records and logs.

## 9. Initial Architecture Boundaries

The initial implementation will use a controlled, manageable architecture.

- Begin with a single AI agent.
- Keep backend responsibilities clearly separated from AI reasoning.
- Use modular tools rather than introducing unnecessary specialised agents.
- Maintain structured conversation state.
- Support isolated concurrent sessions.
- Use a controlled sample e-commerce dataset and backend.
- Avoid premature microservices and large-scale distributed infrastructure.

The architecture should remain modular enough to evolve as real requirements emerge.

## 10. Decisions Still to Be Finalised

The following decisions require further investigation:

- Voice processing architecture and provider.
- LLM selection and tool-calling approach.
- Conversation-state data model.
- Backend framework and API design.
- Database technology and schema.
- Session and connection management.
- Authentication implementation.
- Deployment architecture.

Technology choices will be made after evaluating requirements and trade-offs rather than selecting tools simply because they are popular.

## 11. Guiding Engineering Principle

Build a system that can understand natural conversations, maintain reliable context, execute permitted actions safely, recover from failures, and demonstrate its correctness through testing and evaluation.

The goal is not to maximise architectural complexity. It is to build a reliable and genuinely useful AI-powered product.