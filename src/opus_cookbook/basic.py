"""Recipe 1: a single request with effort set explicitly.

- The default effort is medium; set it explicitly. https://platform.claude.com/docs/en/build-with-claude/effort#recommended-effort-levels
- Thinking is always on; leave `thinking` out. https://platform.claude.com/docs/en/models/opus-5-6/migration-guide#request-requirements
"""

from __future__ import annotations

from typing import Any

from . import MODEL
from .blocks import text_of

EFFORTS = ("low", "medium", "high", "xhigh", "max")


def build_request(prompt: str, effort: str = "medium", max_tokens: int = 16000) -> dict:
    if effort not in EFFORTS:
        raise ValueError(f"effort must be one of {EFFORTS}")
    return {
        "model": MODEL,
        "max_tokens": max_tokens,
        "output_config": {"effort": effort},
        "messages": [{"role": "user", "content": prompt}],
    }


def ask(client: Any, prompt: str, effort: str = "medium") -> str:
    response = client.messages.create(**build_request(prompt, effort))
    if response.stop_reason == "refusal":
        raise RuntimeError("The request was refused by a safety classifier.")
    return text_of(response.content)
