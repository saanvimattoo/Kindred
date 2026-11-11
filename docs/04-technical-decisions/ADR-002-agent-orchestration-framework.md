# ADR-002: Agent Orchestration Framework

## 1. Status

**Decision:** LangGraph is the selected primary agent orchestration framework.

**LangChain:** Use selectively where its components provide genuine value.

**Implementation:** Pending.

The framework choice is established as our project direction. Specific integrations and implementation details will be validated during development.

## 2. Context

The application requires an AI agent that can understand natural-language customer requests, maintain conversational context, select appropriate backend tools, and manage multi-step workflows.

Unlike a simple chatbot, the agent must support:

- Multiple intents in one conversation.
- Dynamic topic switching and resumption.
- Tool selection and execution.
- Clarification when information is ambiguous.
- Explicit customer confirmation before consequential actions.
- Interrupted and resumable workflows.
- Persistent conversation and workflow state.
- Error handling and recovery.

For example, a customer might ask to check an order's delivery status, then request an address change, and later return to the original delivery enquiry.

The orchestration layer must manage these interactions without losing important context or executing unsafe actions.

The project also aims to provide practical experience with technologies relevant to modern AI engineering roles.

## 3. Requirements

The orchestration framework should support:

1. Stateful, multi-step agent workflows.
2. Conditional routing based on model and application decisions.
3. Integration with individual backend tools.
4. Persistent workflow state and checkpointing.
5. Interruptions and resumable execution.
6. Human approval before consequential actions.
7. Error handling and controlled retries.
8. Integration with locally runnable LLMs.
9. Local, zero-cost development.
10. Maintainable and testable application code.

The framework must not own security-sensitive business rules or transactional execution.

## 4. Alternatives Considered

### Option A: Custom Python Orchestration

Build the orchestration engine ourselves using Python.

We would implement:
- Workflow state management.
- Tool selection and invocation.
- Conditional routing.
- Retry and timeout handling.
- Workflow interruption.
- Persistence and recovery.
- Human confirmation steps.

**Advantages**
- Complete control over the implementation.
- No dependency on an agent orchestration framework.
- Opportunity to understand the underlying mechanics deeply.
- Minimal framework abstraction.

**Disadvantages**
- Significant implementation effort.
- We would need to build and maintain workflow infrastructure ourselves.
- Persistence, checkpointing and interruption handling would require additional engineering.
- More opportunity for orchestration bugs.
- Less direct practical exposure to an established agent framework.

Custom orchestration is a reasonable option for simple workflows, but our application has enough stateful behaviour that rebuilding these capabilities would add unnecessary complexity.

### Option B: LangGraph

Use LangGraph to represent the agent as a stateful workflow.

Its core concepts include:
- Nodes representing individual processing steps.
- Edges connecting workflow steps.
- Conditional routing.
- Shared workflow state.
- Checkpointing and persistence.
- Interruptions and resumable execution.
- Human-in-the-loop workflows.

**Advantages**
- Direct fit for multi-step agent workflows.
- Explicit workflow structure.
- Supports conditional execution and cycles.
- Provides checkpointing and persistence capabilities.
- Supports interruption and human approval patterns.
- Integrates with the LangChain ecosystem.
- Provides practical experience with an established agent orchestration framework.

**Disadvantages**
- Introduces framework-specific concepts and abstractions.
- Requires learning its execution and state-management model.
- Poorly designed graphs can become difficult to maintain.
- Framework persistence does not replace application-level database design.
- Local execution of the framework does not automatically make the LLM inference free.

### Option C: Other Agent Frameworks

Frameworks such as CrewAI and Microsoft AutoGen could also be considered.

They provide different abstractions for coordinating agents and their tasks.

However, our initial application does not require multiple autonomous agents.

Its primary requirement is a single, stateful agent coordinating customer conversations and backend tools.

Introducing a multi-agent framework would add complexity without an established need.

We may revisit other frameworks if the product requirements change substantially.

## 5. Comparison

| Criterion | Custom orchestration | LangGraph | Other agent frameworks |
|---|---|---|---|
| Workflow control | Fully custom | Explicit graph | Framework-dependent |
| Stateful workflows | Must implement | Built-in concepts | Framework-dependent |
| Checkpointing | Must implement | Supported | Framework-dependent |
| Human approval | Must implement | Supported patterns | Framework-dependent |
| Development effort | Higher | Moderate | Varies |
| Framework dependency | None | LangGraph | Framework-specific |
| Practical ecosystem experience | Custom implementation | LangGraph experience | Depends on framework |
| Fit for our initial project | Possible | Strong | Less direct |

## 6. Decision

