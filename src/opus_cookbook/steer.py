"""Recipe 4: get a tool call without forced tool_choice.

- tool_choice accepts only auto and none. Ask for the tool in the prompt. https://platform.claude.com/docs/en/models/opus-5-6/migration-guide#request-requirements
- Strict tools keep arguments schema-valid; up to 256 strict tools per request. https://platform.claude.com/docs/en/models/opus-5-6/migration-guide#schema-keywords
- Run the call only at stop_reason tool_use. https://platform.claude.com/docs/en/models/opus-5-6/migration-guide#schema-checks
- Strict tool schemas follow the same object rules as structured outputs. https://platform.claude.com/docs/en/build-with-claude/structured-outputs/schema-rules
"""

from __future__ import annotations

from typing import Any

from . import MODEL
from .blocks import tool_calls
from .structured import prepare_schema


def build_request(prompt: str, tool: dict, effort: str = "low") -> dict:
    strict_tool = {**tool, "strict": True, "input_schema": prepare_schema(tool["input_schema"])}
    return {
        "model": MODEL,
        "max_tokens": 4096,
        "output_config": {"effort": effort},
        "tools": [strict_tool],
        "tool_choice": {"type": "auto"},
        "messages": [{"role": "user", "content": f"{prompt}\n\nUse the {tool['name']} tool to answer."}],
    }


def get_tool_input(client: Any, prompt: str, tool: dict, attempts: int = 2) -> dict | None:
    """Return the tool input, or None if the model answered without calling the tool."""
    request = build_request(prompt, tool)
    for _ in range(attempts):
        response = client.messages.create(**request)
        if response.stop_reason == "tool_use":
            for call in tool_calls(response.content):
                if call.name == tool["name"]:
                    return call.input
    return None
