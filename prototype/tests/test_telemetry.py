"""Telemetry: what a call and a stage record, how runs are summarised, and that times stay out of
every output that is compared byte for byte."""

import contextlib
import io
import itertools
import json
import os
import sqlite3
import subprocess
import sys
from unittest import mock

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import llm
import run
import telemetry
from telemetry import Rate, Recorder, summary

FIXTURES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures")
REPLIES = os.path.join(FIXTURES, "model_replies.json")
CUTS = ("2026-01-31", "2026-02-28")
CLAUDE = {
    "result": "{}",
    "is_error": False,
    "total_cost_usd": 0.01,
    "duration_ms": 1379,
    "duration_api_ms": 1344,
    "modelUsage": {"m-1": {}},
    "usage": {
        "input_tokens": 1,
        "cache_creation_input_tokens": 20,
        "cache_read_input_tokens": 300,
        "output_tokens": 7,
    },
}


@pytest.fixture
def clock(monkeypatch):
    """A clock the test moves by hand."""
    state = {"ms": 0.0}
    monkeypatch.setattr(telemetry.time, "perf_counter", lambda: state["ms"] / 1000)
    return state


def call(**changed):
    record = {
        "model": "haiku",
        "model_id": "m-1",
        "ok": True,
        "error": "",
        "ms": 100.0,
        "claude_ms": 90,
        "api_ms": 80,
        "tokens_new": 1,
        "tokens_cache_write": 2,
        "tokens_cache_read": 3,
        "tokens_in": 6,
        "tokens_out": 4,
        "cost_usd": 0.01,
    }
    return dict(record, **changed)


def claude_reply(tmp_path, **result):
    client = llm.ClaudeCodeClient(str(tmp_path / "budget.json"))
    with mock.patch.object(llm.subprocess, "run", **result):
        return client, client.call("haiku", "system", "prompt")


# ---------------------------------------------------------------- one call


def test_claude_call_splits_tokens_and_keeps_their_sum(tmp_path, clock):
    def slow(*a, **kw):
        clock["ms"] += 1500
        return mock.Mock(stdout=json.dumps(CLAUDE))

    client, r = claude_reply(tmp_path, side_effect=slow)
    assert (r["tokens_new"], r["tokens_cache_write"], r["tokens_cache_read"]) == (1, 20, 300)
    assert r["tokens_in"] == 321
    assert (r["ms"], r["claude_ms"], r["api_ms"]) == (1500, 1379, 1344)
    record = client.records[0]
    assert record["model"] == "haiku"
    assert {k: r[k] for k in record if k != "model"} == {
        k: v for k, v in record.items() if k != "model"
    }
    assert not {"text", "prompt"} & set(record)


def test_claude_durations_are_none_when_not_reported(tmp_path):
    reply = {k: v for k, v in CLAUDE.items() if not k.startswith("duration")}
    _, r = claude_reply(tmp_path, return_value=mock.Mock(stdout=json.dumps(reply)))
    assert (r["claude_ms"], r["api_ms"]) == (None, None)


def test_timed_out_call_is_recorded_with_its_time(tmp_path, clock):
    def hang(*a, **kw):
        clock["ms"] += 240000
        raise subprocess.TimeoutExpired("claude", 240)

    client, r = claude_reply(tmp_path, side_effect=hang)
    assert (r["ok"], r["error"], r["ms"], r["tokens_new"]) == (False, "timeout", 240000, None)
    assert client.records[0]["error"] == "timeout"


def test_client_that_reports_only_the_sum_leaves_the_split_unknown():
    class OnlySum(llm.Client):
        def _send(self, model, system, prompt):
            return {"ok": True, "text": "x", "tokens_in": 5}

    r = OnlySum().call("haiku", "", "")
    assert (r["tokens_in"], r["tokens_new"], r["model_id"]) == (5, None, "haiku")


def test_stats_keep_the_shape_the_run_reads():
    client = llm.FakeClient({"default": "other"})
    client.call("haiku", "s", "[]")
    assert client.snapshot() == {
        "calls": {"haiku": 1},
        "tokens_in": 10,
        "tokens_out": 5,
        "cost_usd": 0.0,
    }


