# Architecture Decision Records (ADRs)

## Purpose

This directory contains the architectural and technical decisions made during the development of the e-commerce conversational AI agent.

Each ADR records:
- The problem or decision being considered.
- Alternatives evaluated.
- Reasons for the selected approach.
- Trade-offs and consequences.
- Conditions under which the decision should be reconsidered.

These records help maintain consistency and explain why the project is built the way it is.

## Decision Register

| ADR | Decision | Selected approach | Status |
|---|---|---|---|
| ADR-001 | Voice architecture and model strategy | Modular STT → LLM → TTS pipeline | Proposed; model benchmarks pending |
| ADR-002 | Agent orchestration framework | LangGraph, with selective LangChain use | Selected |
| ADR-003 | Backend language and framework | Python + FastAPI | Selected |
| ADR-004 | Database and persistence | PostgreSQL | Chosen |
| ADR-005 | Application architecture | Modular monolith | Chosen |
| ADR-006 | Frontend framework and language | React + TypeScript | Selected |
| ADR-007 | Communication architecture | REST + WebSockets initially; WebRTC deferred | Selected |
| ADR-008 | Agent architecture and orchestration | Single tool-using agent | Chosen |
| ADR-009 | Context management and tool execution | Hybrid context + narrow, controlled tools | Chosen |

## Decisions Still Requiring Experiments

Some decisions cannot be made reliably through architectural discussion alone.

The following will be determined through implementation and benchmarking:

### Voice models
- Speech-to-text model.
- Large language model.
- Text-to-speech model.
- Model quantisation and runtime configuration.

### Voice performance
- Audio chunk size.
- Voice activity detection configuration.
- Streaming and buffering strategy.
- Interruption responsiveness.
- End-to-end response latency.

### Implementation details
- Python ORM and database migration tooling.
- Frontend state-management approach.
- Runtime API schemas and WebSocket event formats.
- Authentication implementation.
- Testing and evaluation tools.

These decisions will be documented when sufficient evidence is available.

## Decision Management Guidelines

1. Give each significant architectural decision its own ADR.
2. Do not create an ADR for every small implementation detail.
3. Update an existing ADR when a decision changes.
4. Record why a previous decision was replaced.
5. Keep proposed decisions distinct from experimentally validated decisions.
6. Prefer measured evidence over assumptions.
7. Avoid introducing technologies without a clear project requirement.

## Guiding Engineering Principle

The project prioritises reliability, maintainability, security, measurable performance and meaningful engineering complexity over the number of technologies used.

An architectural decision is not permanent. It should evolve when implementation evidence justifies a change.