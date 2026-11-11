# LLM–Application Interface

## 1. Purpose

This document defines how the LLM communicates with the application, how it requests actions, and how the application validates and executes those requests.

The LLM is responsible for interpreting customer messages and proposing decisions. The application remains responsible for controlling execution, enforcing business rules, managing conversation state, and ensuring safe interactions with backend systems.

## 2. Responsibilities

### LLM responsibilities

The LLM is responsible for:

- Understanding natural-language customer messages.
- Identifying customer intents and relevant entities.
- Interpreting conversation history and current structured state.
- Identifying missing or ambiguous information.
- Selecting appropriate tools when backend information or actions are required.
- Formulating customer-facing responses.
- Proposing relevant conversation-state updates.

### Application responsibilities

The application is responsible for:

- Providing relevant context to the LLM.
- Supplying available tool definitions.
- Validating LLM outputs and tool arguments.
- Enforcing authentication, authorization, and business rules.
- Executing approved tool requests.
- Managing orchestration limits, timeouts, and retries.
- Maintaining authoritative conversation state.
- Recording tool executions and their outcomes.

The LLM must never directly access the database or execute backend operations.

## 3. Information Provided to the LLM

The application constructs the LLM input using relevant information such as:

- Latest customer message.
- Relevant conversation history.
- Current structured conversation state.
- Authenticated customer context, when available.
- Available tool definitions and their input requirements.
- Relevant permissions and operational constraints.

Only the context necessary for the current interaction should be provided.

Sensitive authentication credentials, OTPs, and unnecessary personal information must not be exposed to the LLM.

## 4. Conceptual LLM Response Types

The LLM should produce a structured decision rather than relying exclusively on unrestricted natural-language output.

The conceptual response types are:

### ASK_CLARIFICATION

Used when required information is missing or ambiguous.

Example: The customer has multiple active orders and says, "Cancel my order."

### CALL_TOOL

Used when information must be retrieved or an operation must be requested from the backend.

Example: Request the shipment status of a particular order.

### REQUEST_CONFIRMATION

Used when an action requires explicit customer approval.

Example: Ask the customer to confirm cancellation before execution.

The application must independently enforce mandatory confirmation rules, regardless of what the LLM proposes.

### RESPOND

Used when the agent can answer using the available context without requiring another backend operation.

### ESCALATE

Used when the customer requests human support or the issue requires human intervention.

These response types describe the logical interaction contract. The exact API representation will be decided when selecting the LLM provider and implementation approach.

## 5. Tool Calling and Execution

The LLM may request one or more backend tools during an interaction.

Each tool must have:

- A clearly defined purpose.
- A defined input schema.
- Defined output structure.
- Explicit execution permissions.
- Appropriate error responses.

The application must validate every tool request before execution.

Validation includes:

- Confirming that the requested tool exists and is allowed.
- Checking that arguments match the expected schema.
- Checking authentication and authorization.
- Enforcing relevant business rules.
- Applying execution limits and timeouts.
- Preventing duplicate transactional operations where necessary.

The LLM may request sequential tool calls when one result is needed to determine the next operation.

Parallel execution can be considered later when operations are independent and it provides a meaningful benefit.

## 6. Validation and Error Recovery

Invalid LLM output or tool requests must never crash the application or reach the database.

The application should:

1. Reject the invalid request.
2. Return a structured error describing the problem without exposing sensitive internal information.
3. Allow a limited recovery attempt by the LLM when appropriate.
4. If recovery fails, ask the customer for clarification or provide a safe fallback response.

Repeated failures must not cause an unlimited retry loop.

Backend failures and timeouts must also be handled explicitly. A timeout does not necessarily mean a transactional operation failed.

For uncertain action outcomes, the application must check the backend status before considering a retry.

## 7. Conversation State Updates

The LLM may propose updates to structured conversation state.

However:

- The application validates proposed updates.
- The application manages authoritative conversation and intent state.
- Backend execution results determine the authoritative status of transactional actions.
- The conversation history and structured state must remain consistent.

The LLM must not independently mark a backend action as successful without verified execution results.

## 8. Bounded Orchestration

Tool execution must operate within configurable limits, including:

- Maximum tool calls per orchestration turn.
- Maximum execution time.
- Tool-specific timeouts.
- Limited retries.
- Appropriate safeguards against duplicate operations.

These limits prevent uncontrolled execution and excessive resource consumption.

## 9. Observability

The application should capture structured information about:

- Customer intent and relevant entities.
- LLM decision type.
- Requested tool and validated arguments.
- Validation outcomes.
- Tool execution results.
- Errors and recovery attempts.
- Action status and conversation-state transitions.
- Latency and resource usage.

We should record observable decisions and execution outcomes rather than storing or exposing the LLM's private chain of thought.

## 10. Architecture Principle

The LLM proposes. The application validates and orchestrates. The backend enforces business rules and executes operations.

This separation allows the agent to remain conversational and adaptive while keeping sensitive operations controlled, auditable, and reliable.

## 11. Open Implementation Decisions

The following decisions remain open:

- LLM provider and model.
- Native tool-calling API versus another structured-output mechanism.
- Exact request and response schemas.
- Tool execution framework.
- Context construction and history retrieval strategy.
- Orchestration limits and retry policies.
- Model evaluation and failure-handling strategy.