# ---------------------------------------------------------------- stages


def test_stage_records_time_rows_and_its_own_calls(clock):
    calls = [call(model="earlier run")]
    recorder = Recorder(calls)
    with recorder.stage("ledger") as stage:
        clock["ms"] += 40
        stage.rows = 12
    with recorder.stage("decisions"):
        clock["ms"] += 100
        calls.append(call())
    clock["ms"] += 5
    log = recorder.run()
    assert [(s["stage"], s["ms"], s["rows"], len(s["calls"])) for s in log["stages"]] == [
        ("ledger", 40, 12, 0),
        ("decisions", 100, None, 1),
    ]
    assert (log["ms"], [c["model"] for c in log["calls"]]) == (145, ["haiku"])
    assert json.loads(json.dumps(log)) == log


def test_stage_that_raises_is_recorded_and_the_error_goes_on(clock):
    recorder = Recorder()
    with pytest.raises(KeyError), recorder.stage("sync"):
        clock["ms"] += 3
        raise KeyError("x")
    assert [(s["ok"], s["ms"]) for s in recorder.run()["stages"]] == [(False, 3)]
    with recorder.stage("sync"):  # a failed stage does not block the next one
        pass


def test_stages_do_not_nest():
    recorder = Recorder()
    with pytest.raises(ValueError, match="inside"), recorder.stage("a"), recorder.stage("b"):
        pass


# ---------------------------------------------------------------- summary


def one_run(ms, rows, *calls):
    stages = [{"stage": "decisions", "ms": ms, "rows": rows, "ok": True, "calls": list(calls)}]
    return {"ms": ms + 1, "stages": stages, "calls": list(calls)}


def test_summary_totals_and_spread():
    runs = [
        one_run(30, 5, call(), call(ok=False, cost_usd=0.02)),
        one_run(10, 5),
        one_run(20, 5, call()),
    ]
    s = summary(runs)
    assert s["runs"] == 3
    first = s["per_run"][0]
    assert (first["calls"], first["calls_failed"], first["cost_usd"]) == (2, 1, 0.03)
    assert (first["tokens_cache_read"], first["tokens_in"]) == (6, 12)
    stage = s["stages"]["decisions"]
    assert stage["spread"]["ms"] == {"runs": 3, "min": 10, "median": 20, "max": 30}
    assert stage["per_run"][1]["rows"] == 5
    assert s["spread"]["ms"] == {"runs": 3, "min": 11, "median": 21, "max": 31}


def test_stage_repeated_in_a_run_is_added_up_and_a_missing_one_is_none():
    twice = {"ms": 9, "stages": [*one_run(4, 1)["stages"], *one_run(5, 2)["stages"]], "calls": []}
    stage = summary([twice, {"ms": 1, "stages": [], "calls": []}])["stages"]["decisions"]
    assert (stage["per_run"][0]["ms"], stage["per_run"][0]["rows"]) == (9, 3)
    assert stage["per_run"][1] is None
    assert stage["spread"]["ms"]["runs"] == 1


def test_unknown_part_makes_the_total_unknown():
    total = summary([one_run(1, 1, call(), call(claude_ms=None))])["per_run"][0]
    assert (total["claude_ms"], total["api_ms"]) == (None, 160)


def test_summary_of_no_runs():
    assert summary([]) == {"runs": 0, "per_run": [], "spread": {}, "stages": {}}


def test_brl_only_with_a_rate_and_its_date():
    runs = [one_run(1, 1, call())]
    assert "brl" not in json.dumps(summary(runs))
    s = summary(runs, Rate(5.0, "2026-12-15"))
    assert s["per_run"][0]["cost_brl"] == 0.05
    assert s["rate"] == {"brl_per_usd": 5.0, "date": "2026-12-15"}
    for bad in (Rate(5.0, ""), Rate(0.0, "2026-12-15")):
        with pytest.raises(ValueError):
            summary(runs, bad)


# ---------------------------------------------------- times stay out of compared outputs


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
    user = root / "u9"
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
    store = sqlite3.connect(str(user / "store.sqlite"))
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
