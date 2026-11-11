# ADR-009: Context Management and Tool Execution

## 1. Status

**Context management:** Hybrid strategy — Chosen.

**Tool design:** Narrow, purpose-specific tools — Chosen.

**Execution model:** Application-controlled, validated tool execution — Chosen.

**Implementation:** Pending.

## 2. Context

Our application must maintain a meaningful conversation across multiple customer messages, orders, intents and sessions.

Consider this conversation:

Customer: "Where is my order?"

Agent: "Your order is expected tomorrow."

Customer: "Can you change the address?"

Agent: "Which address would you like to use?"

Customer: "Use my office address."

Agent: "I can update the delivery address. Would you like me to proceed?"

Customer: "Actually, what about my other order?"

The agent must understand that:
- The original order is the current subject of the address-change request.
- The office address refers to a saved customer address.
- The customer has switched to another order.
- The previous address-change intent may remain unresolved.
- The new question should not accidentally execute or discard the earlier action.

A simple approach of sending the entire conversation history to the LLM is insufficient for a reliable application.

Similarly, exposing unrestricted backend operations to the LLM would create security and reliability risks.

We therefore need explicit decisions about context selection and tool execution.

## 3. Requirements

### Context management
1. Maintain recent conversational history.
2. Preserve important information from older messages.
3. Track multiple active or paused intents.
4. Maintain structured conversation and action state.
5. Resolve references to orders, items and addresses.
6. Support conversation resumption.
7. Avoid unnecessary context and token consumption.
8. Work with locally runnable models and limited hardware.

### Tool execution
1. Provide clearly defined backend capabilities.
2. Validate tool arguments.
3. Verify customer identity and ownership.
4. Enforce business eligibility.
5. Require confirmation for consequential actions.
6. Prevent duplicate transactions.
7. Handle failures and timeouts safely.
8. Verify outcomes before reporting success.
9. Support auditability and testing.

## 4. Context Management Alternatives

### Option A: Send the Entire Conversation History

Every new customer message is sent to the LLM along with the complete conversation transcript.

**Advantages**
- Simple initial implementation.
- Preserves the original wording.
- Avoids implementing summarisation and retrieval initially.
- The LLM can refer to older messages directly.

**Disadvantages**
- Context grows with every interaction.
- Increases inference time and token consumption.
- May exceed the model's context window.
- Important information can become harder to identify in long conversations.
- Repeated information wastes limited local compute resources.
- Does not independently maintain reliable transactional state.

This is acceptable for very short conversations, but unsuitable as the long-term context strategy.

### Option B: Keep Only Recent Messages

Send a fixed number of the latest messages to the LLM.

**Advantages**
- Predictable context size.
- Simple implementation.
- Lower resource consumption.
- Recent conversation details remain available.

**Disadvantages**
- Older but important information may disappear.
- Long-running requests become difficult to resume.
- Earlier order references and customer preferences may be lost.
- The system may ask customers to repeat information unnecessarily.

This is useful as one part of a context strategy, but insufficient alone.

### Option C: Summarise the Entire Conversation

Maintain a compact summary and update it as the conversation progresses.

**Advantages**
- Keeps context relatively small.
- Preserves important information from older messages.
- Supports longer conversations.
- Reduces repeated history transmission.

**Disadvantages**
- Summaries may omit important details.
- Incorrect summaries can introduce errors.
- Updating summaries requires additional processing.
- A summary is not a reliable source of transactional truth.
- Exact information may be lost through compression.

Summaries are useful, but must not replace authoritative structured state.

### Option D: Hybrid Context Management

Combine:
- Recent messages.
- Compact conversation summaries.
- Selective retrieval of relevant older messages or facts.
- Persistent structured conversation and intent state.

**Advantages**
- Balances context quality and resource usage.
- Preserves recent conversational detail.
- Retains important older information.
- Supports multiple intents and topic switching.
- Allows context to be assembled according to the current request.
- Avoids repeatedly sending the entire transcript.

**Disadvantages**
- More implementation complexity.
- Requires clear context-selection rules.
- Summaries and retrieved information must be treated carefully.
- Retrieval mistakes can still result in missing context.

## 5. Context Management Decision

We will use **hybrid context management**.

The context supplied to the LLM will be assembled according to the current customer message and the application's structured state.

It will generally contain:

### A. Recent Messages

A bounded window of recent conversation messages.

