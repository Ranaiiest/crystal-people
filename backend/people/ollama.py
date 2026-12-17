import json
import math
from collections.abc import AsyncIterator
from typing import Any

import httpx
from fastapi import HTTPException

from .config import (
    embedding_provider,
    is_vercel,
    ollama_base_url,
    ollama_embedding_model,
    ollama_model,
)

DEFAULT_NUM_CTX = 16384
DISCOVER_TIMEOUT = 0.8


def is_disabled() -> bool:
    return is_vercel()


async def discover() -> tuple[bool, list[str]]:
    if is_disabled():
        return (False, [])
    url = f"{ollama_base_url()}/api/tags"
    try:
        async with httpx.AsyncClient(timeout=DISCOVER_TIMEOUT) as client:
            response = await client.get(url)
            response.raise_for_status()
            data = response.json()
        raw_models = data.get("models", []) if isinstance(data, dict) else []
        models = [
            item["name"]
            for item in raw_models
            if isinstance(item, dict) and isinstance(item.get("name"), str) and item["name"].strip()
        ]
        return (True, models)
    except (httpx.HTTPError, ValueError, TypeError, KeyError):
        return (False, [])


async def chat(
    messages: list[dict[str, str]],
    *,
    model: str | None = None,
    temperature: float = 0.2,
    num_predict: int = 1100,
    json_mode: bool = False,
    num_ctx: int = DEFAULT_NUM_CTX,
) -> dict[str, Any]:
    if is_disabled():
        raise HTTPException(503, "Local Ollama is disabled on serverless deployments.")
    selected_model = model or ollama_model()
    payload: dict[str, Any] = {
        "model": selected_model,
        "messages": messages,
        "stream": False,
        "options": {
            "num_ctx": num_ctx,
            "temperature": temperature,
            "num_predict": num_predict,
        },
    }
    if json_mode:
        payload["format"] = "json"
    url = f"{ollama_base_url()}/api/chat"
    async with httpx.AsyncClient(timeout=httpx.Timeout(60.0, connect=2.0)) as client:
        response = await client.post(url, json=payload)
        response.raise_for_status()
        data = response.json()
    content = data["message"]["content"]
    return {
        "content": content,
        "prompt_eval_count": data.get("prompt_eval_count"),
        "eval_count": data.get("eval_count"),
        "model": data.get("model") or selected_model,
    }


async def stream_chat(
    messages: list[dict[str, str]],
    *,
    model: str | None = None,
    temperature: float = 0.2,
    num_predict: int = 1100,
    num_ctx: int = DEFAULT_NUM_CTX,
) -> AsyncIterator[str]:
    if is_disabled():
        raise HTTPException(503, "Local Ollama is disabled on serverless deployments.")
    payload: dict[str, Any] = {
        "model": model or ollama_model(),
        "messages": messages,
        "stream": True,
        "options": {
            "num_ctx": num_ctx,
            "temperature": temperature,
            "num_predict": num_predict,
        },
    }
    url = f"{ollama_base_url()}/api/chat"
    async with httpx.AsyncClient(timeout=httpx.Timeout(60.0, connect=2.0)) as client:
        async with client.stream("POST", url, json=payload) as response:
            response.raise_for_status()
            async for line in response.aiter_lines():
                if not line or not line.strip():
                    continue
                chunk = json.loads(line)
                delta = chunk.get("message", {}).get("content", "")
                if delta:
                    yield f"data: {json.dumps({'type': 'token', 'text': delta})}\n\n"
                if chunk.get("done") is True:
                    break
    yield f"data: {json.dumps({'type': 'done'})}\n\n"


def _l2_normalize(vector: list[float]) -> list[float]:
    norm = math.sqrt(sum(value * value for value in vector))
    if norm == 0.0:
        return vector
    return [value / norm for value in vector]


async def embed(text: str, *, model: str | None = None) -> list[float]:
    if is_disabled() or embedding_provider() != "ollama":
        raise HTTPException(503, "Ollama embeddings are not enabled.")
    url = f"{ollama_base_url()}/api/embeddings"
    payload = {"model": model or ollama_embedding_model(), "prompt": text}
    async with httpx.AsyncClient(timeout=httpx.Timeout(30.0, connect=2.0)) as client:
        response = await client.post(url, json=payload)
        response.raise_for_status()
        data = response.json()
    vector = data["embedding"]
    if not isinstance(vector, list) or not vector:
        raise ValueError("Invalid embedding vector returned by Ollama.")
    return _l2_normalize([float(value) for value in vector])
