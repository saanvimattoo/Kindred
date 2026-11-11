# Voice Architecture

## 1. Purpose

Voice is the primary interaction method for the e-commerce support agent. Customers should be able to communicate naturally through speech, while the agent understands their requests, retrieves information, executes permitted backend actions and responds aloud.

Voice is a core part of the product architecture, not an optional interface added after the text-based agent is complete.

## 2. Initial Architecture Direction

The proposed architecture is a modular, streaming voice pipeline:

1. Audio input from the customer's microphone.
2. Speech-to-text (STT) for recognising customer speech.
3. Conversational AI agent for intent understanding, context management and tool orchestration.
4. Backend tools and business logic for retrieving information and executing permitted actions.
5. Text-to-speech (TTS) for generating spoken responses.
6. Audio output to the customer.

The components should remain replaceable so alternative speech models or a speech-to-speech architecture can be evaluated later.

## 3. Why a Modular Architecture

The modular approach is the initial recommendation because it provides:

- Independent control over speech recognition, reasoning and speech generation.
- Easier debugging and evaluation of individual components.
- Flexibility to replace models without redesigning the agent.
- Clear separation between conversational intelligence and backend execution.
- Greater control over local resource usage and zero-cost constraints.

This is an initial architectural direction, not a claim that modular voice is universally superior. Alternatives should be evaluated through experiments.

## 4. Streaming and Responsiveness

The voice system should progressively process input and generate output wherever practical.

The design should avoid unnecessary waiting between speech recognition, agent reasoning and speech generation.

Important measurements include:

- Time from the end of customer speech to the first audible response.
- Speech recognition latency.
- LLM processing latency.
- Backend tool execution latency.
- Speech generation latency.
- Total perceived response latency.

## 5. Interruption Handling

The agent should support barge-in: customers can interrupt the agent while it is speaking.

When an interruption occurs, the system should:

1. Stop or cancel the current audio playback.
2. Capture and process the new customer speech.
3. Determine whether the customer is continuing, correcting or changing the topic.
4. Re-evaluate the active conversational context.
5. Preserve relevant previous results and unresolved intents.
6. Avoid assuming that an already-started backend operation was cancelled.

A running transaction must be checked for its actual outcome before the system retries or reports its status.

## 6. Language Support

The initial version will support English.

The speech architecture should avoid tightly coupling the agent's orchestration and business logic to one language. Additional languages can be considered later.

## 7. Supported Platforms

The initial product will be a responsive web application supporting:

- Desktop browsers.
- Mobile browsers.

The first version will use one responsive frontend rather than separate native Android and iOS applications.

Mobile microphone permissions, audio playback, supported formats and browser-specific behaviour must be tested on actual devices.

A Progressive Web App (PWA) may be considered later.

## 8. Foreground-Only Interaction

The initial version will support voice conversations while the customer has the conversation screen open and active.

Background audio, continued conversations while the screen is locked, and phone-call-style interactions are outside the initial scope.

If the customer switches applications, locks the device or loses the connection, the active voice session may pause or disconnect.

The persistent conversation should remain recoverable so the customer can resume without losing relevant conversation history and structured state.

## 9. Zero-Cost and Local Execution Constraints

The initial implementation must prioritise locally runnable, open-source components wherever practical.

No paid speech API, LLM API, hosting service or infrastructure should be a required dependency.

Model selection must consider:

- RAM and CPU requirements.
- Compatibility with available hardware.
- Speech recognition and generation quality.
- Streaming support.
- Response latency.
- Model and software licences.
- Ability to run within the available hardware constraints.

The development machine currently has 8 GB RAM and an AMD Radeon graphics device whose exact model is not yet established. CPU-first feasibility should be considered until hardware compatibility is confirmed.

## 10. Alternatives to Evaluate

The following approaches remain candidates for future experimentation:

- Modular STT → AI agent → TTS.
- Real-time speech-to-speech models.

Evaluation should compare conversational naturalness, interruption handling, tool control, reliability, latency, resource consumption and zero-cost feasibility.

## 11. Open Implementation Decisions

The following details are intentionally not finalised:

- Exact STT model.
- Exact TTS model.
- Exact LLM and inference runtime.
- Audio streaming and transport mechanism.
- Voice activity detection approach.
- Partial transcript handling.
- Audio buffering and playback cancellation.
- Browser audio compatibility.
- Resource scheduling on limited hardware.

These decisions should be made after evaluating available technologies and testing them on the development machine.

## 12. Core Principle

The customer experiences one continuous voice conversation. Internally, speech processing, AI reasoning, backend execution and speech generation remain separate components with clear responsibilities.