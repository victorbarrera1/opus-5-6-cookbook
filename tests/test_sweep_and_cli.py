import os
import subprocess
import sys
from pathlib import Path

from fakes import FakeClient, response, text

from opus_cookbook import sweep


def test_sweep_reports_cost_per_level():
    client = FakeClient(
        response("end_turn", text("4"), input_tokens=1000, output_tokens=500),
        response("end_turn", text("4"), input_tokens=1000, output_tokens=2000),
    )
    rows = sweep.sweep(client, "2+2?", lambda out: out.strip() == "4", levels=("low", "medium"))
    assert [r["effort"] for r in rows] == ["low", "medium"]
    assert rows[0]["cost_usd"] == (1000 * 4 + 500 * 20) / 1_000_000
    assert all(r["passed"] for r in rows)


SRC = str(Path(__file__).resolve().parent.parent / "src")
ENV = {**os.environ, "PYTHONPATH": SRC + os.pathsep + os.environ.get("PYTHONPATH", "")}


def test_dry_run_prints_every_recipe():
    out = subprocess.run(
        [sys.executable, "-m", "opus_cookbook"], capture_output=True, text=True, check=True, env=ENV
    )
    for name in ("basic", "agent", "structured", "steer", "caching", "refusals", "progress"):
        assert f"# {name}" in out.stdout
    bad = subprocess.run(
        [sys.executable, "-m", "opus_cookbook", "nope"], capture_output=True, text=True, check=False, env=ENV
    )
    assert bad.returncode == 2
