# Customer Problem Discovery and Proposed Solutions

**Project:** Voice-First E-commerce Conversational AI Support Agent  
**Stage:** Initial Product Discovery  
**Status:** Preliminary findings and proposed solutions

## 1. Problem Overview

Existing e-commerce customer support systems often make it difficult for customers to resolve post-purchase issues. Customers may struggle to explain their problems to chatbots, receive irrelevant responses, or be forced to contact human support for even routine requests.

There is an opportunity to build a conversational AI agent that understands customers naturally, maintains context, retrieves real order information, and securely resolves eligible issues.

## 2. Identified Customer Problems and Proposed Solutions

### 2.1 Poor Natural-Language Understanding

**Problem:** Existing chatbots struggle with informal, incomplete, or context-dependent requests.

**Proposed solution:** Understand natural-language requests, identify customer intent, and ask relevant clarifying questions when information is missing.

### 2.2 Restricted Conversational Experience

**Problem:** Customers are forced into rigid menus and predefined options.

**Proposed solution:** Support open-ended conversations, follow-up questions, and changes in topic without forcing customers to restart.

### 2.3 Lack of Conversation Continuity

**Problem:** Customers repeatedly provide information they have already shared.

**Proposed solution:** Maintain relevant conversational context, including the order and issue being discussed, and reuse previously supplied information where appropriate.

### 2.4 Failure to Understand Customer Context and Urgency

**Problem:** Support systems often fail to understand why an issue matters to a customer.

**Proposed solution:** Recognize contextual details, ask appropriate follow-up questions, and explore available alternatives based on actual business rules.

### 2.5 Inability to Directly Resolve Issues

**Problem:** Chatbots often provide information but cannot actually perform customer-requested actions.

**Proposed solution:** Integrate with backend services to retrieve order and shipment information and execute eligible operations through controlled APIs.

### 2.6 Lack of Operational Awareness

**Problem:** Chatbots may not know whether an order is eligible for cancellation, address modification, or another action.

**Proposed solution:** Check real order status and backend business rules before explaining available options or attempting an action.

### 2.7 Unclear Resolution and Confirmation

**Problem:** Customers may not know whether a requested action was successfully completed, is pending, or has failed.

**Proposed solution:** Verify backend results and communicate the actual outcome, including relevant next steps.

### 2.8 Excessive Human-Agent Dependency

**Problem:** Routine requests frequently require human support, even when they could be handled automatically.

**Proposed solution:** Automate eligible routine cases and escalate complicated, sensitive, or unsupported cases while preserving the conversation context for the human agent.

### 2.9 Fragmented and Slow Support

**Problem:** Customers may have to switch between chat, email, and other channels, repeating their issue each time.

**Proposed solution:** Provide a unified conversational experience that maintains relevant interaction history and communicates updates.

### 2.10 Reactive Rather Than Proactive Support

**Problem:** Customers may discover delivery delays or shipment exceptions only after checking their order themselves.

**Proposed solution:** Eventually identify shipment exceptions and proactively notify customers when appropriate, offering relevant assistance.

## 3. Technical Challenges and Reliability Requirements

The proposed system must account for:

- Authentication and customer identity verification.
- Authorization to ensure customers can access and modify only their own orders.
- Ambiguous requests and customers with multiple orders.
- Duplicate transaction prevention.
- Backend API failures and timeouts.
- Preventing fabricated order information and false action confirmations.
- Speech recognition errors and interruptions.
- Maintaining relevant conversation state.
- Escalating to human support without losing context.

## 4. Initial Product Capabilities

The following are candidate capabilities, not yet finalized MVP requirements:

- Natural-language conversation.
- Multi-turn conversations with context retention.
- Order tracking and delivery enquiries.
- Delivery delay assistance.
- Eligible order cancellations and address modifications.
- Refund and return enquiries.
- Secure backend tool execution.
- Voice interaction.
- Handling interruptions and topic changes.
- Human-agent escalation.
- Proactive shipment support.

## 5. Product Direction

The product will be a voice-first conversational AI support agent for e-commerce post-purchase assistance.

The conversation should be the primary interface, while successful resolution should be the outcome.

Text interaction will also be available for testing and accessibility.

AI will handle language understanding, conversational context, and selecting appropriate actions. Deterministic backend services will enforce business rules, authorization, validation, and transaction execution.

## 6. Future Business Analytics

