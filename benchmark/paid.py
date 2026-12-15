"""Keeps every paid model reply on disk the moment it arrives, beside the step that asked for it.

<step folder>/calls/0001.json, 0002.json, ... A step that is stopped by a limit, a crash or
Ctrl-C loses its work folder, never these files: when it runs again, the same question gets the
stored reply, in the same order, for free. Only this step's own replies are used, so a repeated
step ("same_again", another run) is always asked anew.

Every call goes through prototype/llm.py's Client, which also keeps the project's shared budget.
"""

from __future__ import annotations

import datetime
import glob
import hashlib
import json
import os
import time
from typing import Any

from benchmark.contract import LimitReached

Json = dict[str, Any]


def folder_of(workdir: str) -> str:
    return os.path.join(os.path.dirname(os.path.abspath(workdir)), "calls")


def records(folder: str) -> list[Json]:
    out = []
    for path in sorted(glob.glob(os.path.join(folder, "*.json"))):
        with open(path, encoding="utf-8") as handle:
            out.append(json.load(handle))
    return out


def total(calls: list[Json]) -> Json:
    """`without_cost`: timed-out and interrupted calls. They report US$0, but were probably
    charged: cost is a floor."""
    return {
        "calls": len(calls),
        "tokens_in": sum(c["tokens_in"] for c in calls),
        "tokens_out": sum(c["tokens_out"] for c in calls),
        "cost_usd": round(sum(c["cost_usd"] for c in calls), 6),
        "model_seconds": round(sum(c["seconds"] for c in calls), 1),
        "timeouts": sum(c["error"] == "timeout" for c in calls),
        "without_cost": sum(c["error"] in ("timeout", "interrupted") for c in calls),
    }


class PaidCalls:
    """A model client: call(model, system, prompt) -> reply, as llm.Client. inner=None: only
    stored replies."""

    def __init__(
        self,
        folder: str,
        inner: Any,
        calls_left: int | None,
        cost_left: float | None,
        reserve: float = 0.0,
    ) -> None:
        """reserve: what one call may cost. A call starts only if that still fits in cost_left."""
        self.folder, self.inner, self.calls_left, self.cost_left = (
            folder,
            inner,
            calls_left,
            cost_left,
        )
        self.reserve = reserve
        self.stored = records(folder)
        self.asked: dict[str, int] = {}
        self.used: list[Json] = []  # what this step's answer rests on
        self.new: list[Json] = []  # paid for now

    def call(self, model: str, system: str, prompt: str) -> Json:
        sha = hashlib.sha256("|".join((model, system, prompt)).encode()).hexdigest()
        turn = self.asked.get(sha, 0)
        self.asked[sha] = turn + 1
        same = [
            r
            for r in self.stored
            if r["sha256"] == sha and r["error"] not in ("interrupted", "no answer")
        ]
        if turn < len(same):
            self.used.append(same[turn])
            return dict(same[turn])
        self.check_limits()
        path = os.path.join(self.folder, "%04d.json" % (len(records(self.folder)) + 1))
        record: Json = {
            "sha256": sha,
            "model": model,
            "prompt_chars": len(system) + len(prompt),
            "ok": False,
            "text": "",
            "error": "interrupted",
            "model_id": model,
            "tokens_in": 0,
            "tokens_out": 0,
            "cost_usd": 0.0,
            "seconds": 0.0,
            "date": datetime.date.today().isoformat(),
        }
        self.write(path, record)  # if the process dies while the model works, the call still counts
        started = time.monotonic()
        try:
            reply = self.inner.call(model, system, prompt)
        except Exception as refused:
            os.remove(path)  # raised before anything was sent: the shared budget said no
            if type(refused).__name__ == "BudgetExceeded":
                raise LimitReached("the project's shared budget: %s" % refused) from None
            raise
        record.update(reply, seconds=round(time.monotonic() - started, 1))
        outage = not record["ok"] and record["error"] != "timeout" and not record["tokens_out"]
        if outage:
            record["error"] = "no answer"
        self.write(path, record)
        self.new.append(record)
        if (
            outage
        ):  # no login, no network, usage limit: not the engine's answer, so never scored as one
            self.inner.down = True
            raise LimitReached(
                "the model could not be reached (%s)" % (reply.get("error") or "no reason given")
            )
        self.used.append(record)
        return record

    def check_limits(self) -> None:
        if self.inner is None:
            raise LimitReached("needs a model call, and the model is off")
        if getattr(self.inner, "down", False):
            raise LimitReached("the model could not be reached earlier in this command")
        if self.calls_left is not None and len(self.new) >= self.calls_left:
            raise LimitReached("call limit")
        spent = sum(c["cost_usd"] for c in self.new)
        if self.cost_left is not None and spent + self.reserve > self.cost_left:
            raise LimitReached(
                "cost limit: US$%.4f left, one call may cost US$%.2f"
                % (self.cost_left - spent, self.reserve)
            )

    @staticmethod
    def write(path: str, record: Json) -> None:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path + ".tmp", "w", encoding="utf-8") as handle:
            json.dump(record, handle, ensure_ascii=False, indent=1, sort_keys=True)
        os.replace(path + ".tmp", path)

    def usage(self, wall_seconds: float) -> Json:
        """For the contract. A replayed reply counts its original cost and time: it is what
        the step takes."""
        all_, new = total(self.used), total(self.new)
        own = max(0.0, wall_seconds - new["model_seconds"])
        return {
            **{
                k: all_[k]
                for k in (
                    "calls",
                    "tokens_in",
                    "tokens_out",
                    "cost_usd",
                    "timeouts",
                    "without_cost",
                )
            },
            "seconds": round(own + all_["model_seconds"], 3),
        }
