# Conversation State Model

## 1. Purpose

This document defines how the application represents and manages customer conversations, messages, intents, entities, sessions, and backend actions.

The objective is to support reliable multi-turn conversations, multiple intents, multiple orders, concurrent customer sessions, and conversation recovery.

## 2. Core Architectural Decision

The application will maintain structured conversation state independently of the LLM.

The LLM is responsible for interpreting natural language, reasoning about customer requests, and coordinating tool usage.

The application is responsible for maintaining authoritative operational state, validating updates, and preserving conversation continuity.

Both conversation history and structured conversation state will be maintained.

- Conversation history records what was said.
- Structured state records what is currently happening.

## 3. Core Concepts

### 3.1 Customer

Represents an authenticated customer.

A customer may have multiple conversations over time.

Customer identity and account information are managed independently of individual conversations.

### 3.2 Conversation

Represents one continuous support interaction between a customer and the AI agent.

A conversation contains:
- Conversation identifier.
- Associated customer.
- Conversation history.
- Structured conversation state.
- Associated intents, entities, and actions.
- Creation and last-activity timestamps.
- Conversation status.

A customer may start multiple independent conversations.

Previous conversations may be retrieved when relevant, subject to customer authorization and privacy requirements.

A new conversation must not automatically inherit unresolved operational state from an older conversation.

### 3.3 Session

Represents an active interaction connection, such as a browser or voice session.

A session is distinct from a conversation.

A customer may disconnect and reconnect while retaining the same conversation.

Session management must support:
- Session identification.
- Connection status.
- Conversation association.
- Reconnection and recovery.
- Isolation between customers.

### 3.4 Message

Represents an individual communication between the customer and the agent.

Messages may contain:
- Message identifier.
- Conversation identifier.
- Speaker or role.
- Message content.
- Timestamp.
- Relevant metadata.

Conversation history is maintained as an ordered sequence of messages.

### 3.5 Intent

Represents an individual customer request or goal.

Examples:
- Shipment enquiry.
- Order cancellation.
- Delivery address change.
- Missing-delivery complaint.

Each intent has its own lifecycle and may reference one or more relevant entities.

Initial intent statuses:

- Active.
- Needs clarification.
- Awaiting confirmation.
- Paused.
- Completed.
- Failed.
- Escalated.
- Abandoned.

Multiple intents may exist within the same conversation.

An intent may be paused while another intent is handled and resumed later.

### 3.6 Entity

Represents an object referenced during a conversation.

Examples:
- Order.
- Product or order item.
- Shipment.
- Delivery address.
- Refund.
- Support ticket.

Entities help associate customer requests with the correct real-world records.

Ambiguous references must be resolved through clarification rather than guessing, particularly before consequential actions.

### 3.7 Action

Represents an operation requested from a backend tool.

Examples:
- Retrieve shipment details.
- Check cancellation eligibility.
- Execute cancellation.
- Update delivery address.
- Create a support ticket.

Initial action statuses:

- Pending.
- Executing.
- Succeeded.
- Failed.
- Unknown.

Intent status and action status must be tracked separately.

A backend action's verified outcome is authoritative. An uncertain outcome must be investigated before retrying a potentially consequential operation.

## 4. Relationships Between Concepts

The logical relationships are:

- One customer can have multiple conversations.
- One conversation can have multiple sessions over its lifetime.
- One conversation contains multiple messages.
- One conversation can contain multiple intents.
- One intent can reference multiple entities.
- One intent can require multiple backend actions.
- Each action must be associated with the relevant intent and operation context.

The detailed database relationships and schema will be designed separately.

## 5. Conversation State Management

The application-managed state will track information such as:

- Active and paused intents.
- Relevant order references.
- Collected information.
- Unresolved ambiguities.
- Pending confirmations.
- Actions currently executing.
- Verified action outcomes.
- Current conversational context.

The state must be updated in a controlled manner based on customer messages, validated LLM outputs, and backend results.

The LLM must not independently declare that a backend transaction succeeded.

## 6. Intent and Action Lifecycle

Intents and actions have independent lifecycles.

For example:

A customer requests cancellation of order #205.

The cancellation intent may be awaiting confirmation while the corresponding backend action remains pending.

After customer confirmation:
- The application validates the confirmation.
- The backend checks eligibility and authorization.
- The action is executed.
- The backend result is verified.
- The application updates the action status.
- The intent is updated based on the outcome.

