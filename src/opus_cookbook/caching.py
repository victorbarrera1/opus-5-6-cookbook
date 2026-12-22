"""Recipe 5: prompt caching for a long, stable document.

- The cache prefix runs tools, system, messages; keep the stable part first. https://platform.claude.com/docs/en/build-with-claude/prompt-caching
- Cache reads cost 0.05x input; writes 1.25x (5 minutes) or 2x (1 hour). https://platform.claude.com/docs/en/build-with-claude/prompt-caching https://platform.claude.com/docs/en/build-with-claude/prompt-caching
- Use the 1-hour cache when commands or pauses outlast 5 minutes. https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-opus-5-6#cache-for-long-commands
- The minimum cacheable prompt is 512 tokens. https://platform.claude.com/docs/en/build-with-claude/prompt-caching
"""

from __future__ import annotations

from typing import Any

from . import MODEL
from .blocks import text_of


def build_request(document: str, question: str, ttl: str = "5m", effort: str = "medium") -> dict:
    if ttl not in ("5m", "1h"):
        raise ValueError("ttl must be 5m or 1h")
    cache_control = {"type": "ephemeral"} if ttl == "5m" else {"type": "ephemeral", "ttl": "1h"}
    return {
        "model": MODEL,
        "max_tokens": 16000,
        "output_config": {"effort": effort},
        "system": [{"type": "text", "text": document, "cache_control": cache_control}],
        "messages": [{"role": "user", "content": question}],
    }


def cache_report(usage: Any) -> dict:
    """Share of the input that came from the cache. Zero across repeated calls means a miss."""
    read = getattr(usage, "cache_read_input_tokens", 0) or 0
    written = getattr(usage, "cache_creation_input_tokens", 0) or 0
    plain = getattr(usage, "input_tokens", 0) or 0
    total = read + written + plain
    return {"read": read, "written": written, "uncached": plain, "hit_share": read / total if total else 0.0}


def ask_document(client: Any, document: str, question: str, ttl: str = "5m") -> tuple[str, dict]:
    response = client.messages.create(**build_request(document, question, ttl))
    return text_of(response.content), cache_report(response.usage)
