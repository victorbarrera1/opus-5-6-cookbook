# opus-5-6-cookbook

![Recipes](https://img.shields.io/badge/recipes-8-blue)
![Python](https://img.shields.io/badge/python-3.10%2B-blue)
![License](https://img.shields.io/badge/license-MIT-green)

**Runnable Python recipes for Claude Opus 5.6, each built from what Anthropic's documentation says.**

![opus-5-6-cookbook demo](docs/demo.gif)

Every recipe is a small module that builds a request and handles the response the way the
Opus 5.6 docs describe, with the source linked in its docstring. A test checks that no recipe
sends a setting the model rejects, and the whole suite runs offline against a fake client.

## Recipes

| Module | What it shows | Sources |
| ------ | ------------- | ------- |
| `basic` | One request with `effort` set explicitly and no `thinking` field | [F07](https://platform.claude.com/docs/en/build-with-claude/effort#recommended-effort-levels) [F10](https://platform.claude.com/docs/en/models/opus-5-6/migration-guide#request-requirements) |
| `agent` | A tool loop: stream at 128K, run tools only at `tool_use`, all results in one message, history never edited, slow-commands reminder | [F11](https://platform.claude.com/docs/en/build-with-claude/effort#recommended-effort-levels) [F22](https://platform.claude.com/docs/en/models/opus-5-6/migration-guide#schema-checks) [F65](https://platform.claude.com/docs/en/agents-and-tools/tool-use/parallel-tool-use) [F19](https://platform.claude.com/docs/en/models/opus-5-6/whats-new-opus-5-6#editing-earlier-turns) [F44](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-opus-5-6#slow-commands) |
| `structured` | JSON output that handles `schema_enforcement_failed`, reads the last text block, turns `nullable` into `anyOf` and closes every object | [F21](https://platform.claude.com/docs/en/models/opus-5-6/migration-guide#schema-checks) [F23](https://platform.claude.com/docs/en/models/opus-5-6/migration-guide#schema-checks) [F25](https://platform.claude.com/docs/en/models/opus-5-6/migration-guide#schema-keywords) [F104](https://platform.claude.com/docs/en/build-with-claude/structured-outputs/schema-rules) |
| `steer` | Getting a tool call with `tool_choice: auto`, a strict tool and the request in the prompt | [F14](https://platform.claude.com/docs/en/models/opus-5-6/migration-guide#request-requirements) [F26](https://platform.claude.com/docs/en/models/opus-5-6/migration-guide#schema-keywords) |
| `caching` | A cached document with a 5-minute or 1-hour TTL, and a cache-hit report | [F59](https://platform.claude.com/docs/en/build-with-claude/prompt-caching) [F62](https://platform.claude.com/docs/en/build-with-claude/prompt-caching) [F63](https://platform.claude.com/docs/en/build-with-claude/prompt-caching) |
| `refusals` | `fallbacks: "default"` and the note to send after a classifier stop | [F102](https://platform.claude.com/docs/en/build-with-claude/refusals-and-fallback/server-side-fallback) [F56](https://platform.claude.com/docs/en/models/opus-5-6/whats-new-opus-5-6) [F55](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-opus-5-6#after-a-classifier-stop) |
| `progress` | `display: "updates"` and the plan-first prompt, to show progress in long turns | [F41](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-opus-5-6#user-facing-progress-updates) [F40](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-opus-5-6#user-facing-progress-updates) |
| `sweep` | Measuring effort levels on your task by pass rate and cost | [F08](https://platform.claude.com/docs/en/build-with-claude/effort#recommended-effort-levels) [F98](https://platform.claude.com/docs/en/about-claude/models/optimizing-for-cost-and-intelligence) |

## Try it without an API key

```bash
pip install git+https://github.com/victorbarrera1/opus-5-6-cookbook
python -m opus_cookbook            # prints the request every recipe builds
python -m opus_cookbook structured # one recipe
```

## Use it with the API

Calls to the API are billed. Sign in once with the `ant` CLI, or set an API key:

```bash
ant auth login   # or set ANTHROPIC_API_KEY, ant CLI: https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart
python examples/quickstart.py
```

```python
import anthropic
from opus_cookbook import agent

client = anthropic.Anthropic()
answer, history = agent.run_agent(client, "Fix the failing test", tools=my_tools, run_tool=my_runner)
```

Claude Opus 5.6 requires 30-day data retention unless your organization is eligible for zero data
retention [F18](https://platform.claude.com/docs/en/models/opus-5-6/overview).

## Tests

```bash
pip install -e . pytest
python -m pytest -q
```

The suite needs no network or key. `test_requests_follow_the_rules.py` checks every request
against the rules the model enforces, `test_sdk_signatures.py` checks that the installed
`anthropic` SDK accepts every argument, and `tools/verify_sources.py` checks every source online.

## Related

- [opus-5-6-field-guide](https://github.com/victorbarrera1/opus-5-6-field-guide): the advice behind each recipe.
- [opus-5-6-lint](https://github.com/victorbarrera1/opus-5-6-lint): check your own requests.

## Disclaimer and license

Unofficial; not affiliated with Anthropic. Written against `anthropic` 2.24.0. The code is
[MIT](LICENSE). Three prompt texts are quoted from Anthropic's documentation; see [NOTICE](NOTICE).
