# ADR-008: Agent Architecture and Orchestration

## 1. Status

**Agent architecture:** Single-agent architecture — Chosen.

**Orchestration framework:** LangGraph — Selected.

**LangChain:** Used selectively where useful, not as the primary orchestrator.

**Implementation:** Pending.

## 2. Context

Our application needs an AI agent that can understand natural-language customer requests, maintain conversational context, decide which backend capabilities are needed, and coordinate actions safely.

A customer might say:

- "Where is my order?"
- "It was supposed to arrive yesterday. Can you check what happened?"
- "Actually, cancel it if it hasn't shipped."
- "What about my other order?"

The system must handle changing intents, multiple orders, clarification, confirmation, backend tool execution and recovery from failures.

We need to decide whether this should be implemented as one agent or several specialised agents, and how the agent's workflow should be orchestrated.

## 3. Requirements

The architecture must support:

1. Natural-language understanding.
2. Multiple intents within a conversation.
3. Dynamic topic switching and resumption.
4. Context-aware entity and order resolution.
5. Backend tool selection and execution.
6. Controlled transactional actions.
7. Clarification and confirmation workflows.
8. Error handling and recovery.
9. Interruptible voice interactions.
10. Persistent workflow state.
11. Bounded execution and resource usage.
12. Clear observability and evaluation.

The architecture must also remain practical for a solo developer working with zero-cost, locally runnable models and an 8 GB RAM machine.

## 4. Alternatives Considered

### Option A: Traditional Intent-Based System

Use predefined intent classification and deterministic workflows without an LLM-driven agent.

For example:

- `TRACK_ORDER` triggers an order-tracking workflow.
- `CANCEL_ORDER` triggers a cancellation workflow.
- `UPDATE_ADDRESS` triggers an address-change workflow.

**Advantages**
- Predictable behaviour.
- Easier to test.
- Straightforward execution boundaries.
- Lower model usage.
- Suitable for well-defined workflows.

**Disadvantages**
- Requires handling many possible phrasings and conversational variations.
- Topic switching and references across turns become increasingly complicated.
- Less flexible when customers combine requests.
- Can feel like a menu-driven chatbot rather than a natural conversational assistant.

This approach remains useful for deterministic backend workflows, but is too restrictive as the complete conversational architecture.

### Option B: Single LLM Agent with Controlled Tools

Use one primary agent to interpret the customer's request, maintain conversational context and decide which tools or workflows are needed.

The application and backend retain control over validation, authorization, business rules and transactional execution.

**Advantages**
- One central conversational context.
- Easier to manage references across turns.
- Supports multiple intents and changing topics.
- Fewer agent-to-agent communication problems.
- Lower architectural complexity.
- Easier to debug and evaluate.
- More practical with limited local compute resources.

**Disadvantages**
- One agent must understand several supported capabilities.
- Tool selection can become difficult if the tool catalog grows without organisation.
- The orchestration workflow needs clear boundaries to avoid becoming one large, complicated process.
- A single agent may not be optimal for highly specialised tasks in a much larger system.

### Option C: Multi-Agent Architecture

Create multiple specialised agents, each responsible for a specific area.

For example:

- Order-tracking agent.
- Cancellation agent.
- Returns and refunds agent.
- Address-change agent.
- Escalation agent.
- Supervisor or coordinator agent.

A central agent could delegate tasks to these specialised agents.

**Advantages**
- Each specialised agent can have a narrower responsibility.
- Different agents can use different prompts, tools or models.
- Some complex tasks can be developed independently.
- May be useful when the application has genuinely distinct workflows or teams.

**Disadvantages**
- Agents must exchange context and results reliably.
- Coordination and delegation introduce additional complexity.
- More model calls can increase latency and resource consumption.
- Shared conversation state becomes harder to manage.
- Agents may disagree, duplicate work or make conflicting decisions.
- Debugging failures across multiple agents is more difficult.
- The architecture can become unnecessarily complicated for a relatively small set of backend capabilities.

Multiple agents do not automatically make a system more intelligent or autonomous.

## 5. Comparison

| Criterion | Intent-based system | Single agent | Multi-agent |
|---|---|---|---|
| Natural-language flexibility | Limited | High | High |
| Multiple intents | Requires explicit logic | Supported | Supported, with coordination |
| Context management | Application-managed | Centralised | Distributed coordination |
| Complexity | Low to moderate | Moderate | High |
| Debugging | Straightforward | Manageable | More difficult |
| Model resource usage | Low | Moderate | Potentially high |
| Tool coordination | Deterministic | Centralised | Distributed |
| Fit for our MVP | Partial | Strong | Excessive initially |

## 6. Decision

We will use a **single-agent, tool-using architecture with controlled backend workflows**.

One primary LLM agent will handle conversational interpretation and orchestration.

It will not directly execute unrestricted business operations.

The application and backend will remain responsible for validating and executing actions.

### Responsibility boundaries

**LLM agent**
- Interpret customer messages.
- Identify possible intents.
- Extract relevant entities.
- Resolve references using supplied context.
- Decide which tools may be useful.
- Request clarification when necessary.
- Explain tool results conversationally.
- Adapt when the customer changes topics.

**Application and orchestration layer**
- Load conversation context.
- Maintain structured intent and action state.
- Validate the agent's proposed decisions.
- Enforce tool permissions and execution limits.
- Manage confirmation workflows.
- Handle retries, timeouts and interruptions.
- Persist conversation and workflow state.

