import os
from pathlib import Path

from dotenv import load_dotenv
from fastapi import HTTPException

load_dotenv(Path(__file__).resolve().parents[2] / ".env")
WEB_ORIGIN = os.getenv("WEB_ORIGIN", "http://localhost:3000").rstrip("/")


def required(name: str) -> str:
    value = os.getenv(name, "").strip()
    if not value or value.startswith(("YOUR_", "REPLACE_")) or "YOUR_PROJECT_REF" in value:
        raise HTTPException(503, f"The server is missing a valid {name}.")
    return value


def is_vercel() -> bool:
    return bool(os.getenv("VERCEL", "").strip())


def ollama_base_url() -> str:
    raw = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434").strip().rstrip("/")
    if raw.endswith("/v1"):
        raw = raw[:-3].rstrip("/")
    return raw or "http://localhost:11434"


def ollama_model() -> str:
    return os.getenv("OLLAMA_MODEL", "qwen2.5:7b").strip() or "qwen2.5:7b"


def llm_provider() -> str:
    if is_vercel():
        return "groq"
    value = os.getenv("LLM_PROVIDER", "").strip().lower()
    if value in ("ollama", "groq"):
        return value
    return ""


def embedding_provider() -> str:
    if is_vercel():
        return ""
    return os.getenv("EMBEDDING_PROVIDER", "").strip().lower()


def ollama_embedding_model() -> str:
    return os.getenv("OLLAMA_EMBEDDING_MODEL", "nomic-embed-text").strip() or "nomic-embed-text"