LangGraph will be our primary agent orchestration framework.

We will implement a single-agent architecture with a stateful LangGraph workflow.

The workflow will coordinate:
- Customer request interpretation.
- Intent and entity resolution.
- Context retrieval.
- Tool selection.
- Tool execution through validated application interfaces.
- Clarification and confirmation.
- Error handling.
- Conversation state updates.
- Workflow interruption and resumption.

We will learn the underlying concepts rather than treating LangGraph as a black box.

We will not build a separate custom orchestration engine first and rewrite it later.

## 7. LangChain Usage Strategy

We will use LangChain selectively rather than adopting every part of its ecosystem.

Potential uses include:
- Model integrations.
- Prompt templates.
- Tool interfaces and related utilities.
- Structured model output.
- Other components where they simplify implementation without obscuring behaviour.

LangGraph will remain the primary workflow orchestration layer.

We will avoid introducing LangChain abstractions when ordinary Python code is clearer and more appropriate.

## 8. Application and Framework Responsibilities

LangGraph must not become the owner of application security or business transactions.

### LangGraph / Agent Responsibilities
- Interpret customer requests.
- Maintain workflow state.
- Decide which permitted tool should be requested.
- Coordinate multi-step workflows.
- Route between clarification, execution and response steps.
- Resume eligible interrupted workflows.

### Application Responsibilities
- Validate model output.
- Manage authenticated customer context.
- Enforce permissions and authorization.
- Validate order ownership.
- Enforce action eligibility.
- Require explicit confirmation.
- Generate and manage idempotency identifiers.
- Apply execution limits.
- Persist authoritative business state.

### Backend Responsibilities
- Execute database operations.
- Enforce business rules.
- Perform transactional updates.
- Verify actual action outcomes.
- Maintain audit records.

The LLM proposes decisions. The application validates and orchestrates them. The backend enforces rules and executes operations.

## 9. Persistence and Recovery

LangGraph checkpointing will be evaluated for saving and restoring workflow state.

We will investigate PostgreSQL-backed checkpoint persistence so workflow state can survive application restarts and eligible interruptions.

However:

- LangGraph checkpoints are not a replacement for our application database.
- Customer, order, action and conversation records remain application-owned.
- The application must validate restored state before resuming consequential actions.
- A restored confirmation must not bypass its expiry or authorization checks.
- An uncertain transaction outcome must be verified before retrying.

## 10. Resource and Cost Considerations

LangGraph is open source and can run locally.

However, the framework itself is not the only resource consideration.

We must separately account for:
- LLM inference.
- Model memory requirements.
- STT and TTS execution.
- Database persistence.
- CPU and RAM usage.
- Additional dependencies.

Our implementation must remain compatible with the zero-cost development requirement and available hardware.

## 11. Consequences

### Positive consequences
- We gain practical experience with LangGraph.
- Stateful workflows have an explicit structure.
- Checkpointing and interruption patterns can be implemented without building everything from scratch.
- The framework fits the application's multi-step conversational workflows.
- The project provides demonstrable experience with agent orchestration.

### Trade-offs
- We must learn and maintain LangGraph-specific abstractions.
- Framework upgrades may require compatibility changes.
- We must ensure that business logic does not become tightly coupled to graph implementation details.

## 12. Reconsideration Criteria

We should reconsider the framework if:

- LangGraph introduces unacceptable complexity or performance overhead.
- Its persistence or execution model cannot satisfy our recovery requirements.
- A simpler implementation demonstrably meets the same requirements with lower maintenance cost.
- Our architecture changes enough to make another orchestration approach more appropriate.

## 13. Related Documentation

- `docs/03-system-design/agent-orchestration.md`
- `docs/03-system-design/conversation-state-model.md`
- `docs/03-system-design/tool-catalog.md`
- `docs/03-system-design/intent-and-context-management.md`
- `docs/05-ai-design/context-management.md`
- `docs/04-technical-decisions/ADR-001-voice-architecture-and-model-strategy.md`

## 14. Resume and Learning Relevance

The project should demonstrate actual implementation knowledge, not just framework usage.

Relevant capabilities to implement and explain include:

- Stateful LangGraph workflows.
- Conditional routing.
- Tool calling.
- Checkpointing and recovery.
- Human-in-the-loop approvals.
- Multi-turn and multi-intent orchestration.
- Controlled error handling.

A possible resume description after implementation and testing:

"Developed a voice-first e-commerce support agent using LangGraph, implementing stateful multi-intent workflows, tool orchestration, human-in-the-loop transaction approvals and persistent conversation recovery."

This description must only be used once the corresponding features have actually been implemented and validated.