This separation supports accurate tracking, recovery, and debugging.

## 7. Ambiguity and Clarification

The system must not guess when a request is ambiguous.

For example, if multiple orders could match "my other order", the agent must ask the customer to identify the intended order.

Before consequential operations:
- Identify the correct customer and order.
- Resolve relevant ambiguity.
- Check eligibility and authorization.
- Obtain explicit customer confirmation.
- Execute through validated backend tools.
- Verify the result.

Previously established context should be reused when unambiguous, avoiding unnecessary repeated questions.

## 8. Conversation Continuity and Recovery

Conversation history and structured state must be persisted so the customer can resume after temporary disconnection or page refresh.

On reconnection:
- Restore the appropriate conversation.
- Retrieve its structured state.
- Check the actual status of any pending backend operations.
- Resume the conversation without duplicating actions.

## 9. Multiple Conversations per Customer

A customer may create separate conversations for different support interactions.

Each conversation maintains independent history and state.

Previous conversation information may be retrieved when relevant, but:
- Past intents must not automatically become active in a new conversation.
- Previous transaction outcomes must remain verifiable.
- Pending operations must be checked against backend records.
- Customer authorization must be maintained.
- The agent must distinguish historical information from current requests.

## 10. Multi-Customer Isolation

Different customers must have completely isolated conversation and session state.

Every conversation and backend operation must be associated with the correct authenticated customer.

The system must prevent:
- Cross-customer conversation access.
- Leakage of order or account information.
- Incorrect association of actions with another customer's requests.
- Concurrent operations from corrupting conversation or transaction state.

## 11. Illustrative Example

A customer:
1. Asks about order #101.
2. Requests cancellation of order #205.
3. Pauses cancellation to return to the shipment enquiry.
4. Resumes cancellation.
5. Confirms the cancellation.

The application must preserve both intents independently, maintain their correct order references, and track cancellation confirmation and execution separately.

No cancellation should occur merely because the customer previously expressed an intention to cancel.

## 12. Open Design Questions

The following details remain to be determined:

- Exact conversation-state data structures.
- Database schema and relationships.
- How LLM outputs propose structured state updates.
- How the application validates state transitions.
- How conversation history is provided to the LLM.
- How older conversation history is summarised or retrieved.
- How concurrent updates to the same conversation are handled.

These decisions will be addressed during detailed technical design.

## Pending Confirmations and Expiry

An intent may have an associated action awaiting explicit customer confirmation.

- Pending confirmations must be associated with the correct intent, order, and proposed action.
- Confirmations must expire after a configurable period.
- An expired confirmation cannot be reused to execute an action.
- If the customer returns to an expired confirmation, the application must revalidate the action's eligibility and request fresh confirmation.
- Confirmation expiry must not be treated as cancellation of an operation that has already started.
- The application must verify the actual backend execution status before retrying or reporting an outcome.

This prevents stale approvals from authorizing unintended or outdated transactions.

## Multiple Active Intents and Context Resumption

A single conversation may contain multiple distinct customer intents. The application must maintain separate state for each intent while allowing the customer to switch between them.

### Intent Management

- Each distinct customer request should have its own intent record.
- Each intent must retain its associated entities, such as order IDs and relevant items.
- The application should track the currently active conversational focus.
- Other unresolved intents may remain paused or await customer input or confirmation.
- Completing one intent must not automatically complete other intents.

### Context Resolution

The agent should understand natural references to previously mentioned orders and requests, including phrases such as "the first order", "that delayed order", and "go back to the previous issue".

The application must validate resolved entities against the conversation context and authenticated customer's authorized data.

If a reference is ambiguous, the agent must ask for clarification rather than guess, especially before consequential actions.

### Resuming Paused Intents

When a customer returns to a paused intent:

- Restore its relevant conversation context and structured state.
- Retrieve any necessary updated backend information.
- Revalidate action eligibility and applicable business rules.
- Check pending confirmation expiry.
- Continue from the appropriate point without unnecessarily repeating completed work.

### Independent Lifecycles

Intent status and action execution status must be managed independently.

Pausing an intent does not automatically cancel a running backend operation. Similarly, completing a backend operation does not necessarily mean the overall intent is complete.

The application must preserve execution outcomes and resolve uncertain action states before retrying or reporting success.

### Architecture Principle

The conversation provides continuity, while each intent maintains its own state and associated entities. This allows customers to switch topics naturally without losing context or mixing information between orders.