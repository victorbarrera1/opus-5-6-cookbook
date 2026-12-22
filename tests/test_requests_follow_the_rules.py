"""Every request a recipe builds must avoid the settings Opus 5.6 rejects."""

import pytest

from opus_cookbook import MODEL, agent, basic, caching, progress, refusals, steer, structured

TOOL = {"name": "t", "input_schema": {"type": "object", "properties": {}, "additionalProperties": False}}

BUILT = {
    "basic": basic.build_request("q"),
    "agent": agent.build_request([{"role": "user", "content": "x"}], [TOOL]),
    "structured": structured.build_request("x", {"type": "object", "properties": {}}),
    "steer": steer.build_request("q", TOOL),
    "caching": caching.build_request("doc", "q", ttl="1h"),
    "refusals": refusals.build_request("q"),
    "progress": progress.build_request([{"role": "user", "content": "x"}], [TOOL]),
}


def walk(node):
    if isinstance(node, dict):
        yield node
        for value in node.values():
            yield from walk(value)
    elif isinstance(node, list):
        for value in node:
            yield from walk(value)


@pytest.mark.parametrize("name", BUILT)
def test_request_rules(name):
    request = BUILT[name]
    assert request["model"] == MODEL
    assert request["output_config"]["effort"] in ("low", "medium", "high", "xhigh", "max")
    assert 0 < request["max_tokens"] <= 128000
    for forbidden in ("temperature", "top_p", "top_k", "output_format", "speed"):
        assert forbidden not in request
    assert request.get("thinking", {"type": "adaptive"})["type"] == "adaptive"
    assert request.get("tool_choice", {"type": "auto"})["type"] in ("auto", "none")
    assert request["messages"][-1]["role"] != "assistant"
    assert not any("nullable" in node for node in walk(request))
    for node in walk(request.get("output_config", {}).get("format", {})):
        if node.get("type") == "object":
            assert node.get("additionalProperties") is False
    assert not any(str(node.get("type", "")).startswith("computer_2") for node in walk(request))


def test_agentic_requests_leave_room_for_thinking():
    assert BUILT["agent"]["max_tokens"] == 128000
    assert BUILT["progress"]["max_tokens"] == 128000
