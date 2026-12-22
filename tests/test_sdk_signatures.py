"""If the anthropic SDK is installed, check that it accepts every argument the recipes send."""

import inspect

import pytest
from test_requests_follow_the_rules import BUILT

anthropic = pytest.importorskip("anthropic")


def test_sdk_accepts_recipe_arguments():
    client = anthropic.Anthropic(api_key="test")
    plain = set(inspect.signature(client.messages.create).parameters)
    beta = set(inspect.signature(client.beta.messages.create).parameters)
    for name, request in BUILT.items():
        accepted = beta if "betas" in request else plain
        assert set(request) <= accepted, (name, set(request) - accepted)
