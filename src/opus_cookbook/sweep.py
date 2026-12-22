"""Recipe 8: measure effort levels on your own task.

- Start at medium and test other levels, including low; compare quality, tokens and cost. https://platform.claude.com/docs/en/build-with-claude/effort#recommended-effort-levels https://platform.claude.com/docs/en/build-with-claude/effort#recommended-effort-levels
- Compare on cost per completed task, not per token. https://platform.claude.com/docs/en/about-claude/models/optimizing-for-cost-and-intelligence

This recipe makes one billed request per level.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from .basic import EFFORTS, build_request
from .blocks import text_of

INPUT_PRICE, OUTPUT_PRICE = (
    4.00,
    20.00,
)  # USD per million tokens: https://platform.claude.com/docs/en/about-claude/pricing


def sweep(client: Any, prompt: str, passes: Callable[[str], bool], levels: tuple = ("low", "medium", "high")):
    rows = []
    for effort in levels:
        if effort not in EFFORTS:
            raise ValueError(effort)
        response = client.messages.create(**build_request(prompt, effort, max_tokens=64000))
        usage = response.usage
        cost = (usage.input_tokens * INPUT_PRICE + usage.output_tokens * OUTPUT_PRICE) / 1_000_000
        rows.append(
            {
                "effort": effort,
                "passed": passes(text_of(response.content)),
                "output_tokens": usage.output_tokens,
                "cost_usd": round(cost, 6),
                "stop_reason": response.stop_reason,
            }
        )
    return rows
