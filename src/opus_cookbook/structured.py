"""Recipe 3: structured output that handles schema_enforcement_failed.

- The response can end with stop_reason schema_enforcement_failed (HTTP 200). Discard it and
  retry a limited number of times. https://platform.claude.com/docs/en/models/opus-5-6/migration-guide#schema-checks
- Use JSON only at end_turn, from the last text block. https://platform.claude.com/docs/en/models/opus-5-6/migration-guide#schema-checks https://platform.claude.com/docs/en/models/opus-5-6/migration-guide#schema-checks
- Leave about twice the output you expect in max_tokens. https://platform.claude.com/docs/en/models/opus-5-6/migration-guide#schema-checks
- Replace `nullable` with anyOf plus null. https://platform.claude.com/docs/en/models/opus-5-6/migration-guide#schema-keywords
- Every object needs additionalProperties false. https://platform.claude.com/docs/en/build-with-claude/structured-outputs/schema-rules
"""

from __future__ import annotations

import copy
import json
from typing import Any

from . import MODEL
from .blocks import last_text


class ExtractionFailed(RuntimeError):
    pass


def nullable_to_anyof(schema: Any) -> Any:
    """Return a copy of the schema with every `nullable: true` turned into anyOf with null."""
    schema = copy.deepcopy(schema)

    def fix(node: Any) -> Any:
        if isinstance(node, list):
            return [fix(item) for item in node]
        if not isinstance(node, dict):
            return node
        node = {key: fix(value) for key, value in node.items()}
        if node.pop("nullable", False):
            return {"anyOf": [node, {"type": "null"}]}
        return node

    return fix(schema)


def close_objects(schema: Any) -> Any:
    """Return a copy where every object schema sets additionalProperties to false."""
    if isinstance(schema, list):
        return [close_objects(item) for item in schema]
    if not isinstance(schema, dict):
        return schema
    node = {key: close_objects(value) for key, value in schema.items()}
    if node.get("type") == "object":
        node["additionalProperties"] = False
    return node


def prepare_schema(schema: dict) -> dict:
    return close_objects(nullable_to_anyof(schema))


def build_request(text: str, schema: dict, expected_output_tokens: int = 2000, effort: str = "low") -> dict:
    return {
        "model": MODEL,
        "max_tokens": max(2 * expected_output_tokens, 1024),
        "output_config": {
            "effort": effort,
            "format": {"type": "json_schema", "schema": prepare_schema(schema)},
        },
        "messages": [{"role": "user", "content": text}],
    }


def extract(client: Any, text: str, schema: dict, attempts: int = 3, **options: Any) -> dict:
    request = build_request(text, schema, **options)
    for _ in range(attempts):
        response = client.messages.create(**request)
        if response.stop_reason == "end_turn":
            raw = last_text(response.content)
            if raw is not None:
                try:
                    return json.loads(raw)
                except json.JSONDecodeError:
                    pass
            continue
        if response.stop_reason == "schema_enforcement_failed":
            continue  # discard the output and try again
        if response.stop_reason == "refusal":
            raise ExtractionFailed("Refused by a safety classifier.")
        if response.stop_reason == "max_tokens":
            raise ExtractionFailed("Hit max_tokens: raise expected_output_tokens.")
    raise ExtractionFailed(f"No output matched the schema after {attempts} attempts.")
