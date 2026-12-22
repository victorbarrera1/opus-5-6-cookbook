"""Print the request each recipe builds, without calling the API: python -m opus_cookbook."""

import json
import sys

from . import agent, basic, caching, progress, refusals, steer, structured

WEATHER = {
    "name": "get_weather",
    "description": "Current weather for a city.",
    "input_schema": {
        "type": "object",
        "properties": {"city": {"type": "string"}},
        "required": ["city"],
        "additionalProperties": False,
    },
}

RECIPES = {
    "basic": lambda: basic.build_request("Summarize the trade-offs of microservices."),
    "agent": lambda: agent.build_request([{"role": "user", "content": "Fix the failing test."}], [WEATHER]),
    "structured": lambda: structured.build_request(
        "Invoice 42, due 2027-01-10.",
        {"type": "object", "properties": {"due": {"type": "string", "nullable": True}}, "required": ["due"]},
    ),
    "steer": lambda: steer.build_request("Weather in Santiago?", WEATHER),
    "caching": lambda: caching.build_request(
        "<long contract text>", "When can either side end it?", ttl="1h"
    ),
    "refusals": lambda: refusals.build_request("Explain how TLS certificates are checked."),
    "progress": lambda: progress.build_request(
        [{"role": "user", "content": "Refactor the module."}], [WEATHER]
    ),
}


def main(argv: list[str]) -> int:
    names = argv or list(RECIPES)
    unknown = [n for n in names if n not in RECIPES]
    if unknown:
        print(f"Unknown recipe: {', '.join(unknown)}. Choose from: {', '.join(RECIPES)}", file=sys.stderr)
        return 2
    for name in names:
        print(f"# {name}")
        print(json.dumps(RECIPES[name](), indent=2, ensure_ascii=False))
    return 0


raise SystemExit(main(sys.argv[1:]))
