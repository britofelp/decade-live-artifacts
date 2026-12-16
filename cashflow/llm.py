"""One model client interface, two implementations (decisions D-004 and D-013 in
docs/decisions.md).

Every call, including a failed one or a retry, goes through Client.call and is counted there, so "0
calls" is a measurement. tokens_in = input + cache creation + cache read tokens. cost_usd =
total_cost_usd as reported by Claude Code: list price, including Claude Code's own prompt overhead.
Client.records keeps the time, tokens and cost of every call; times belong in the run log only.
"""

from __future__ import annotations

import contextlib
import fcntl
import json
import os
import subprocess
import tempfile
from collections.abc import Iterator
from typing import Any, Protocol, TypedDict, cast

from cashflow.telemetry import CallRecord, now_ms

COST_NOTE = (
    "total_cost_usd as reported by Claude Code: list price, includes Claude Code prompt overhead"
)
TIMEOUT_S = 240


class Reply(TypedDict):
    """What every call returns. ok is False when there is no usable text; error then says why."""

    ok: bool
    text: str
    error: str
    model_id: str
    tokens_in: int
    tokens_out: int
    cost_usd: float
    ms: float  # wall clock of the call, measured here
    claude_ms: int | None  # Claude Code's duration_ms and duration_api_ms; None if not reported
    api_ms: int | None
    tokens_new: int | None  # the parts of tokens_in; None if the client does not split it
    tokens_cache_write: int | None
    tokens_cache_read: int | None


class PartialReply(TypedDict, total=False):
    """What an implementation sets; Client.call fills in the rest."""

    ok: bool
    text: str
    error: str
    model_id: str
    tokens_in: int
    tokens_out: int
    cost_usd: float
    claude_ms: int | None  # Claude Code's duration_ms and duration_api_ms; None if not reported
    api_ms: int | None
    tokens_new: int | None  # the parts of tokens_in; None if the client does not split it
    tokens_cache_write: int | None
    tokens_cache_read: int | None


class Stats(TypedDict):
    """Running totals of one client. calls is per model name asked for."""

    calls: dict[str, int]
    tokens_in: int
    tokens_out: int
    cost_usd: float


class Budget(TypedDict):
    """The running total on disk, across users and runs."""

    calls: int
    cost_usd: float
    tokens_in: int
    tokens_out: int


class BudgetExceeded(Exception):
    """Raised before a call that could cross the cap. Stops the run; nothing is decided."""


class Caller(Protocol):
    """Whatever answers a call the way a Client does."""

    def call(self, model: str, system: str, prompt: str) -> Reply: ...


class Client:
    """Counts every call. Subclasses implement _send."""

    gives_up = True  # after a failed call, a run of many months asks no more

    def __init__(self) -> None:
        self.stats: Stats = {"calls": {}, "tokens_in": 0, "tokens_out": 0, "cost_usd": 0.0}
        self.records: list[CallRecord] = []

    def call(self, model: str, system: str, prompt: str) -> Reply:
        """Ask once. Never raises on a bad reply; may raise BudgetExceeded before asking."""
        self._before()
        self.stats["calls"][model] = self.stats["calls"].get(model, 0) + 1
        start = now_ms()
        sent = self._send(model, system, prompt)
        ms = round(now_ms() - start, 3)
        r: Reply = {
            "ok": sent.get("ok", False),
            "text": sent.get("text", ""),
            "error": sent.get("error", ""),
            "model_id": sent.get("model_id", model),
            "tokens_in": sent.get("tokens_in", 0),
            "tokens_out": sent.get("tokens_out", 0),
            "cost_usd": sent.get("cost_usd", 0.0),
            "ms": ms,
            "claude_ms": sent.get("claude_ms"),
            "api_ms": sent.get("api_ms"),
            "tokens_new": sent.get("tokens_new"),
            "tokens_cache_write": sent.get("tokens_cache_write"),
            "tokens_cache_read": sent.get("tokens_cache_read"),
        }
        self.records.append(
            {
                "model": model,
                "model_id": r["model_id"],
                "ok": r["ok"],
                "error": r["error"],
                "ms": r["ms"],
                "claude_ms": r["claude_ms"],
                "api_ms": r["api_ms"],
                "tokens_new": r["tokens_new"],
                "tokens_cache_write": r["tokens_cache_write"],
                "tokens_cache_read": r["tokens_cache_read"],
                "tokens_in": r["tokens_in"],
                "tokens_out": r["tokens_out"],
                "cost_usd": r["cost_usd"],
            }
        )
        self.stats["tokens_in"] += r["tokens_in"]
        self.stats["tokens_out"] += r["tokens_out"]
        self.stats["cost_usd"] += r["cost_usd"]
        self._after(r)
        return r

    def snapshot(self) -> Stats:
        """A copy of the totals so far, to measure what a step spent."""
        return cast(Stats, json.loads(json.dumps(self.stats)))

    def _before(self) -> None:
        """Hook: refuse the call by raising."""

    def _after(self, reply: Reply) -> None:
        """Hook: record what the call cost."""

    def _send(self, model: str, system: str, prompt: str) -> PartialReply:
        raise NotImplementedError


