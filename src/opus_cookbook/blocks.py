"""Small helpers for reading responses. Read blocks by type, never by position."""

from __future__ import annotations

from typing import Any


def text_of(content: list[Any]) -> str:
    """Join every text block."""
    return "".join(block.text for block in content if block.type == "text")


def last_text(content: list[Any]) -> str | None:
    """The last text block, where JSON output lives.

    Source: https://platform.claude.com/docs/en/models/opus-5-6/migration-guide#schema-checks
    """
    texts = [block.text for block in content if block.type == "text"]
    return texts[-1] if texts else None


def tool_calls(content: list[Any]) -> list[Any]:
    return [block for block in content if block.type == "tool_use"]


def progress_updates(content: list[Any]) -> list[str]:
    """Text to show users while an agent works: text blocks and non-empty thinking blocks.

    With display "updates", progress notes arrive as thinking blocks whose text is a summary.
    Source: https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-opus-5-6#user-facing-progress-updates
    """
    shown = []
    for block in content:
        if block.type == "text" and block.text.strip():
            shown.append(block.text.strip())
        elif block.type == "thinking" and (block.thinking or "").strip():
            shown.append(block.thinking.strip())
    return shown
