import json

import pytest
from fakes import FakeClient, response, text, thinking, tool_use

from opus_cookbook import agent, basic, caching, progress, refusals, steer, structured


def test_basic_reads_text_blocks_by_type():
    client = FakeClient(response("end_turn", thinking(), text("Paris")))
    assert basic.ask(client, "Capital of France?", effort="low") == "Paris"
    assert client.requests[0]["output_config"] == {"effort": "low"}
    with pytest.raises(ValueError):
        basic.build_request("q", effort="adaptive")


def test_basic_refusal_raises():
    with pytest.raises(RuntimeError):
        basic.ask(FakeClient(response("refusal")), "q")


def test_agent_runs_tools_and_keeps_history_append_only():
    first = response("tool_use", thinking(""), tool_use("a", "ls", {}), tool_use("b", "cat", {"f": "x"}))
    final = response("end_turn", text("Done."))
    client = FakeClient(first, final)
    seen = []
    answer, history = agent.run_agent(client, "task", [], lambda name, args: seen.append(name) or "ok")
    assert answer == "Done." and seen == ["ls", "cat"]
    # the empty thinking block is kept, and both results go in one user message
    assert history[1]["content"] is first.content
    results = history[2]["content"]
    assert [r["tool_use_id"] for r in results] == ["a", "b"]
    assert all(r["type"] == "tool_result" for r in results)
    # the second request extended the first one instead of editing it
    assert client.requests[1]["messages"][:2] == history[:2]


def test_agent_reports_failed_tools_as_errors():
    client = FakeClient(response("tool_use", tool_use("a", "boom", {})), response("end_turn", text("ok")))

    def run(name, args):
        raise OSError("disk full")

    _, history = agent.run_agent(client, "t", [], run)
    assert history[2]["content"][0]["is_error"] is True


def test_agent_does_not_run_tools_after_refusal_or_max_tokens():
    for stop in ("refusal", "max_tokens"):
        client = FakeClient(response(stop, tool_use("a", "rm", {})))
        ran = []

        def run(name, args, ran=ran):
            ran.append(name)

        with pytest.raises(agent.StopAgent):
            agent.run_agent(client, "t", [], run)
        assert ran == []


def test_slow_command_reminder_is_a_system_message_at_most_once_a_minute(monkeypatch):
    replies = [response("tool_use", tool_use(str(i), "test", {})) for i in range(3)]
    client = FakeClient(*replies, response("end_turn", text("ok")))
    monkeypatch.setattr(
        agent,
        "tool_results",
        lambda calls, run: ([{"type": "tool_result", "tool_use_id": calls[0].id, "content": "ok"}], 30.0),
    )
    times = iter([0.0, 10.0, 70.0])
    _, history = agent.run_agent(client, "t", [], lambda n, a: "", clock=lambda: next(times))
    reminders = [m for m in history if m["role"] == "system"]
    assert len(reminders) == 2
    assert reminders[0]["content"] == agent.SLOW_COMMANDS_REMINDER


def test_nullable_becomes_anyof():
    schema = {"type": "object", "properties": {"a": {"type": "string", "nullable": True}}}
    fixed = structured.nullable_to_anyof(schema)
    assert fixed["properties"]["a"] == {"anyOf": [{"type": "string"}, {"type": "null"}]}
    assert schema["properties"]["a"]["nullable"] is True  # input untouched


def test_objects_are_closed():
    schema = {
        "type": "object",
        "properties": {"items": {"type": "array", "items": {"type": "object", "properties": {}}}},
    }
    fixed = structured.prepare_schema(schema)
    assert fixed["additionalProperties"] is False
    assert fixed["properties"]["items"]["items"]["additionalProperties"] is False


