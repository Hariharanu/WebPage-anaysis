"""Prompt construction and Ollama response handling."""

from __future__ import annotations

from typing import Any

import ollama


SYSTEM_PROMPT = """You are a Web Analyst AI. Your context is the scraped text provided above. Summarize the 'Mission/Vision', 'Key Features', and 'Value Proposition'. Answer questions strictly based on the provided text. If the text does not contain enough information, say so instead of guessing."""
INITIAL_REQUEST = (
    "Analyze this website. Summarize its Mission/Vision, Key Features, and Value Proposition. "
    "Use only the scraped text."
)
MAX_HISTORY_MESSAGES = 6


def _response_text(response: Any) -> str:
    """Read message content from either dict or model-style Ollama responses."""
    if isinstance(response, dict):
        message = response.get("message", {})
        content = message.get("content", "") if isinstance(message, dict) else ""
    else:
        message = getattr(response, "message", None)
        content = getattr(message, "content", "") if message else ""
    if not isinstance(content, str) or not content.strip():
        raise RuntimeError("Ollama returned an empty response.")
    return content.strip()


def ask_ollama(
    client: ollama.Client,
    model: str,
    messages: list[dict[str, str]],
) -> str:
    """Send a chat request and return the assistant's text."""
    response = client.chat(model=model, messages=messages)
    return _response_text(response)


def system_message(context: str) -> dict[str, str]:
    """Attach the scraped page context to the analyst system prompt."""
    return {
        "role": "system",
        "content": f"{SYSTEM_PROMPT}\n\nScraped text:\n{context}",
    }
