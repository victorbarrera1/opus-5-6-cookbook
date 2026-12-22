"""Recipe 7: show progress during long agent turns.

- Send display "updates" with the thinking-display-updates-2026-08-18 beta, then show text
  blocks and every thinking block that has text. https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-opus-5-6#user-facing-progress-updates
- Optional system prompt line that gets the plan first, for about 10% more output tokens. https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-opus-5-6#user-facing-progress-updates
- Thinking summaries arrive after their reasoning ends; reset idle timeouts on any event. https://platform.claude.com/docs/en/models/opus-5-6/whats-new-opus-5-6 https://platform.claude.com/docs/en/models/opus-5-6/whats-new-opus-5-6
"""

from __future__ import annotations

from typing import Any

from . import MODEL
from .blocks import progress_updates

UPDATES_BETA = "thinking-display-updates-2026-08-18"
PLAN_FIRST = "Before you start, tell the user in a sentence or two what you plan to do. While you work, give the user a short update alongside your next tool call whenever you start a major new part of the work, change your plan, or launch something slow."


def build_request(
    messages: list[dict], tools: list[dict], plan_first: bool = True, effort: str = "high"
) -> dict:
    request = {
        "model": MODEL,
        "max_tokens": 128000,
        "output_config": {"effort": effort},
        "thinking": {"type": "adaptive", "display": "updates"},
        "betas": [UPDATES_BETA],
        "tools": tools,
        "messages": messages,
    }
    if plan_first:
        request["system"] = PLAN_FIRST
    return request


def stream_turn(client: Any, messages: list[dict], tools: list[dict]) -> tuple[Any, list[str]]:
    """Stream one turn and return the message plus the updates to show the user."""
    with client.beta.messages.stream(**build_request(messages, tools)) as stream:
        message = stream.get_final_message()
    return message, progress_updates(message.content)