A separate business dashboard will be considered after the core agent is functional.

However, the backend should capture relevant events from the beginning, such as:

- Customer requests.
- Successfully completed actions.
- Failed actions.
- Human escalations.
- Common customer issues.
- Recurring delivery problems.

This will make future analytics possible without requiring major changes to the core system.

## 7. Validation Still Required

Further discovery is needed to establish:

- Which customer problems occur most frequently?
- Which problems are suitable for automation?
- Which actions require human approval or intervention?
- What should the voice experience feel like?
- How will we measure successful resolution?
- Which capabilities belong in the initial MVP?

## 8. Guiding Product Principle

**Conversation should be the interface. Resolution should be the outcome.**

The objective is not simply to build another chatbot that answers questions. It is to build a reliable agent that understands customers, uses real system information, takes appropriate actions, verifies outcomes, and knows when to involve a human.

## 9. Customer Journey: Delayed Order and Human Escalation

### Scenario

A customer has an order that has not arrived and needs it before travelling the following day.

### Expected Interaction

1. The customer explains the issue naturally.
2. The agent asks for the order ID if it has not already been provided.
3. The agent verifies the customer's identity before accessing private order information.
4. The agent retrieves the latest order and shipment information.
5. The agent communicates:
   - Current order status.
   - Latest tracking update.
   - Original and updated estimated delivery dates, when available.
   - Delay reason, if provided by the backend.
6. The agent remembers the customer's travel constraint and considers it when suggesting available options.
7. If the customer asks about alternatives, such as changing the delivery address, the agent checks actual backend eligibility before offering or executing the action.
8. If the issue remains unresolved, the customer can request human support.
9. Before initiating the handoff, the agent asks whether there is anything else it can help with.
10. If the customer has no further requests, the agent initiates the handoff. This additional question must never become a barrier to human support.

### Human Handoff Context

The agent should pass the following information to the human support executive:

- Order ID.
- Current order status.
- Latest shipment update.
- Customer's problem.
- Customer's urgency and relevant circumstances.
- Actions already attempted and their outcomes.
- Conversation summary.
- Reason for escalation.

### Expected Outcome

The customer receives accurate shipment information, understands available options, and can reach a human executive without repeating the entire conversation.

### Design Principle

Human escalation is a continuation of the support experience, not a restart of it.

## 10. Customer Journey: Order Cancellation

### Scenario

A customer wants to cancel an order they placed recently.

### Expected Interaction

1. The customer requests cancellation in natural language.
2. The agent asks for the order ID if it has not already been provided.
3. The agent verifies the customer's identity before accessing private order information.
4. The agent retrieves the order details and checks cancellation eligibility using backend business rules.
5. If multiple orders could match the request, the agent asks the customer to identify the correct one.
6. If cancellation is unavailable, the agent explains why and offers alternatives if available.
7. If cancellation is allowed, the agent presents the order ID and item details.
8. The agent asks the customer for explicit confirmation before proceeding.
9. If the customer confirms, the agent submits the cancellation request through the backend.
10. The agent retrieves the updated order status to verify whether cancellation succeeded.
11. The agent communicates the actual result to the customer.
12. If the customer changes their mind before execution, the cancellation must not proceed.

### Important Reliability Requirements

- Never assume which order the customer wants cancelled.
- Never execute a cancellation without explicit customer confirmation.
- Never assume an order is eligible for cancellation.
- Prevent duplicate cancellation requests.
- Never claim cancellation succeeded without verifying the backend result.
- Clearly distinguish between a cancellation request being submitted and cancellation being successfully completed.

### Expected Outcome

The customer can safely cancel an eligible order through natural conversation, with clear confirmation and verified results.

### Design Principle

Consequential actions must be deliberate, authorized, and verified. The AI should understand the request, but the backend must enforce whether the action is allowed.

## 11. Customer Journey: Delivery Address Change

### Scenario

A customer wants to change the delivery address of an existing order.

### Expected Interaction

