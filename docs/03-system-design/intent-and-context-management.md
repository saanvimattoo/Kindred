# Intent Understanding and Context Management

## 1. Purpose

This document defines how the AI agent interprets customer requests, identifies relevant entities, manages multiple intents and maintains conversational context.

The objective is to support natural, flexible conversations without requiring customers to follow predefined menus or repeat information unnecessarily.

The agent must understand what the customer wants while ensuring that the application remains responsible for validating information and controlling consequential operations.

## 2. Intent Understanding Approach

The system will use predefined supported capabilities combined with flexible natural-language understanding.

The agent should recognize different natural-language expressions that represent the same underlying intent.

For example:

- "Where's my parcel?"
- "Has my order been shipped?"
- "When am I getting my order?"
- "What's happening with my delivery?"

These should map to the appropriate order-tracking capability.

The customer should not need to know the application's internal intent names or supported tool definitions.

Requests outside the supported capabilities should be handled gracefully. The agent must explain limitations or offer an appropriate alternative rather than inventing unsupported operations.

## 3. Intent, Entity and Context

The system distinguishes three related concepts:

### 3.1 Intent

An intent represents what the customer wants to accomplish.

Examples:

- `TRACK_ORDER`
- `CANCEL_ORDER`
- `CHANGE_DELIVERY_ADDRESS`
- `INITIATE_RETURN`
- `CHECK_REFUND_STATUS`
- `REPORT_MISSING_DELIVERY`

### 3.2 Entities

Entities are the specific objects or pieces of information involved in a request.

Examples:

- Order ID
- Item ID
- Delivery address
- Tracking reference
- Refund reference
- Return reason

### 3.3 Context

Context is information established earlier that helps interpret the latest customer message.

For example, when a customer says "Can you cancel that one?", the agent may use the previously discussed order as a reference.

The LLM interprets intent and likely entity references. The application resolves those references against authenticated customer data and persisted conversation state.

## 4. Multiple Intents

The agent must recognize multiple intents within a single customer message.

Example:

"My order is delayed, and I want to change the delivery address."

The agent should recognize both the tracking enquiry and address-change request.

The application manages the execution sequence.

General prioritization rules:

- Handle useful read-only enquiries first when they provide context for subsequent operations.
- Respect urgency and priorities explicitly expressed by the customer.
- Obtain the required confirmation before consequential actions.
- Ask the customer when the order of operations genuinely matters.

Recognizing multiple intents does not mean executing every requested operation immediately.

## 5. Dynamic Intent Switching

Customers may change their goals during a conversation.

Example:

Customer: "Can you check where my order is?"

Customer: "Actually, I don't want it anymore. Cancel it."

The agent should:

- Recognize the new cancellation intent.
- Update the active conversational focus.
- Preserve the previous tracking result.
- Reuse the identified order when unambiguous.
- Check current cancellation eligibility.
- Avoid unnecessary continuation of the previous workflow.

The system must distinguish between changing an intent and temporarily switching topics.

Previously unresolved intents should remain available for resumption when appropriate.

## 6. Entity Resolution and Ambiguity

The agent may use conversation history and structured state to interpret references such as:

- "That order."
- "The other one."
- "The order I placed last week."
- "Cancel the first one instead."

The resolution process:

1. The LLM identifies the likely entity reference.
2. The application resolves it against known conversation entities and authenticated customer data.
3. If exactly one entity matches, the workflow may proceed.
4. If multiple entities match, the agent asks the customer to clarify.
5. Before a consequential operation, the application verifies the exact target.

Conversation context helps interpret customer language but cannot replace backend ownership checks or transactional safeguards.

## 7. Incomplete Requests and Clarification

Customers may omit information needed to complete a request.

The agent should:

- Reuse information already established in the conversation.
- Retrieve available information from authenticated backend data.
- Ask only for information that is genuinely missing.
- Avoid asking customers to repeat information unnecessarily.
- Never guess missing information when it affects a consequential operation.

Examples:

- "Cancel my order." — Identify the intended order if multiple orders exist.
- "Change my address." — Obtain the new address if it has not been provided.
- "Return this item." — Identify the item and obtain any required return information.

Clarification should be conversational and specific rather than presenting a rigid questionnaire.

## 8. Ambiguity and Confidence Handling

The agent must not automatically convert every customer message into an actionable intent.

Example:

"I don't need that order anymore."

This could indicate cancellation, a return request or simply frustration.

The system should distinguish:

- Clear intent: Proceed with the appropriate workflow.
- Likely intent with missing information: Ask a targeted clarification.
- Genuinely ambiguous intent: Ask the customer to clarify rather than selecting an interpretation.

LLM confidence scores may be useful signals, but must not be the sole basis for consequential decisions.

The application enforces mandatory confirmation, authorization and eligibility checks independently of model confidence.

## 9. Voice Recognition Uncertainty

Voice input introduces an additional source of ambiguity through speech recognition.

The system should account for uncertain transcriptions, particularly when different interpretations could lead to different actions.

If the system cannot reliably distinguish an important instruction, it should ask the customer to repeat or clarify it.

An uncertain transcription must never be treated as sufficient authorization for a consequential operation.

## 10. Two-Layer Context Management

The system maintains two complementary forms of context.

### 10.1 Short-Term Conversational Context

Contains information useful for understanding the current interaction.

Examples:

- Recent conversation messages.
- References to previously mentioned orders or items.
- Current conversational topic.
- Recent clarifications.
- Topic changes and conversational references.

This context helps the LLM interpret natural-language references and maintain conversational continuity.

### 10.2 Persistent Structured Context

Contains important application-managed conversation information.

Examples:

- Identified orders and items.
- Active, paused and unresolved intents.
- Pending confirmations and their expiry.
- Action execution statuses.
- Completed operations.
- Important customer-provided details relevant to the conversation.

This information is maintained independently of the LLM and is authoritative for application workflows.

## 11. Context Selection for LLM Requests

The application should provide the LLM with relevant context for each decision rather than blindly including the entire conversation history.

The context may include:

- Latest customer message.
- Relevant recent messages.
- Relevant structured conversation state.
- Authenticated customer context.
- Relevant order and entity references.
- Available tool definitions and permissions.

Context selection should balance conversational quality, token usage, latency and privacy.

The application must ensure that the context supplied to the LLM is sufficient for the current decision without unnecessarily exposing unrelated customer information.

## 12. Core Design Principles

- Natural-language understanding should not be restricted to predefined customer phrases.
- Supported capabilities must remain explicit and controlled.
- Multiple intents must be supported within one conversation.
- Intent changes must not erase previously established context.
- Ambiguous entity references must be clarified.
- The application, not the LLM, owns authoritative structured state.
- Context should be reused when reliable and relevant.
- Clarification should be minimal but sufficient.
- LLM confidence must never replace authorization or confirmation.
- Voice-recognition uncertainty must be handled safely.
- The LLM should receive only the context necessary for its current task.

## 13. Open Implementation Decisions

The following details remain open for implementation:

- Exact intent and entity schemas.
- Intent extraction and structured-output format.
- Context-window and message-history selection strategy.
- Summarization and conversation-history compression.
- Context relevance and retrieval mechanisms.
- Handling of conflicting or outdated context.
- Evaluation datasets and intent-recognition metrics.
- Voice-specific confidence and clarification thresholds.

These decisions will be refined when the AI orchestration and voice architecture are implemented and evaluated.