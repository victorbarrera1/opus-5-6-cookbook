"""Recipe 6: handle safety classifier stops.

- A stop is a normal response with stop_reason refusal. https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-opus-5-6#safeguard-refusals
- Server-side fallback (beta) with fallbacks "default". https://platform.claude.com/docs/en/build-with-claude/refusals-and-fallback/server-side-fallback https://platform.claude.com/docs/en/build-with-claude/refusals-and-fallback/server-side-fallback
- It never retries general_harms or reasoning_extraction. https://platform.claude.com/docs/en/models/opus-5-6/whats-new-opus-5-6
- After a stop, send the documented note, after an error tool_result for each call that
  didn't run. https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-opus-5-6#after-a-classifier-stop https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-opus-5-6#after-a-classifier-stop
"""

from __future__ import annotations

from typing import Any

from . import MODEL
from .blocks import text_of, tool_calls

FALLBACK_BETA = "server-side-fallback-2026-07-01"
REFUSAL_NOTE = "Your response above was stopped by a safety classifier — this is not a tool or API error. The rest of it was withheld, and tool calls in it that had not finished did not run. Do not produce that content again, even reworded. Assume the stop was right. Tell the person that an automated safety check stopped the response and don't guess why it happened."


def build_request(prompt: str, effort: str = "medium") -> dict:
    return {
        "model": MODEL,
        "max_tokens": 16000,
        "output_config": {"effort": effort},
        "fallbacks": "default",
        "betas": [FALLBACK_BETA],
        "messages": [{"role": "user", "content": prompt}],
    }


def ask_with_fallback(client: Any, prompt: str) -> tuple[str | None, str]:
    """Return (text, model that answered). Text is None when the whole chain refused."""
    response = client.beta.messages.create(**build_request(prompt))
    if response.stop_reason == "refusal":
        return None, response.model
    return text_of(response.content), response.model


def after_refusal_message(stopped_content: list[Any]) -> dict:
    """The user message to send after a stopped response that you keep in the history."""
    errors = [
        {
            "type": "tool_result",
            "tool_use_id": call.id,
            "is_error": True,
            "content": "Not run: response stopped.",
        }
        for call in tool_calls(stopped_content)
    ]
    return {"role": "user", "content": [*errors, {"type": "text", "text": REFUSAL_NOTE}]}
