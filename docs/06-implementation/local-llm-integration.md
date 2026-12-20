# Local LLM Integration

## Objective

Integrate a locally hosted language model into Kindred to enable conversational customer support without relying on paid external AI APIs.

## Technology Stack

- Ollama: Local model inference runtime
- Qwen2.5 1.5B Instruct: Instruction-following language model
- HTTPX: Asynchronous HTTP client
- FastAPI: Backend application framework

## Model Selection

The model was selected based on the hardware limitations of the development environment, which includes 8 GB RAM and limited GPU acceleration.

The smaller model reduces memory consumption and enables local inference without requiring cloud infrastructure.

## Implementation

The LLM integration is implemented in:

`backend/app/services/llm.py`

The service communicates with Ollama through its local chat API at `http://localhost:11434/api/chat`.

The implementation supports:

- Multi-turn conversation messages
- Configurable temperature
- Tool definitions
- Asynchronous model requests
- Connection error handling
- Request timeout handling
- Unexpected response handling

## Design Decisions

The language model is responsible for interpreting conversational requests and generating natural language responses.

Business operations remain controlled by the backend. The model does not directly modify database records or bypass business rules.

A hybrid approach combining deterministic routing and LLM-based interpretation was adopted to improve reliability when using a smaller language model.

## Current Limitations

- Local CPU inference introduces response latency.
- The model may not consistently invoke tools for naturally phrased requests.
- Model-generated information must be grounded in backend data.
- Comprehensive model evaluation has not yet been completed.

## Implementation Status

Local model inference and basic tool calling have been verified. Integration with additional customer support workflows is ongoing.