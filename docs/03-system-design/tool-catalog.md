# Backend Tool Catalogue and Contracts

## 1. Purpose

This document defines the backend tools available to the AI agent, their responsibilities, access boundaries and execution rules.

The agent uses these tools to retrieve customer/order information, validate requested operations and perform eligible post-purchase actions.

The objective is to give the agent useful capabilities without allowing the LLM unrestricted access to backend systems or transactional operations.

## 2. Tool Architecture

The MVP will use individual, explicitly defined backend tools rather than one generic tool capable of executing arbitrary operations.

Each tool has a narrow responsibility and a defined input/output contract.

Tools are grouped into three categories:

- Read tools: retrieve information.
- Validation tools: determine whether an operation is permitted.
- Action tools: perform an operation or create a support request.

These tools can be implemented as modular components within the same backend. Separate microservices are not required.

## 3. Tool Categories and Initial Catalogue

### 3.1 Read Tools

| Tool | Responsibility |
|---|---|
| `get_customer_orders` | Retrieve orders belonging to the authenticated customer |
| `get_order_details` | Retrieve details of a specific order |
| `get_shipment_status` | Retrieve the latest shipment status |
| `get_tracking_events` | Retrieve shipment tracking history |
| `get_delivery_estimate` | Retrieve the expected delivery date |
| `get_delivery_proof` | Retrieve available proof of delivery |
| `get_refund_status` | Retrieve refund information and status |
| `get_customer_addresses` | Retrieve the customer's saved delivery addresses |

Read tools must independently verify customer ownership and return only information necessary for the requested operation.

### 3.2 Validation Tools

| Tool | Responsibility |
|---|---|
| `check_cancellation_eligibility` | Check whether an order can be cancelled |
| `check_address_change_eligibility` | Check whether its delivery address can be changed |
| `check_address_serviceability` | Check whether a proposed address can be served |
| `check_return_eligibility` | Check whether an item qualifies for a return |

Validation results do not guarantee that an operation will remain eligible until execution. Eligibility must be checked again immediately before a consequential action is performed.

### 3.3 Action Tools

| Tool | Responsibility |
|---|---|
| `cancel_order` | Cancel an eligible order |
| `update_delivery_address` | Update an eligible order's delivery address |
| `initiate_return` | Initiate an eligible return |
| `create_support_ticket` | Create a support request for investigation or human assistance |

The MVP will not provide a direct refund-initiation tool. Refund enquiries and investigations are supported through refund-status retrieval and support-ticket creation.

Exchanges and change-of-mind returns are outside the initial scope.

## 4. Tool Contract

Every tool must have a clearly defined contract containing:

- Purpose and responsibility.
- Required input fields and their validation rules.
- Expected output structure.
- Authentication and authorization requirements.
- Business rules and execution restrictions.
- Possible business and technical failures.
- Whether the operation has side effects.

Exact input and output schemas will be defined during implementation.

## 5. Customer Identity and Authorization

The authenticated backend context is the authoritative source of customer identity.

The LLM must never supply or control the customer ID used for authorization.

For example:

- The LLM may identify an order using an `order_id`.
- The backend obtains the authenticated customer identity from the server-side session.
- The backend independently verifies that the requested order belongs to that customer.

Every read, validation and action tool must enforce appropriate ownership and authorization checks.

The LLM's interpretation of a customer's identity or ownership claims must never replace backend authorization.

## 6. Structured Tool Responses

Tools will return structured data rather than natural-language explanations.

A consistent outer response structure will be used:

```json
{
  "success": true,
  "data": {
    "status": "IN_TRANSIT"
  },
  "error": null
}
```

Failures will use the same outer structure:

```json
{
  "success": false,
  "data": null,
  "error": {
    "code": "TRACKING_SERVICE_UNAVAILABLE",
    "message": "Tracking information is temporarily unavailable",
    "retryable": true
  }
}
```

Individual tools may have different data fields, but the outer response structure should remain consistent.

Business outcomes must be distinguishable from technical failures. For example, an order being ineligible for cancellation is not the same as the cancellation service being unavailable.

The LLM uses structured results to generate contextual, natural-language responses.

## 7. Controlled Action Execution

The LLM may propose an action-tool call, but it cannot execute the operation directly.

The application enforces the following sequence:

1. Check initial eligibility.
2. Explain the proposed operation to the customer.
3. Obtain explicit customer confirmation.
4. Revalidate authorization and eligibility immediately before execution.
5. Execute the backend operation.
6. Verify the actual outcome.
7. Update the action and conversation state.
8. Communicate the verified result to the customer.

The backend remains authoritative for business rules and transactional execution.

## 8. Transaction Safety and Idempotency

Transactional tools must support idempotent execution.

The application generates and manages a unique action ID for each logical transaction.

The backend records the action ID and prevents duplicate execution when the same action is received again.

This is particularly important when:
- The customer repeats a voice request.
- A network timeout occurs.
- The application retries an operation.
- A voice session disconnects and reconnects.

If the outcome of an action is uncertain, the application must retrieve its existing status before attempting another execution.

Action outcomes must distinguish:

- `PENDING`: The operation has not completed.
- `EXECUTING`: The operation is in progress.
- `SUCCEEDED`: Completion has been verified.
- `FAILED`: Failure has been established.
- `UNKNOWN`: The actual outcome is not yet known.

An unknown outcome must not be treated as a confirmed failure.

## 9. Error Handling

Tool failures must be returned in a structured format.

The application and agent must distinguish between:

- Invalid tool requests.
- Authorization failures.
- Business-rule rejections.
- Temporary service failures.
- Timeouts.
- Uncertain transactional outcomes.

Retries must be bounded and appropriate to the type of operation.

Transactional operations must never be blindly retried when their previous outcome is unknown.

## 10. Tool Access Boundaries

- No unrestricted database-access tool will be exposed to the LLM.
- The LLM cannot bypass backend authorization or business rules.
- The LLM cannot directly initiate refunds in the MVP.
- Sensitive actions require explicit customer confirmation.
- The backend independently validates every consequential operation.
- Tool outputs must contain only the information necessary for the task.

## 11. Open Implementation Decisions

The following details remain to be determined during implementation:

- Exact schemas for each tool.
- Backend tool registration and invocation mechanism.
- Database representation of tool executions and action IDs.
- Idempotency-key storage and lifecycle.
- Transaction concurrency and order-version handling.
- Tool-specific timeouts and retry policies.
- Mock data and simulated external service failures.
- Integration with the voice and orchestration layers.

These decisions should be made when their implementation requirements are clearer, rather than prematurely fixing details now.