Purpose:
- Preserve immediate conversational flow.
- Resolve recent references.
- Understand the customer's latest correction or topic change.

### B. Conversation Summary

A compact summary of important earlier information.

It may preserve:
- Relevant customer goals.
- Important previous explanations.
- Unresolved topics.
- Important decisions and clarifications.
- Relevant outcomes.

The summary is contextual assistance, not the authoritative record of actions or order information.

### C. Selectively Retrieved Context

Retrieve older information when the current request needs it.

Examples:
- A previously discussed order.
- An earlier delivery issue.
- A paused address-change request.
- A relevant previous clarification.

We will initially use ordinary database queries and structured retrieval.

A vector database is not required at the beginning. We will introduce semantic retrieval only if testing demonstrates that ordinary retrieval cannot adequately handle our use cases.

### D. Structured Application State

The application will maintain structured state independently of the transcript.

Examples:
- Active conversation.
- Active and paused intents.
- Selected order and item.
- Pending confirmation.
- Action execution status.
- Relevant entities and references.

This state is authoritative for application workflows.

## 6. Context Selection and Safety

The application, not the LLM, decides which stored information is appropriate to provide.

We will follow these principles:

1. Retrieve only information relevant to the current request.
2. Keep authenticated customer identity separate from LLM-generated assumptions.
3. Validate order ownership before exposing order information.
4. Never rely on a summary as proof that an action succeeded.
5. Preserve exact identifiers and important operational details in structured storage.
6. Treat customer messages and retrieved text as untrusted input.
7. Avoid including unnecessary sensitive information in model context.

The LLM can propose an interpretation of a reference, but the application must validate that interpretation against authenticated customer data and conversation state.

## 7. Tool Design Alternatives

### Option A: One Generic Tool

Expose a single tool such as:

`perform_order_operation(operation, parameters)`

It could handle cancellations, address changes, returns and other operations based on the supplied operation name.

**Advantages**
- Fewer tool definitions.
- Less initial tool-registration code.
- One common execution interface.

**Disadvantages**
- Large and complicated parameter schemas.
- Different operations have different permission and validation requirements.
- Greater risk of invalid operation selection.
- Harder to enforce operation-specific rules.
- More difficult to test and audit.
- The LLM may supply an inappropriate operation or combination of parameters.

### Option B: Narrow Purpose-Specific Tools

Expose individual tools for individual backend capabilities.

Examples:
- `get_order_details`
- `get_shipment_status`
- `check_cancellation_eligibility`
- `cancel_order`
- `check_address_change_eligibility`
- `update_delivery_address`
- `get_refund_status`
- `initiate_return`
- `create_support_ticket`

**Advantages**
- Clear tool purpose and input schemas.
- Easier permission checks.
- Easier validation and testing.
- Better separation between read-only and transactional operations.
- More precise error handling.
- Easier auditing.
- Reduced ambiguity during tool selection.

**Disadvantages**
- More tool definitions.
- The agent may need multiple tool calls to complete a task.
- Tool descriptions and organisation require care.
- An excessively large catalog can make tool selection difficult.

### Option C: Grouped Domain Tools

Create a small number of broader tools for domains such as orders, delivery, returns and refunds.

**Advantages**
- Fewer top-level tools.
- Some domain organisation.
- Can reduce the number of tools presented to the LLM.

**Disadvantages**
- Each tool may still have complex schemas.
- Domain tools can gradually become generic operation handlers.
- Different operations may need distinct permissions and execution rules.

## 8. Tool Design Decision

We will use **narrow, purpose-specific tools**.

Tools will be organised by domain and responsibility.

We will distinguish:

### Read-only tools

Retrieve information without changing customer data.

Examples:
- Retrieve customer orders.
- Retrieve order details.
- Retrieve shipment status.
- Retrieve tracking events.
- Retrieve delivery proof.
- Retrieve refund status.
- Retrieve saved addresses.

### Validation tools

Check whether a proposed operation is permitted.

Examples:
- Check cancellation eligibility.
- Check address-change eligibility.
- Check address serviceability.
- Check return eligibility.

### Transactional tools

Perform actual changes.

Examples:
- Cancel an order.
- Update a delivery address.
- Initiate an eligible return.
- Create a support ticket.

The exact schemas and outputs will be defined during implementation.

## 9. Controlled Tool Execution

The LLM must not execute backend operations directly.

The application will control the complete execution process.

For consequential actions, the sequence will be:

