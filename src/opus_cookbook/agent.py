"""Recipe 2: an agentic tool loop that follows the Opus 5.6 rules.

- Stream with max_tokens 128,000 for agentic coding; thinking counts toward it. https://platform.claude.com/docs/en/build-with-claude/effort#recommended-effort-levels
- Run tool calls only when stop_reason is tool_use. https://platform.claude.com/docs/en/models/opus-5-6/migration-guide#schema-checks
- Return every tool_result in the next user message, before any text. https://platform.claude.com/docs/en/agents-and-tools/tool-use/parallel-tool-use
- Never edit earlier turns: append the response content exactly as it came. https://platform.claude.com/docs/en/models/opus-5-6/whats-new-opus-5-6#editing-earlier-turns
- When a command takes over 15 seconds, send the slow-commands reminder as a system message,
  at most once a minute, and leave it in the history. https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-opus-5-6#slow-commands
"""

from __future__ import annotations

import time
from collections.abc import Callable
from typing import Any

from . import MODEL
from .blocks import text_of, tool_calls

SLOW_COMMANDS_REMINDER = "One of your commands was slow. From now on, make slow commands finish sooner. Still run every test and check you normally would, just as often, including the slow ones. Split slow commands, such as test suites, into parts that don't depend on each other and run them at the same time in one tool call. When you write a script to check or measure something, make it finish in about a minute, unless you need a longer run to get a reliable answer. Don't save time in a way that could overload the computer, damage the user's project, or make the results less reliable. Before deleting something you didn't create, look at what it contains, and ask first if it holds anything the user didn't mention. Still ask for authorization when you normally would, and keep working if the user asked you to."
SLOW_SECONDS = 15
REMINDER_EVERY = 60


class StopAgent(RuntimeError):
    pass


def build_request(messages: list[dict], tools: list[dict], system: str = "", effort: str = "high") -> dict:
    request = {
        "model": MODEL,
        "max_tokens": 128000,
        "output_config": {"effort": effort},
        "tools": tools,
        "messages": messages,
    }
    if system:
        request["system"] = system
    return request


def tool_results(calls: list[Any], run_tool: Callable[[str, dict], str]) -> tuple[list[dict], float]:
    """Run every call and return all results for one user message, plus the slowest duration."""
    results, slowest = [], 0.0
    for call in calls:
        started = time.monotonic()
        try:
            output, failed = run_tool(call.name, call.input), False
        except Exception as error:  # noqa: BLE001 - every call needs a result, even a failed one
            output, failed = f"{type(error).__name__}: {error}", True
        slowest = max(slowest, time.monotonic() - started)
        result = {"type": "tool_result", "tool_use_id": call.id, "content": str(output)}
        if failed:
            result["is_error"] = True
        results.append(result)
    return results, slowest


def run_agent(
    client: Any,
    task: str,
    tools: list[dict],
    run_tool: Callable[[str, dict], str],
    system: str = "",
    effort: str = "high",
    max_turns: int = 50,
    clock: Callable[[], float] = time.monotonic,
) -> tuple[str, list[dict]]:
    """Run until the model stops calling tools. Returns the final text and the full history."""
    messages: list[dict] = [{"role": "user", "content": task}]
    last_reminder = float("-inf")
    for _ in range(max_turns):
        with client.messages.stream(**build_request(messages, tools, system, effort)) as stream:
            response = stream.get_final_message()
        # Append exactly what came back, thinking blocks included, even empty ones.
        messages.append({"role": "assistant", "content": response.content})
        if response.stop_reason == "refusal":
            raise StopAgent("A safety classifier stopped the response; run none of its tool calls.")
        if response.stop_reason == "max_tokens":
            raise StopAgent("The turn hit max_tokens; its tool calls may be cut off, so none were run.")
        if response.stop_reason != "tool_use":
            return text_of(response.content), messages
        results, slowest = tool_results(tool_calls(response.content), run_tool)
        messages.append({"role": "user", "content": results})
        now = clock()
        if slowest > SLOW_SECONDS and now - last_reminder >= REMINDER_EVERY:
            messages.append({"role": "system", "content": SLOW_COMMANDS_REMINDER})
            last_reminder = now
    raise StopAgent(f"No final answer after {max_turns} turns.")