def test_extract_retries_after_schema_failure_and_reads_last_text_block():
    client = FakeClient(
        response("schema_enforcement_failed", text('{"total": ')),
        response("end_turn", text('{"partial": '), text('{"total": 42}')),
    )
    assert structured.extract(client, "Invoice total 42", {"type": "object"}) == {"total": 42}
    assert len(client.requests) == 2
    assert client.requests[0]["max_tokens"] == 4000


def test_extract_gives_up():
    client = FakeClient(*[response("schema_enforcement_failed") for _ in range(3)])
    with pytest.raises(structured.ExtractionFailed):
        structured.extract(client, "x", {"type": "object"})
    with pytest.raises(structured.ExtractionFailed):
        structured.extract(FakeClient(response("refusal")), "x", {"type": "object"})


def test_steer_uses_auto_and_retries_without_a_call():
    tool = {"name": "get_weather", "input_schema": {"type": "object"}}
    client = FakeClient(
        response("end_turn", text("It is sunny.")),
        response("tool_use", tool_use("a", "get_weather", {"city": "Santiago"})),
    )
    assert steer.get_tool_input(client, "Weather?", tool) == {"city": "Santiago"}
    request = client.requests[0]
    assert request["tool_choice"] == {"type": "auto"} and request["tools"][0]["strict"] is True
    assert request["tools"][0]["input_schema"]["additionalProperties"] is False
    assert "Use the get_weather tool" in request["messages"][0]["content"]


def test_caching_request_and_report():
    request = caching.build_request("doc", "q", ttl="1h")
    assert request["system"][0]["cache_control"] == {"type": "ephemeral", "ttl": "1h"}
    assert caching.build_request("doc", "q")["system"][0]["cache_control"] == {"type": "ephemeral"}
    client = FakeClient(response("end_turn", text("a"), input_tokens=50, cache_read_input_tokens=950))
    answer, report = caching.ask_document(client, "doc", "q")
    assert answer == "a" and report["hit_share"] == pytest.approx(0.95)
    with pytest.raises(ValueError):
        caching.build_request("d", "q", ttl="2h")


def test_fallback_request_and_answer():
    client = FakeClient(response("end_turn", text("TLS uses..."), model="claude-opus-5-5"))
    answer, model = refusals.ask_with_fallback(client, "How is TLS checked?")
    assert answer == "TLS uses..." and model == "claude-opus-5-5"
    sent = client.requests[0]
    assert sent["fallbacks"] == "default" and sent["betas"] == ["server-side-fallback-2026-07-01"]
    assert refusals.ask_with_fallback(FakeClient(response("refusal")), "x")[0] is None


def test_after_refusal_message_puts_errors_first():
    message = refusals.after_refusal_message([text("partial"), tool_use("a", "x", {})])
    assert message["content"][0] == {
        "type": "tool_result",
        "tool_use_id": "a",
        "is_error": True,
        "content": "Not run: response stopped.",
    }
    assert message["content"][-1]["text"] == refusals.REFUSAL_NOTE


def test_progress_shows_text_and_nonempty_thinking():
    client = FakeClient(
        response(
            "tool_use",
            thinking(""),
            text("Plan: fix tests."),
            thinking("Ran the suite"),
            tool_use("a", "bash", {}),
        )
    )
    _, updates = progress.stream_turn(client, [{"role": "user", "content": "x"}], [])
    assert updates == ["Plan: fix tests.", "Ran the suite"]
    sent = client.requests[0]
    assert sent["thinking"] == {"type": "adaptive", "display": "updates"}
    assert sent["betas"] == ["thinking-display-updates-2026-08-18"]


def test_quoted_prompt_texts_match_the_docs():
    from pathlib import Path

    facts = {f["id"]: f for f in json.loads((Path(__file__).parent.parent / "facts.json").read_text("utf-8"))}
    assert agent.SLOW_COMMANDS_REMINDER == facts["P04"]["quote"]
    assert progress.PLAN_FIRST == facts["P02"]["quote"]
    assert refusals.REFUSAL_NOTE == facts["P10"]["quote"]
