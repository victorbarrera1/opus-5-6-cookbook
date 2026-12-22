"""A fake client that records requests and returns scripted responses."""

from __future__ import annotations

from types import SimpleNamespace as NS


def text(t):
    return NS(type="text", text=t)


def thinking(t=""):
    return NS(type="thinking", thinking=t, signature="sig")


def tool_use(id_, name, input_):
    return NS(type="tool_use", id=id_, name=name, input=input_)


def response(stop, *content, model="claude-opus-5-6", **usage):
    base = {
        "input_tokens": 10,
        "output_tokens": 20,
        "cache_read_input_tokens": 0,
        "cache_creation_input_tokens": 0,
    }
    base.update(usage)
    return NS(stop_reason=stop, content=list(content), model=model, usage=NS(**base))


class _Stream:
    def __init__(self, message):
        self.message = message

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def get_final_message(self):
        return self.message


class _Messages:
    def __init__(self, client):
        self.client = client

    def create(self, **kwargs):
        self.client.requests.append(kwargs)
        return self.client.replies.pop(0)

    def stream(self, **kwargs):
        self.client.requests.append(kwargs)
        return _Stream(self.client.replies.pop(0))


class FakeClient:
    def __init__(self, *replies):
        self.replies = list(replies)
        self.requests = []
        self.messages = _Messages(self)
        self.beta = NS(messages=_Messages(self))