1. The customer requests an address change naturally.
2. The agent asks for the order ID if it has not already been provided.
3. The agent verifies the customer's identity.
4. The agent retrieves the order details and checks whether an address change is still allowed.
5. If the change is unavailable, the agent explains why and offers alternatives if available.
6. If the change is allowed, the agent retrieves the customer's saved addresses.
7. The agent offers available saved addresses, such as Home, Office, or Other.
8. The customer can select a saved address or provide a new address.
9. The agent reads out or displays the complete selected address for confirmation.
10. The agent validates that the address is serviceable and that the order is still eligible for modification.
11. The agent asks for explicit confirmation before submitting the change.
12. The agent sends the update request to the backend.
13. The agent verifies that the delivery address was successfully updated.
14. The agent communicates the actual result to the customer.

### Important Reliability Requirements

- Only retrieve saved addresses belonging to the authenticated customer.
- Never assume which saved address the customer intends to use.
- Allow customers to provide a new address if they don't want to use a saved one.
- Validate address details and serviceability.
- Recheck order eligibility before executing the update.
- Require explicit customer confirmation.
- Prevent duplicate address-update requests.
- Never claim an address was updated without verifying the backend result.

### Expected Outcome

The customer can change an eligible order's delivery address through natural conversation, preferably by selecting a saved address, without having to repeat or manually enter unnecessary information.

### Design Principle

Make routine actions convenient while ensuring that important changes are always verified and authorized.

## 12. Customer Journey: Order Marked as Delivered but Not Received

### Scenario

A customer reports that their order is marked as delivered, but they have not received the package.

### Expected Interaction

1. The customer reports that their order has not arrived despite being marked as delivered.
2. The agent asks for the order ID if it has not already been provided.
3. The agent verifies the customer's identity.
4. The agent retrieves the latest delivery information.
5. The agent communicates the delivery status and timestamp, if available.
6. The agent asks whether a family member, neighbour, or security/reception desk might have received the package.
7. If someone has received it, the agent confirms whether the issue is resolved.
8. If nobody has received it, the agent investigates further using available delivery information.
9. The agent checks available proof of delivery, such as delivery photographs, recipient details, or delivery location, where supported.
10. The agent checks whether a missing-delivery complaint or investigation already exists.
11. If the issue remains unresolved, the agent offers to raise a missing-delivery complaint or connect the customer to human support.
12. The agent explains what submitting the complaint involves and asks for the customer's permission.
13. If the customer agrees, the agent submits the complaint through the backend.
14. The agent verifies successful submission and communicates the complaint reference number and expected update timeline, if available.
15. If the customer declines, the agent respects their decision and offers other available support options.

### Important Reliability Requirements

- Never assume that the customer has received the package simply because tracking says delivered.
- Never accuse the customer or assume the package was stolen.
- Never fabricate proof of delivery or recipient information.
- Avoid repeatedly asking the customer to check the same locations.
- Check for existing complaints to avoid duplicate submissions.
- Obtain customer permission before raising a complaint.
- Never promise a refund or replacement without checking eligibility.
- Preserve relevant order and conversation details during human escalation.
- Confirm complaint submission using the actual backend response.

### Expected Outcome

The customer receives assistance investigating a potentially missing delivery and can raise a complaint without having to navigate a lengthy support process.

### Design Principle

A delivery status is evidence of a recorded event, not absolute proof that the customer received their package.

## 13. Customer Journey: Repeated Delivery Delays

### Scenario

A customer reports that their delivery date has been changed multiple times and wants to understand why their order has not arrived.

### Expected Interaction

1. The customer describes the repeated delivery delays.
2. The agent asks for the order ID if it has not already been provided.
3. The agent verifies the customer's identity.
4. The agent retrieves the latest shipment status and tracking history.
5. The agent checks previous and current estimated delivery dates.
6. The agent retrieves the delay reason, if available.
7. The agent explains the delay and provides the latest estimated delivery date.
8. If the shipment has experienced repeated delays, the agent proactively offers to raise an escalation with the delivery team.
9. If the customer agrees, the agent submits the escalation through the backend.
10. The agent verifies successful submission and communicates the reference number and expected update timeline, if available.
11. If the customer declines, the agent respects the decision and offers other available assistance.

### Important Reliability Requirements

- Use actual shipment tracking information and history.
- Never invent a reason for a delay.
- Clearly distinguish between previous and current estimated delivery dates.
- Do not present an estimated delivery date as a guarantee.
- Offer escalation proactively when repeated delays are detected.
- Obtain customer permission before submitting an escalation.
- Never promise that escalation will speed up delivery.
- Verify successful submission before confirming that an escalation was raised.

### Expected Outcome

The customer understands why their delivery is delayed, receives the latest available delivery estimate, and can easily request further assistance.