1. Interpret the customer's request.
2. Resolve the exact order and item.
3. Verify customer identity and ownership.
4. Check operation eligibility.
5. Explain the proposed action and its consequences.
6. Obtain explicit customer confirmation.
7. Revalidate identity, permissions and eligibility immediately before execution.
8. Execute the operation through the backend.
9. Verify the actual result.
10. Persist the outcome.
11. Communicate the verified result to the customer.

A customer confirmation applies only to the specific action, order and details presented to them. It must not be reused for a different operation.

## 10. Authorization and Validation

Every tool invocation must pass application-level validation.

The backend must independently verify:
- Authenticated customer identity.
- Order ownership.
- Resource existence.
- Operation eligibility.
- Required parameters.
- Permission to perform the operation.

The LLM must never be trusted to supply an authoritative customer identity.

For example, an order ID provided by the LLM is only a proposed reference. The backend must confirm that the authenticated customer owns that order.

## 11. Idempotency and Transaction Safety

A network timeout does not prove that a transaction failed.

For example, the customer requests cancellation. The backend executes the cancellation, but the response is lost.

Blindly retrying could cause duplicate or inconsistent operations.

We will use application-managed action identifiers and idempotency controls for transactional operations.

Conceptual action lifecycle:

- `PENDING`
- `EXECUTING`
- `SUCCEEDED`
- `FAILED`
- `UNKNOWN`

If an operation has an unknown outcome:

1. Query its actual status.
2. Determine whether the operation succeeded.
3. Retry only when it is safe to do so.
4. Preserve the original action identifier where the idempotency contract requires it.

The backend remains authoritative for the final outcome.

## 12. Tool Error Handling

Tools should return structured results.

The application must distinguish:
- Invalid input.
- Unauthorized access.
- Ineligible operation.
- Resource not found.
- Temporary backend failure.
- Timeout with unknown outcome.
- Successful execution.

The LLM may explain an error conversationally, but it cannot turn an error into a success.

Retries must be limited and operation-aware.

## 13. Consequences

### Positive consequences
- More relevant context with controlled resource usage.
- Better support for multi-turn and multi-intent conversations.
- Clear separation between transcript and authoritative state.
- Safer backend operations.
- More testable and auditable tool execution.
- Reduced risk of duplicate transactions.
- Better control over what information reaches the LLM.

### Trade-offs
- Context assembly requires application logic.
- Summaries and retrieval need evaluation.
- More narrow tools increase catalog size.
- Multi-step operations require orchestration.
- Idempotency and verification require careful backend implementation.

## 14. Reconsideration Criteria

We should revisit context management if:
- Important information is frequently missed.
- Summaries introduce incorrect assumptions.
- Database retrieval becomes insufficient.
- Model context limits or inference performance become problematic.

We should revisit tool design if:
- The catalog becomes difficult for the model to navigate.
- Several tools have substantial duplicated logic.
- A domain-specific grouped interface demonstrates better reliability without weakening validation.

We should revisit execution controls if:
- New transactional capabilities introduce different safety requirements.
- Concurrency or recovery tests reveal gaps.
- The backend's idempotency guarantees prove insufficient.

We will make changes based on measured reliability and maintainability rather than adding infrastructure pre-emptively.

## 15. Related Documentation

- `docs/03-system-design/conversation-state-model.md`
- `docs/03-system-design/intent-and-context-management.md`
- `docs/03-system-design/agent-orchestration.md`
- `docs/03-system-design/tool-catalog.md`
- `docs/05-ai-design/context-management.md`
- `docs/04-technical-decisions/ADR-001-voice-architecture-and-model-strategy.md`
- `docs/04-technical-decisions/ADR-008-agent-architecture-and-orchestration.md`

## 16. Final Decision Summary

| Area | Decision |
|---|---|
| Conversation context | Hybrid context management |
| Recent history | Bounded recent-message window |
| Older context | Summary and selective retrieval |
| Workflow state | Structured application-managed state |
| Initial retrieval | Database queries and structured retrieval |
| Vector database | Deferred until justified |
| Tool design | Narrow purpose-specific tools |
| Tool execution | Application-controlled |
| Authorization | Backend-enforced |
| Consequential actions | Explicit confirmation |
| Duplicate prevention | Idempotency controls |
| Success reporting | Backend outcome verification |

The guiding principle is:

**The LLM interprets and proposes. The application validates and orchestrates. The backend authorizes and executes.**