"""Time, tokens and cost of model calls and pipeline stages, for the run log and the benchmark.

Nothing here may enter an output that is compared byte for byte (ledger.json, analysis.json, the
pages, the reports, prose cache keys): times differ on every run. A run record goes to ledger.jsonl
or a benchmark file only.

    recorder = Recorder(client.records)     # or Recorder() when no model is used
    with recorder.stage("ledger") as stage:
        stage.rows = len(build_the_ledger())
    log = recorder.run()                    # one run, ready for json.dumps
    summary([log, other_log])               # totals per run and stage; min, median, max over runs
"""

from __future__ import annotations

import datetime
import statistics
import time
from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from typing import NamedTuple, Optional, TypedDict, Union


class CallRecord(TypedDict):
    """One model call. None means not reported, which is not the same as zero."""

    model: str  # as asked for, e.g. "haiku"
    model_id: str  # as reported
    ok: bool
    error: str
    ms: float  # wall clock, measured here
    claude_ms: int | None  # Claude Code's duration_ms: its whole turn
    api_ms: int | None  # Claude Code's duration_api_ms: waiting for the model
    tokens_new: int | None
    tokens_cache_write: int | None
    tokens_cache_read: int | None
    tokens_in: int  # the three above, added up
    tokens_out: int
    cost_usd: float


class StageRecord(TypedDict):
    stage: str
    ms: float
    rows: int | None
    ok: bool  # False when the stage raised
    calls: list[CallRecord]


class RunRecord(TypedDict):
    ms: float  # from the Recorder's creation, so it can exceed the sum of the stages
    stages: list[StageRecord]
    calls: list[CallRecord]  # every call of the run, inside a stage or not


class Rate(NamedTuple):
    """An exchange rate the caller looked up, and the day it is from (YYYY-MM-DD)."""

    brl_per_usd: float
    date: str


Number = Union[int, float]
Totals = dict[str, Optional[Number]]


class Spread(TypedDict):
    """Over the runs that have the value; runs says how many that is."""

    runs: int
    min: Number
    median: Number
    max: Number


class StageSummary(TypedDict):
    per_run: list[Totals | None]  # None where a run did not have the stage
    spread: dict[str, Spread]


class _Summary(TypedDict):
    runs: int
    per_run: list[Totals]
    spread: dict[str, Spread]
    stages: dict[str, StageSummary]


class Summary(_Summary, total=False):
    rate: dict[str, str | float]  # only when the caller gave one


@dataclass
class Stage:
    """Handed to the with block, which sets rows when it knows the count."""

    rows: int | None = None


def now_ms() -> float:
    """A clock for measuring durations, in milliseconds. Its zero means nothing."""
    return time.perf_counter() * 1000


class Recorder:
    """Times the stages of one run and notes the model calls each one made.

    calls is a list that grows as calls are made, such as llm.Client.records; calls already in it
    belong to an earlier run and are left out.
    """

    def __init__(self, calls: Sequence[CallRecord] = ()) -> None:
        self._calls = calls
        self._first_call = len(calls)
        self._start = now_ms()
        self._stages: list[StageRecord] = []
        self._open: str | None = None

    @contextmanager
    def stage(self, name: str) -> Iterator[Stage]:
        """Time one named stage. A name may repeat; stages may not nest, or time would be counted
        twice. A stage that raises is recorded too, and the exception goes on."""
        if self._open is not None:
            raise ValueError("stage %r starts inside %r" % (name, self._open))
        self._open = name
        stage, ok = Stage(), False
        first, start = len(self._calls), now_ms()
        try:
            yield stage
            ok = True
        finally:
            self._open = None
            self._stages.append(
                {
                    "stage": name,
                    "ms": round(now_ms() - start, 3),
                    "rows": stage.rows,
                    "ok": ok,
                    "calls": list(self._calls[first:]),
                }
            )

    def run(self) -> RunRecord:
        """The run so far, as plain data."""
        return {
            "ms": round(now_ms() - self._start, 3),
            "stages": list(self._stages),
            "calls": list(self._calls[self._first_call :]),
        }


def _sum(values: Sequence[Number | None]) -> Number | None:
    """None if any part is unknown: a partial sum would read as a complete one."""
    known = [v for v in values if v is not None]
    return sum(known) if len(known) == len(values) else None


def _totals(
    ms: float, rows: Sequence[int | None], calls: Sequence[CallRecord], rate: Rate | None
) -> Totals:
    cost = sum(c["cost_usd"] for c in calls)
    out: Totals = {
        "ms": round(ms, 3),
        "rows": _sum(rows) if rows else None,
        "calls": len(calls),
        "calls_failed": sum(1 for c in calls if not c["ok"]),
        "call_ms": round(sum(c["ms"] for c in calls), 3),
        "claude_ms": _sum([c["claude_ms"] for c in calls]),
        "api_ms": _sum([c["api_ms"] for c in calls]),
        "tokens_new": _sum([c["tokens_new"] for c in calls]),
        "tokens_cache_write": _sum([c["tokens_cache_write"] for c in calls]),
        "tokens_cache_read": _sum([c["tokens_cache_read"] for c in calls]),
        "tokens_in": sum(c["tokens_in"] for c in calls),
        "tokens_out": sum(c["tokens_out"] for c in calls),
        "cost_usd": round(cost, 6),
    }
    if rate:
        out["cost_brl"] = round(cost * rate.brl_per_usd, 6)
    return out


def _spread(per_run: Sequence[Totals | None]) -> dict[str, Spread]:
    present = [t for t in per_run if t is not None]
    out: dict[str, Spread] = {}
    for name in present[0] if present else {}:
        values = [v for v in (t[name] for t in present) if v is not None]
        if values:
            out[name] = {
                "runs": len(values),
                "min": min(values),
                "median": statistics.median(values),
                "max": max(values),
            }
    return out


def summary(runs: Sequence[RunRecord], rate: Rate | None = None) -> Summary:
    """Totals per run and per stage, with min, median and max over the runs.

    Cost is in US$. It is also given in BRL only when the caller passes a rate, which is then
    repeated in the result with its date; there is no default and nothing is looked up.
    """
    if rate:
        datetime.date.fromisoformat(rate.date)  # raises if the day is missing or not a date
        if rate.brl_per_usd <= 0:
            raise ValueError("the rate must be positive")
    per_run = [_totals(r["ms"], [], r["calls"], rate) for r in runs]
    stages: dict[str, StageSummary] = {}
    for name in dict.fromkeys(s["stage"] for r in runs for s in r["stages"]):
        totals: list[Totals | None] = []
        for r in runs:
            found = [s for s in r["stages"] if s["stage"] == name]
            calls = [c for s in found for c in s["calls"]]
            totals.append(
                _totals(sum(s["ms"] for s in found), [s["rows"] for s in found], calls, rate)
                if found
                else None
            )
        stages[name] = {"per_run": totals, "spread": _spread(totals)}
    out: Summary = {
        "runs": len(runs),
        "per_run": per_run,
        "spread": _spread(per_run),
        "stages": stages,
    }
    if rate:
        out["rate"] = {"brl_per_usd": rate.brl_per_usd, "date": rate.date}
    return out