### Design Principle

Don't just report a delay. Help the customer understand it and take the next appropriate step.

## 14. Customer Journey: Product Returns

### Scenario

A customer wants to return an item because they received the wrong product or the product is defective or damaged.

### MVP Return Policy

The MVP will support returns only for:

- Wrong item received, including an incorrect product, size, colour, or variant.
- Defective or damaged products.

The MVP will not support:

- Change-of-mind returns.
- Returns because the customer no longer wants the product.
- Exchanges or replacement requests.

These capabilities may be considered in future iterations.

### Expected Interaction

1. The customer requests a product return naturally.
2. The agent asks for the order ID if it has not already been provided.
3. The agent verifies the customer's identity.
4. The agent retrieves the order details and identifies the item the customer wants to return.
5. If the order contains multiple products, the agent allows the customer to select the individual item.
6. The agent checks the item's return eligibility and applicable return window using backend business rules.
7. The agent asks the customer for the return reason.
8. The agent determines whether the reason falls within the supported MVP return categories.
9. If the request is ineligible or unsupported, the agent explains why and offers available alternatives or human support.
10. If eligible, the agent explains the return process and relevant next steps.
11. The agent asks for explicit confirmation before submitting the return request.
12. The agent submits the return request through the backend.
13. The agent verifies successful submission and communicates the return reference number and next steps, if available.

### Important Reliability Requirements

- Support returns for individual order items rather than requiring an entire order to be returned.
- Validate return eligibility and return windows through backend business rules.
- Do not assume that every product or return reason is eligible.
- Clearly distinguish wrong-item returns from defective or damaged-item returns.
- Do not accept unsupported change-of-mind returns in the MVP.
- Require customer confirmation before submitting a return request.
- Prevent duplicate return requests for the same item.
- Verify successful submission before confirming the return request.
- Do not promise a refund or replacement unless the backend confirms the applicable outcome.

### Expected Outcome

Customers can request returns for eligible wrong or defective products through natural conversation without navigating a complicated support process.

### Design Principle

Keep the return experience simple for customers while enforcing clear and consistent eligibility rules.

## 15. Future Customer Journey: Policy-Based Product Exchanges

### Objective

Allow customers to request product exchanges through natural conversation, with eligibility determined by the applicable e-commerce exchange policy rather than by the customer's stated reason alone.

### Proposed Customer Journey

1. The customer requests an exchange and explains the reason (e.g., incorrect size, defective product, or incorrect variant).
2. The agent identifies the relevant order and individual product.
3. The agent retrieves the applicable exchange policy for that product.
4. The backend validates whether the product and stated reason qualify for an exchange.
5. If eligible, the agent checks replacement availability, such as the requested size or variant.
6. The agent explains the available options and any relevant conditions.
7. The customer explicitly confirms the exchange request.
8. The backend submits the exchange request and the agent verifies the actual result.
9. The agent communicates the request status and relevant next steps.

### Eligibility and Decision-Making

- The customer's reason helps the agent understand the request.
- The applicable exchange policy determines whether the request is permitted.
- Eligibility may vary by product, category, reason, and exchange window.
- Replacement availability must be checked before promising an exchange.
- The backend, not the language model, must enforce policy and eligibility rules.

### Reliability Requirements

- Do not assume every product or reason qualifies for an exchange.
- Do not promise a replacement size or variant without checking availability.
- Do not submit an exchange without explicit customer confirmation.
- Prevent duplicate exchange requests.
- Verify the backend result before communicating success.
- Explain when an exchange is not permitted and provide eligible alternatives where available.

### Scope Decision

**Not included in the initial MVP.**

The initial MVP will focus on returns for wrong or defective items. Policy-based exchanges will be considered for a later phase, potentially including size and variant exchanges where the applicable policy permits them.

The design should allow exchange policies and eligibility rules to be introduced without relying on hardcoded decisions made by the AI agent.

## 16. Customer Journey: Refund Status and Delayed Refund Enquiries

### Objective

Allow customers to check the status of refunds for returned or cancelled items, understand expected timelines, and request an investigation when a refund is delayed or unsuccessful.

### Proposed Customer Journey

