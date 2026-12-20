import json
from typing import Any, AsyncIterator

import httpx


OLLAMA_BASE_URL = "http://localhost:11434"
OLLAMA_MODEL = "qwen2.5:1.5b-instruct"
KEEP_ALIVE = "30m"      # keep the model in RAM between turns
NUM_CTX = 2048          # smaller context = faster + less RAM on CPU

_client: httpx.AsyncClient | None = None


def get_client() -> httpx.AsyncClient:
    global _client
    if _client is None:
        _client = httpx.AsyncClient(
            timeout=httpx.Timeout(60.0, connect=5.0)
        )
    return _client


def build_payload(
    messages,
    tools=None,
    temperature=0.2,
    response_format=None,
    max_tokens=None,
    stream=False,
):
    options = {"temperature": temperature, "num_ctx": NUM_CTX}

    if max_tokens:
        options["num_predict"] = max_tokens

    payload = {
        "model": OLLAMA_MODEL,
        "messages": messages,
        "stream": stream,
        "think": False,
        "keep_alive": KEEP_ALIVE,
        "options": options,
    }

    if tools:
        payload["tools"] = tools

    if response_format:
        payload["format"] = response_format  # "json" or a JSON schema

    return payload


def to_runtime_error(exc: Exception) -> RuntimeError:
    if isinstance(exc, httpx.ConnectError):
        return RuntimeError(
            "Could not connect to Ollama. Make sure Ollama is running."
        )
    if isinstance(exc, httpx.TimeoutException):
        return RuntimeError(
            "The AI model took too long to respond. Please try again."
        )
    if isinstance(exc, httpx.HTTPStatusError):
        return RuntimeError(f"Ollama returned an error: {exc.response.text}")
    return RuntimeError("Ollama returned an unexpected response.")


async def chat_completion(
    messages: list[dict[str, Any]],
    tools: list[dict[str, Any]] | None = None,
    temperature: float = 0.2,
    response_format: Any = None,
    max_tokens: int | None = None,
) -> dict[str, Any]:

    payload = build_payload(
        messages, tools, temperature, response_format, max_tokens
    )

    try:
        response = await get_client().post(
            f"{OLLAMA_BASE_URL}/api/chat", json=payload
        )
        response.raise_for_status()
        return response.json()["message"]

    except (httpx.HTTPError, KeyError, ValueError) as exc:
        raise to_runtime_error(exc) from exc


async def generate_response(
    messages: list[dict[str, Any]],
    temperature: float = 0.2,
    response_format: Any = None,
    max_tokens: int | None = None,
) -> str:

    result = await chat_completion(
        messages=messages,
        temperature=temperature,
        response_format=response_format,
        max_tokens=max_tokens,
    )

    return result.get("content", "")


async def stream_response(
    messages: list[dict[str, Any]],
    temperature: float = 0.3,
    max_tokens: int | None = 200,
) -> AsyncIterator[str]:
    """
    Yield text chunks as the model produces them.
    Stop iterating (or cancel the task) and the HTTP connection
    closes, which makes Ollama abort generation. That is what
    barge-in will use.
    """

    payload = build_payload(
        messages,
        temperature=temperature,
        max_tokens=max_tokens,
        stream=True,
    )

    try:
        async with get_client().stream(
            "POST", f"{OLLAMA_BASE_URL}/api/chat", json=payload
        ) as response:
            response.raise_for_status()

            async for line in response.aiter_lines():
                if not line:
                    continue

                data = json.loads(line)
                chunk = data.get("message", {}).get("content", "")

                if chunk:
                    yield chunk

                if data.get("done"):
                    break

    except (httpx.HTTPError, ValueError) as exc:
        raise to_runtime_error(exc) from exc


async def warm_up() -> None:
    """Load the model into RAM so the first real turn isn't slow."""
    try:
        await generate_response(
            [{"role": "user", "content": "hi"}], max_tokens=1
        )
    except RuntimeError:
        pass