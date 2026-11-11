# Context Management and Conversation History

## 1. Purpose

This document defines how the AI agent maintains, selects and retrieves conversational context across multiple messages and potentially long-running conversations.

The objective is to preserve conversational continuity while controlling LLM token usage, response latency, memory requirements and computational costs.

The system must support natural multi-turn conversations without repeatedly sending the entire conversation history to the LLM.

## 2. Context Management Architecture

The system will use a hybrid context-management approach combining:

1. Recent conversation messages.
2. Compact conversation summaries.
3. Selective retrieval of relevant historical information.
4. Persistent structured conversation state.

These components serve different purposes and must work together.

## 3. Recent Conversation Window

The application maintains a limited window of recent conversation messages.

Recent messages help the LLM understand:

- The current topic.
- Immediate conversational references.
- Recent clarifications.
- Changes in customer intent.
- The context of the latest request.

Only a relevant subset of recent messages should be included in each LLM request.

The size of the window will be determined through implementation and evaluation rather than fixed prematurely.

## 4. Conversation Summarization

Older conversation history may be summarized periodically to preserve important context without repeatedly sending every historical message.

Summaries may contain:

- Previously discussed orders and items.
- Important customer-provided details relevant to the conversation.
- Earlier topics and unresolved requests.
- Relevant clarifications.
- Important outcomes and decisions.

Summaries must be updated when meaningful conversation events occur.

The system should avoid unnecessary summarization calls because they consume additional model resources.

A summary is a convenience for conversational understanding, not an authoritative record.

Transactional information and operational state must always be retrieved from structured application records or backend systems.

## 5. Selective Historical Retrieval

The application should retrieve older information when it is relevant to the current request.

For example, if a customer refers to an order discussed earlier, the system should be able to retrieve the relevant order reference or conversation context.

Retrieval should be targeted rather than automatically loading the entire historical conversation.

The initial implementation should prioritize database queries and structured retrieval.

A dedicated vector database or embedding-based retrieval system is not required unless evaluation demonstrates a genuine need.

## 6. Persistent Structured Context

Important operational information is maintained independently of conversational summaries.

This includes:

- Identified orders and items.
- Active and paused intents.
- Intent lifecycle status.
- Pending confirmations and expiry.
- Action execution status.
- Completed operations.
- Relevant entity references.
- Conversation and session relationships.

Structured state is managed by the application and remains authoritative.

The LLM may propose state updates, but the application validates and persists them.

## 7. Context Assembly for LLM Requests

Before each LLM request, the application constructs a context containing only the information necessary for the current decision.

This may include:

- Latest customer message.
- Relevant recent conversation messages.
- Compact conversation summary.
- Relevant structured conversation state.
- Authenticated customer context.
- Relevant order and entity information.
- Available tool definitions and permissions.

The application must avoid unnecessarily exposing unrelated historical or customer information.

## 8. Zero-Cost Resource Constraints

The initial MVP must be developed, tested and demonstrated without paid API subscriptions or infrastructure.

This constraint influences context-management decisions.

The system should:

- Minimize unnecessary LLM calls.
- Avoid repeatedly transmitting full conversation history.
- Use compact context representations.
- Summarize older history selectively.
- Prefer structured database retrieval over expensive retrieval infrastructure.
- Avoid unnecessary embeddings and vector-database operations.
- Limit response length where appropriate.
- Monitor token consumption and local resource usage.
- Support configurable context and execution limits.

The initial implementation will favour locally runnable, open-source models and tools where practical.

## 9. Context and Memory Failure Handling

The system must account for incomplete, outdated or conflicting context.

Examples:

- A conversation summary references an old delivery estimate.
- A customer changes an address after an earlier discussion.
- A pending confirmation has expired.
- A historical order reference is ambiguous.

The application must retrieve current backend information before making consequential decisions.

When information conflicts, authoritative application and backend records take precedence over conversational summaries or LLM interpretations.

Missing or ambiguous context should result in clarification rather than guessing.

## 10. Initial Implementation Strategy

The initial implementation will use:

- A bounded recent-message window.
- Application-managed structured conversation state.
- Compact summaries of older conversation history when necessary.
- Targeted database retrieval for relevant historical information.

We will avoid introducing a dedicated vector database or complex memory infrastructure at the beginning.

More advanced retrieval strategies can be evaluated later if the initial approach demonstrates limitations.

## 11. Evaluation Criteria

Context-management quality should be evaluated using:

- Correct interpretation of references to earlier messages.
- Ability to resume paused intents.
- Correct identification of previously discussed orders.
- Resistance to confusing multiple orders or conversations.
- Handling of outdated and conflicting context.
- Token consumption per interaction.
- LLM call count per interaction.
- Response latency.
- Memory and CPU usage during local execution.

The objective is to find a practical balance between conversational quality and resource consumption.

## 12. Open Implementation Decisions

The following details remain open:

- Recent-message window size.
- Conversation-summary format.
- Summary generation and update frequency.
- Context relevance-selection strategy.
- Historical retrieval mechanism.
- Token-budget allocation.
- Local model context-window requirements.
- Context-management performance thresholds.

These will be determined through implementation and experiments using the available hardware and zero-cost tools.