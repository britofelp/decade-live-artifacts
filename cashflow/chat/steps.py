"""What the page did to answer one message, step by step: for the line shown while it works, and for
the log under the reply.

The request being answered has one Log, found through a context variable, so the modules that do the
work note their step without passing it around. With no log open (the benchmark, the command line)
every function here does nothing.

A log holds times, so it goes only beside the reply in the conversation, never in anything compared
or used as a key. What Claude wrote is kept as it came, with the references and masked names of the
prompt, also when the checks turned it down.

    with steps.watch(log):
        steps.on("reading")             # ends the step before it
        steps.reply(client.call(...))   # cost and words of the call this step made
"""

from __future__ import annotations

import contextlib
import contextvars
from collections.abc import Iterator, Mapping
from typing import Any

from cashflow.telemetry import now_ms
from cashflow.util import Json

KINDS = (
    "prepare",  # the month is loaded, and code looks for what it can settle alone
    "reading",  # a call: what is being asked
    "reading_again",  # the same question was read before
    "plan",  # what was understood is checked against the data
    "figures",  # worked out from the transactions
    "wording",  # a call: the answer in words, from those figures
    "wording_again",  # the same figures were put into words before
    "fallback",  # no text of the model passed the checks: code writes it
    "save",
)


class Log:
    def __init__(self) -> None:
        self._steps: list[Json] = []
        self._began = 0.0

    def on(self, kind: str) -> None:
        if kind not in KINDS:
            raise ValueError("no such step: %r" % kind)
        self.close()
        self._began = now_ms()
        self._steps.append({"step": kind})

    def note(self, **what: Any) -> None:
        if self._steps:
            self._steps[-1].update(what)

    def close(self) -> None:
        if self._steps and "ms" not in self._steps[-1]:
            self._steps[-1]["ms"] = round(now_ms() - self._began)

    def now(self) -> Json:
        """The step under way, for the page that waits: its name and which try it is, no data."""
        if not self._steps:
            return {}
        kind = self._steps[-1]["step"]
        return {"step": kind, "try": sum(s["step"] == kind for s in self._steps)}

    def done(self) -> list[Json]:
        self.close()
        return [dict(s) for s in self._steps]


_log: contextvars.ContextVar[Log | None] = contextvars.ContextVar("steps", default=None)


@contextlib.contextmanager
def watch(log: Log) -> Iterator[Log]:
    before = _log.set(log)
    try:
        yield log
    finally:
        _log.reset(before)


def on(kind: str) -> None:
    log = _log.get()
    if log:
        log.on(kind)


def note(**what: Any) -> None:
    log = _log.get()
    if log:
        log.note(**what)


def reply(r: Mapping[str, Any], turned_down: str | None = None) -> None:
    """The call this step made, and why its words were not used, if they were not."""
    note(
        model=r.get("model_id", ""),
        tokens_in=r.get("tokens_in", 0),
        tokens_out=r.get("tokens_out", 0),
        usd=r.get("cost_usd", 0.0),
        reply=r.get("text", ""),
        **({"error": r.get("error") or "failed"} if not r.get("ok") else {}),
        **({"turned_down": turned_down} if turned_down else {}),
    )