1. The customer asks about a pending refund.
2. The agent identifies the relevant order or return request.
3. The agent verifies the customer's identity before accessing order and refund information.
4. The backend retrieves the latest refund information, including:
   - Refund status.
   - Refund amount, where available.
   - Refund initiation date, if initiated.
   - Original payment method or refund destination.
   - Expected processing timeline, if available.
5. The agent explains the current status in natural language.

### Handling Different Refund Statuses

- **Not yet initiated:** Explain that the refund has not been initiated and retrieve the relevant return or cancellation status.
- **Processing:** Explain that the refund is being processed and communicate the expected timeline if available.
- **Completed:** Confirm that the refund has been marked successful by the backend and share the available transaction details.
- **Failed or unsuccessful:** Explain the status and offer an investigation or escalation.
- **Delayed beyond the expected timeline:** Explain the delay, offer to raise an investigation, and ask for the customer's permission before proceeding.

### Investigation and Escalation

If the refund is delayed beyond the expected timeline or has failed:

1. The agent identifies the refund issue.
2. It checks whether an existing investigation or support request is already open.
3. It explains the situation and offers to raise an investigation.
4. It obtains the customer's confirmation.
5. The backend submits the investigation or escalation request.
6. The agent verifies submission and communicates the reference number and next steps.

The escalation should include the order ID, return or cancellation reference, refund status, relevant dates, and conversation summary.

### Reliability Requirements

- Never claim a refund has been credited based only on an initiated or processing status.
- Do not invent refund timelines or transaction details.
- Distinguish between refund initiation, processing, and successful completion.
- Use backend information as the source of truth.
- Check for existing investigations to avoid duplicate requests.
- Obtain customer permission before raising an investigation.
- Verify the result before confirming that an investigation has been submitted.
- Do not promise a specific resolution date unless the backend provides one.

### Scope Decision

**Included in the planned product capabilities.**

The initial implementation should support retrieving and explaining refund statuses, communicating available timelines, and raising an investigation when a refund is delayed or unsuccessful.

Complex refund calculations, fee disputes, and complicated partial-refund scenarios are outside the initial scope.

## 17. Customer Journey: Human Handoff and Escalation

### Objective

Allow customers to reach a human support executive whenever they request one or when the AI agent cannot safely or reliably resolve an issue.

The handoff should preserve the conversation context so customers do not have to repeat information.

### When Should Handoff Happen?

The agent should offer or initiate human escalation when:

- The customer explicitly requests a human executive.
- The issue is outside the agent's supported capabilities.
- The backend cannot complete an action after appropriate retries.
- The customer has a complex or exceptional issue requiring human judgment.
- A refund, delivery, cancellation, or other investigation requires human intervention.
- The agent cannot confidently understand or resolve the customer's request.

### Proposed Customer Journey

1. The customer requests a human executive, or the agent identifies that escalation is necessary.
2. The agent acknowledges the request and explains the next step.
3. The system checks whether a human executive is available.
4. If an executive is available:
   - The agent initiates a transfer.
   - The conversation context is shared with the executive.
   - The customer is connected without having to repeat the issue.
5. If no executive is available:
   - The agent offers to create a support ticket.
   - The customer confirms the request.
   - The backend creates the ticket.
   - The agent verifies submission and shares the reference number and expected response time, if available.

### Information Shared During Handoff

The human executive should receive:

- Customer and relevant order identifiers.
- The customer's original issue and intent.
- Relevant order and shipment information.
- Important context and urgency communicated by the customer.
- Actions already attempted by the agent.
- Results of those actions.
- Existing complaint or investigation references.
- A concise conversation summary.
- The reason for escalation.

Only information necessary to resolve the issue should be shared.

### Customer Experience Requirements

- Customers must be able to request a human at any point.
- The agent must not force customers through unnecessary troubleshooting before transferring them.
- Handoff should not require customers to repeat information already provided.
- If a human is unavailable, the agent should communicate the alternative clearly.
- Creating a support ticket must require customer confirmation.
- The agent should communicate the actual handoff or ticket status rather than assuming it succeeded.

### Reliability Requirements

- Preserve relevant conversation context during handoff.
- Avoid creating duplicate support tickets.
- Verify successful ticket creation or transfer.
- Do not invent executive availability or response times.
- Handle transfer failures gracefully.
- Protect customer and order information through appropriate access controls.

### Scope Decision

**Included in the planned product capabilities.**

The initial implementation can support ticket creation and context-rich escalation. Direct transfer to a live human executive can be introduced when an appropriate