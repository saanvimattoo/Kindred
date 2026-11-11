# ADR-001: Voice Architecture and Model Strategy

## 1. Status

**Architecture:** Proposed direction — modular voice pipeline.

**Language:** English first.

**Model selection:** Pending experiments.

This decision establishes our initial architecture and evaluation direction. It does not mean that the individual STT, LLM, or TTS models have been finalised.

## 2. Context

The application is a voice-first, conversational AI support agent for e-commerce.

Customers should be able to speak naturally, ask questions about their orders, change topics, interrupt the agent, and request actions such as eligible cancellations or delivery address changes.

Voice is a core part of the product, not an additional interface added after building a text chatbot.

The voice architecture must integrate with the LangGraph agent and support controlled backend tool execution.

### Constraints

- Development, inference and infrastructure should be zero-cost wherever possible.
- Prefer locally runnable, open-source or openly available models.
- The development machine has 8 GB RAM.
- Graphics hardware is currently identified only as AMD Radeon.
- CPU-first execution is the initial assumption.
- English is the first supported language.
- Components should be replaceable without redesigning the agent.
- We must measure actual performance rather than rely solely on published benchmarks.

## 3. Requirements

The voice architecture should support:

1. Microphone audio capture in the browser.
2. Speech-to-text transcription.
3. Natural-language understanding and agent orchestration.
4. Backend tool execution through controlled application interfaces.
5. Text-to-speech response generation.
6. Streaming audio responses.
7. Interruption and cancellation of agent speech.
8. Conversation context across multiple turns.
9. Recovery from speech recognition and generation failures.
10. Latency and resource-consumption measurement.

## 4. Alternatives Considered

### Option A: Modular Voice Pipeline

Speech-to-Text → LLM/Agent → Text-to-Speech

Each component performs a separate responsibility.

**Advantages**
- Independent selection and replacement of models.
- Easier debugging and evaluation of individual components.
- Explicit control over the agent's tool execution.
- Straightforward integration with LangGraph.
- Individual models can be optimised for available hardware.

**Disadvantages**
- Multiple processing stages can increase response latency.
- STT errors can affect downstream reasoning.
- Requires coordination between multiple components.
- Streaming, buffering and interruption handling require application-level implementation.

### Option B: Speech-to-Speech Model

Audio input → Speech-to-speech model → Audio output

A model handles the speech interaction more directly.

**Advantages**
- Potentially more natural conversational interaction.
- May reduce coordination between separate speech components.
- Potentially lower response latency.

**Disadvantages**
- Less independent control over speech processing stages.
- Tool execution and transactional workflows require careful integration.
- Debugging individual stages may be more difficult.
- Locally runnable model availability and hardware requirements need investigation.
- Must be evaluated for compatibility with our zero-cost requirement.

## 5. Comparison

| Criterion | Modular pipeline | Speech-to-speech |
|---|---|---|
| Component replaceability | High | More limited |
| Debugging | Easier by stage | Potentially harder |
| Tool orchestration control | Explicit | Requires integration |
| Conversational naturalness | Depends on STT/TTS quality | Potential advantage |
| Latency | Multiple stages | Potential advantage |
| Hardware flexibility | Models can be selected independently | Depends on available models |
| Evaluation | Individual and end-to-end | Primarily end-to-end |

The actual performance differences must be measured experimentally.

## 6. Decision

The modular voice pipeline is the leading architecture for the initial implementation.

We will use:

Speech-to-Text → LangGraph Agent/LLM → Backend Tools → Text-to-Speech

The architecture will keep STT, LLM and TTS behind replaceable interfaces.

Speech-to-speech remains an alternative to evaluate before treating this decision as final.

## 7. Initial Model Candidates

These are shortlisted candidates, not confirmed selections.

### Speech-to-Text
- whisper.cpp
- Initial models: tiny.en and base.en.

### LLM
- Quantised Qwen model variants.
- llama.cpp as a possible local inference runtime.

### Text-to-Speech
- Pocket TTS.
- Kokoro.

The candidates must be tested for:
- Model and software licensing.
- Local CPU compatibility.
- Memory requirements.
- Accuracy and output quality.
- Streaming capabilities.
- Latency.
- Integration with the application.

No candidate will become a final selection solely because it appears in this list.

## 8. Language Strategy

English will be the first supported language.

The architecture should avoid unnecessarily coupling the application to one language or one model.

Additional Indian languages may be introduced later after evaluating suitable STT and TTS models.

## 9. Resource and Performance Considerations

The development machine has 8 GB RAM, so we cannot assume all models can run simultaneously.

We will investigate:
- Quantised model variants.
- CPU inference performance.
- Peak memory consumption.
- Sequential versus simultaneous model loading.
- Audio buffering and streaming.
- Time to first transcription.
- Time to first generated audio.
- End-to-end response latency.

Transactional correctness must not be sacrificed to improve response speed.

## 10. Interruption Handling

The architecture must support customers interrupting the agent while it is speaking.

For example, if the agent is explaining an order delay and the customer asks to change the delivery address, the application should:

1. Detect the new customer speech.
2. Stop or cancel unnecessary previous audio generation and playback.
3. Process the new request.
4. Preserve relevant conversation context.
5. Re-evaluate the agent's current workflow.
6. Avoid assuming that an already-executing backend transaction has been cancelled.

Interruption handling is an application and orchestration responsibility. It is not automatically provided by choosing a particular speech model.

## 11. Consequences

### Positive consequences
- Individual models can be benchmarked independently.
- Components can be replaced without rewriting the entire agent.
- The application retains explicit control over business actions.
- Performance problems can be investigated at individual pipeline stages.

### Trade-offs
- More integration work is required.
- We must coordinate streaming and buffering.
- End-to-end latency may be higher than with a suitable speech-to-speech system.

## 12. Reconsideration Criteria

We should reconsider the architecture if experiments demonstrate that:

- A locally runnable speech-to-speech model provides substantially better conversational latency.
- It supports reliable tool orchestration and interruption handling.
- Its resource requirements fit our hardware or a genuinely zero-cost alternative environment.
- Its licensing is suitable for the project.
- Its overall quality is better than the modular pipeline for our actual support scenarios.

## 13. Related Documentation

- `docs/03-system-design/voice-architecture.md`
- `docs/03-system-design/agent-orchestration.md`
- `docs/05-ai-design/voice-model-evaluation.md`
- `docs/04-technical-decisions/`

## 14. Final Model Selection Status

| Component | Candidates | Final selection |
|---|---|---|
| STT | whisper.cpp | Pending |
| LLM | Quantised Qwen via llama.cpp | Pending |
| TTS | Pocket TTS, Kokoro | Pending |
| Voice architecture | Modular pipeline vs speech-to-speech | Modular pipeline proposed; benchmarking pending |

The architecture decision and individual model selections are separate decisions. Each final model selection must be supported by experiments and documented separately.