**Backend business logic**
- Verify customer identity and ownership.
- Check business eligibility.
- Enforce transactional rules.
- Execute operations.
- Prevent duplicate operations.
- Verify actual outcomes.

The LLM is not the authority for whether an action is permitted or successful.

## 7. Why Not Multi-Agent Initially?

Our current product has several capabilities, but they share one customer, one conversation and a common set of backend systems.

A customer can move from tracking an order to cancelling it without needing a completely separate conversational agent.

A single agent can select from well-defined tools while the application manages the different workflows.

This gives us:

1. Shared conversational context.
2. Simpler topic switching.
3. Fewer model calls.
4. Less coordination overhead.
5. Easier debugging.
6. Better suitability for limited local hardware.

We should introduce specialised agents only when there is evidence that a particular responsibility benefits from independent reasoning or execution.

## 8. Orchestration Framework Selection

We considered three approaches.

### Option A: Custom Python Orchestrator

Implement the orchestration loop ourselves.

**Advantages**
- Full control over execution.
- Minimal framework dependency.
- Direct understanding of the agent lifecycle.
- Potentially lightweight.

**Disadvantages**
- We must implement workflow state and transitions.
- Persistence and recovery need custom handling.
- Conditional execution and interruption logic become our responsibility.
- More infrastructure code must be maintained.

### Option B: LangGraph

Use LangGraph to model the agent as a stateful workflow.

**Advantages**
- Explicit workflow nodes and transitions.
- Conditional routing.
- Tool execution integration.
- Stateful execution.
- Support for persistence and resumption.
- Suitable for workflows involving clarification, confirmation, failures and interruption.

**Disadvantages**
- Additional framework concepts to understand.
- Requires deliberate state-schema and graph design.
- Can introduce unnecessary complexity if used for simple tasks.
- Framework persistence does not replace our application's own authoritative business state.

### Option C: Other Agent Frameworks

Frameworks such as CrewAI and AutoGen provide different abstractions for agent workflows and collaboration.

They are valid alternatives, particularly for multi-agent or collaborative workflows.

However, their multi-agent-oriented abstractions are not necessary for our initial single-agent architecture.

## 9. Orchestration Framework Decision

We will use **LangGraph as the primary orchestration framework**.

LangChain components may be used selectively where they provide useful integrations or abstractions.

We will not use either framework as a replacement for our application architecture.

LangGraph will coordinate the AI workflow; it will not own our entire business domain.

## 10. Conceptual Orchestration Flow

A typical orchestration turn will follow this sequence:

1. Receive a customer message or recognised voice input.
2. Load relevant conversation history and structured state.
3. Provide the LLM with the necessary context and available tools.
4. Receive a proposed response, clarification request or tool call.
5. Validate the proposed decision.
6. Execute an allowed tool through the application.
7. Return the structured tool result to the agent.
8. Continue orchestration if another step is needed.
9. Generate the final customer-facing response.
10. Persist the updated conversation and workflow state.

A single customer message may require several orchestration steps.

The workflow must have execution limits, timeout handling and interruption support.

## 11. Bounded Agent Behaviour

The agent must not run indefinitely or repeatedly invoke tools without progress.

We will enforce:
- Maximum orchestration duration.
- Maximum tool calls per turn.
- Tool-specific timeouts.
- Limited retry policies.
- Input and output schema validation.
- Permission checks.
- Explicit confirmation for consequential actions.

A timeout during a transaction must not automatically be interpreted as failure. The application must investigate the operation's actual status before retrying it.

## 12. Consequences

### Positive consequences
- One consistent conversational context.
- Flexible handling of changing customer intent.
- Clear separation between reasoning and execution.
- Lower initial architectural complexity.
- Better suitability for local model constraints.
- Easier evaluation and debugging.

### Trade-offs
- The primary agent must understand several capabilities.
- Tool descriptions and context must be organised carefully.
- Orchestration state and workflow boundaries require thoughtful design.
- LangGraph adds a framework dependency.

## 13. Reconsideration Criteria

We should consider specialised agents if:

- A capability develops genuinely independent reasoning requirements.
- Tool selection becomes difficult despite good organisation.
- Independent workflows can operate with clearly separated state.
- Measured quality improves enough to justify extra model calls and coordination.
- Hardware and latency constraints permit the additional workload.

We should also reconsider LangGraph if its complexity outweighs its benefits or a custom orchestrator proves simpler for our actual workflow.

We will not introduce multi-agent architecture merely to make the project appear more advanced.

## 14. Related Documentation

- `docs/03-system-design/architecture.md`
- `docs/03-system-design/agent-orchestration.md`
- `docs/03-system-design/intent-and-context-management.md`
- `docs/03-system-design/conversation-state-model.md`
- `docs/03-system-design/tool-catalog.md`
- `docs/04-technical-decisions/ADR-002-agent-orchestration-framework.md`
- `docs/04-technical-decisions/ADR-005-application-architecture.md`

## 15. Final Decision Summary

| Decision | Selection |
|---|---|
| Conversational architecture | Single LLM agent |
| Agent interaction model | Tool-using |
| Workflow orchestration | LangGraph |
| Additional framework use | LangChain selectively |
| Business-rule authority | Backend |
| State authority | Application and database |
| Multi-agent architecture | Deferred |

The objective is not to maximise the number of agents or frameworks. It is to build a reliable conversational system whose reasoning, execution and recovery behaviour can be demonstrated and tested.