class FakeClient(Client):
    """Replies from a fixture: {"raw": [texts served first, in order], "low": [descriptors Haiku is
    unsure of], "medium": [descriptors with a medium answer], "labels": {descriptor: label},
    "default": label, "default_in": label of money in}. Reads the items the prompt carries; keeps
    prompts for tests."""

    def __init__(self, fixture: str | dict[str, Any]) -> None:
        super().__init__()
        if isinstance(fixture, str):
            with open(fixture, encoding="utf-8") as f:
                fx: dict[str, Any] = json.load(f)
        else:
            fx = fixture
        self.fx = fx
        self.raw: list[str] = list(fx.get("raw", []))
        self.received: str = fx.get("default_in", "unknown")  # a spending label would be invalid
        self.prompts: list[str] = []

    def _send(self, model: str, system: str, prompt: str) -> PartialReply:
        self.prompts.append(system + "\n" + prompt)
        if self.raw:
            text = self.raw.pop(0)
        else:
            out = []
            for it in json.loads(prompt[prompt.index("[") :]):
                d = it.get("descriptor", "")
                other = self.fx["default"] if it.get("direction") != "in" else self.received
                low = d in self.fx.get("low", []) and (
                    model == "haiku" or d in self.fx.get("low_sonnet", [])
                )
                out.append(
                    {
                        "i": it["i"],
                        "label": self.fx.get("labels", {}).get(d, other),
                        "confidence": "low"
                        if low
                        else "medium"
                        if d in self.fx.get("medium", [])
                        else "high",
                        "reason": "fixture",
                    }
                )
            text = json.dumps({"items": out})
        return {
            "ok": True,
            "text": text,
            "model_id": "fake-" + model,
            "tokens_in": 10,
            "tokens_new": 10,
            "tokens_cache_write": 0,
            "tokens_cache_read": 0,
            "tokens_out": 5,
        }


class ClaudeCodeClient(Client):
    """Headless Claude Code on the user's login. budget_path keeps a running total across
    users and runs."""

    def __init__(
        self,
        budget_path: str,
        max_calls: int = 2800,
        max_cost: float = 15.0,
        timeout: float = TIMEOUT_S,
    ) -> None:
        super().__init__()
        self.budget_path, self.max_calls, self.max_cost = budget_path, max_calls, max_cost
        self.timeout = timeout
        self.cwd = tempfile.mkdtemp(prefix="decade-llm-")  # empty, outside the repo

    @contextlib.contextmanager
    def _shared(self) -> Iterator[Budget]:
        """The total, read and written back under a lock: several processes share this file. The
        whole file is replaced at once, so a reader never sees half of it."""
        with open(self.budget_path + ".lock", "w", encoding="utf-8") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)  # freed when the file closes, also if we die
            spent: Budget = {"calls": 0, "cost_usd": 0.0, "tokens_in": 0, "tokens_out": 0}
            if os.path.exists(self.budget_path):
                with open(self.budget_path, encoding="utf-8") as f:
                    spent = cast(Budget, json.load(f))
            yield spent
            with open(self.budget_path + ".tmp", "w", encoding="utf-8") as f:
                json.dump(spent, f, sort_keys=True)
            os.replace(self.budget_path + ".tmp", self.budget_path)

    def _before(self) -> None:
        """Takes the call from the limit before asking, so two processes cannot both take the last
        one, and a process that dies while the model works has still counted it."""
        with self._shared() as s:
            if s["calls"] >= self.max_calls or s["cost_usd"] >= self.max_cost:
                raise BudgetExceeded(
                    "model budget reached: %d calls, US$%.2f" % (s["calls"], s["cost_usd"])
                )
            s["calls"] += 1

    def _after(self, reply: Reply) -> None:
        with self._shared() as s:
            s["cost_usd"] += reply["cost_usd"]
            s["tokens_in"] += reply["tokens_in"]
            s["tokens_out"] += reply["tokens_out"]

    def _send(self, model: str, system: str, prompt: str) -> PartialReply:
        cmd = [
            "claude",
            "-p",
            "--model",
            model,
            "--output-format",
            "json",
            "--system-prompt",
            system,
            "--tools",
            "",
            "--setting-sources",
            "",
            "--strict-mcp-config",
            "--no-session-persistence",
        ]
        try:
            p = subprocess.run(  # noqa: S603 - fixed command, no shell; the prompt goes to stdin
                cmd,
                input=prompt,
                capture_output=True,
                cwd=self.cwd,
                text=True,
                timeout=self.timeout,
                env=dict(os.environ, DISABLE_OMC="1"),
            )
            d = json.loads(p.stdout)
        except subprocess.TimeoutExpired:
            return {"error": "timeout"}
        except (OSError, ValueError) as e:
            return {"error": type(e).__name__}
        if not isinstance(d, dict):
            return {"error": "unexpected output shape"}
        u = d.get("usage") or {}
        new = int(u.get("input_tokens") or 0)
        cache_write = int(u.get("cache_creation_input_tokens") or 0)
        cache_read = int(u.get("cache_read_input_tokens") or 0)
        bad = bool(d.get("is_error")) or not isinstance(d.get("result"), str)
        used = d.get("modelUsage") or {}
        return {
            "ok": not bad,
            "text": d["result"] if not bad else "",
            "error": "is_error" if bad else "",
            "model_id": "+".join(sorted(used)) or model,
            "tokens_in": new + cache_write + cache_read,
            "tokens_new": new,
            "tokens_cache_write": cache_write,
            "tokens_cache_read": cache_read,
            "tokens_out": int(u.get("output_tokens") or 0),
            "cost_usd": float(d.get("total_cost_usd") or 0.0),
            "claude_ms": d.get("duration_ms"),
            "api_ms": d.get("duration_api_ms"),
        }
