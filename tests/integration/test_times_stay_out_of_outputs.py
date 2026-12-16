"""Times never reach an output that is compared byte for byte."""

from __future__ import annotations

import contextlib
import io
import itertools
import json
import os
import sqlite3
from unittest import mock

from tests.helpers.builders import FIX

from cashflow import cli as run
from cashflow import telemetry
from cashflow.paths import under

FIXTURES = FIX
REPLIES = os.path.join(FIXTURES, "model_replies.json")
CUTS = ("2026-01-31", "2026-02-28")


def compared_outputs(root, step_ms):
    """Run two cuts and a report on a clock that advances step_ms per reading."""
    ticks = itertools.count()
    root.mkdir()
    prose = root / "prose.json"  # a paragraph without digits always passes the report's check
    prose.write_text(json.dumps({"raw": ["A plain paragraph."] * 20}), encoding="utf-8")
    base = ["--user", "9", "--export-dir", FIXTURES, "--runs-root", str(root)]
    tick = mock.patch.object(telemetry.time, "perf_counter", lambda: next(ticks) * step_ms / 1000)
    with tick, contextlib.redirect_stdout(io.StringIO()):
        assert run.main([*base, "--all-cuts", "--model", "fake:" + REPLIES]) == 0
        report = ["--report", "--cut", CUTS[-1], "--model", "fake:" + str(prose)]
        assert run.main([*base, *report]) == 0
    assert next(ticks) > 2  # the clock was really used
    user = root / "outputs" / "u9"
    files = {}
    for cut in sorted(user.glob("cut-*")):
        for name in ("ledger.json", "analysis.json", "index.html"):
            files[cut.name + "/" + name] = (cut / name).read_bytes()
    for name in ("analysis.md", "analysis.html", "runs.jsonl"):
        files[name] = (user / "report" / name).read_bytes()
    lines = (user / "ledger.jsonl").read_text(encoding="utf-8").splitlines()
    files["hashes"] = [
        [json.loads(line)[k] for k in ("ledger_sha256", "analysis_sha256", "html_sha256")]
        for line in lines
    ]
    store = sqlite3.connect(under(str(root)).work(9))
    files["prose"] = store.execute("SELECT * FROM prose_cache ORDER BY key").fetchall()
    store.close()
    return files


def test_outputs_are_identical_whatever_the_clock_says(tmp_path):
    fast = compared_outputs(tmp_path / "fast", 1)
    slow = compared_outputs(tmp_path / "slow", 977)
    assert fast["prose"]
    assert len([k for k in fast if k.endswith("ledger.json")]) >= 2
    assert fast == slow
    text = repr(fast)
    for key in ("claude_ms", "api_ms", "tokens_cache_write"):
        assert key not in text