These decisions will be made during implementation planning and technical experimentation rather than assumed prematurely.

## 12. Interruptible Orchestration and Topic Switching

The agent must support customer interruptions and topic changes during an ongoing orchestration turn.

This is particularly important for the voice-first interface, where customers should be able to interrupt the agent naturally rather than wait for the current response or tool-execution sequence to finish.

### Expected Behaviour

When a new customer message interrupts ongoing orchestration:

- The application should prioritize the customer's latest input.
- Unnecessary pending operations should be stopped or cancelled where possible.
- Completed tool results should be preserved when relevant.
- The agent should re-evaluate the latest customer intent using the updated conversation context.
- The conversation's structured state should be updated without losing relevant information from the interrupted interaction.

### Safe Interruption Handling

Interruption does not automatically mean that an operation has been cancelled.

The application must distinguish between:

- Operations that have not started.
- Read-only operations currently executing.
- Operations that have completed.
- Transactional operations that are executing or have an uncertain outcome.

For transactional operations, the application must verify the actual backend outcome before retrying, reporting success, or attempting another operation.

The system must prevent interrupted orchestration from causing duplicate or unintended actions.

### Context Preservation

When a customer changes topics:

- Preserve relevant completed results and previous intent context.
- Track the status of the interrupted intent.
- Allow the customer to return to an earlier topic.
- Avoid mixing order-specific information or pending actions across intents.

An interrupted intent should not automatically be marked as completed or failed.

### Architecture Principle

The voice interaction layer must support interruption, while the application orchestration layer ensures that interruption does not compromise backend execution, conversation consistency, or transactional safety.

## 13. Orchestration Turn Lifecycle

### 13.1 What Is an Orchestration Turn?

An orchestration turn begins when the customer provides a new message or voice input and ends when the agent reaches a response or action boundary.

A single turn may involve multiple LLM calls and backend tool executions.

For example, a customer asks why an order is delayed. The agent may retrieve the order, retrieve tracking events, check the delivery estimate, and then formulate a response. These operations belong to one orchestration turn.

A clarification or confirmation request ends the current turn. The customer's next response starts a new turn within the same conversation.

### 13.2 Lifecycle

1. **Receive customer input:** Receive and interpret the latest text or transcribed voice input.
2. **Load context:** Retrieve relevant conversation history, structured state, authenticated customer context and applicable tool definitions.
3. **Invoke the LLM:** Request a structured decision based on the available context.
4. **Validate the decision:** Check the response format, requested operation, tool availability, permissions and applicable safety rules.
5. **Process the decision:**
   - `ASK_CLARIFICATION`: Ask the customer for missing or ambiguous information.
   - `CALL_TOOL`: Validate and execute an allowed tool request.
   - `REQUEST_CONFIRMATION`: Present the proposed consequential action and wait for customer approval.
   - `RESPOND`: Provide a conversational response.
   - `ESCALATE`: Initiate the controlled human-support workflow.
6. **Process tool results:** Return structured results to the LLM when further interpretation or another tool call is required.
7. **Continue or stop:** Continue orchestration when another step is necessary, subject to execution limits. Otherwise, end the turn.
8. **Persist outcomes:** Save messages, state transitions, tool execution metadata, action outcomes and relevant timestamps.

### 13.3 Turn Completion Conditions

An orchestration turn ends when:

- A final response has been prepared.
- Clarification is required from the customer.
- Explicit customer confirmation is required.
- Human escalation has been initiated.
- A safety restriction prevents further execution.
- An execution limit or unrecoverable failure requires the agent to stop and provide an appropriate fallback.

When clarification or confirmation is pending, the relevant state must be persisted so the conversation can resume correctly.

### 13.4 Execution Boundaries

Every turn operates within configurable limits, including:

- Maximum LLM calls.
- Maximum tool executions.
- Maximum total orchestration duration.
- Tool-specific timeouts.
- Bounded retries.

The application must prevent invalid model output, repeated tool calls or unexpected failures from causing an uncontrolled execution loop.

Transactional operations must follow the safety and idempotency rules defined in the backend tool catalogue.

### 13.5 Persistence and Recovery

The application must persist enough information to resume a conversation after a session disconnect or interruption.

This includes:

- Conversation and session references.
- Message history.
- Structured conversation and intent state.
- Pending confirmations and their expiry.
- Tool execution records.
- Action execution status.

A reconnect must not automatically repeat a transaction. The application must inspect the recorded action status and verify uncertain outcomes before attempting further execution.

### 13.6 Interruptions

A new customer input during an ongoing voice interaction should take priority over unnecessary pending work.

The orchestration layer should:

- Stop or cancel unnecessary pending operations where possible.
- Preserve completed tool results.
- Re-evaluate the latest customer input against the current conversation state.
- Preserve paused intents and pending actions.
- Avoid assuming that an already-started transactional operation has been cancelled.

The actual outcome of an in-progress transaction must be verified before the agent reports its status.

### 13.7 Core Principle

One customer input creates one orchestration turn. A turn may contain multiple bounded reasoning and tool-execution steps, but it must always terminate at a defined response, confirmation, clarification, escalation or fallback boundary.