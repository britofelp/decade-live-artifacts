"""What the engines of the conversation benchmark share: the stores, the model calls of one case,
and one turn's reply (benchmark/conversations/contract.py).

Two outcomes are added to the contract's: "not supported", a turn the engine cannot take by
construction, and "failed", no usable reply. The reply also keeps what the contract has no place
for: `said_by`, `error`, the engine's own form, and whether stored work was used again.
"""

from __future__ import annotations

import contextlib
import os
import re
import shutil
import sqlite3
import time
from decimal import Decimal
from typing import Any

from cashflow import llm
from cashflow.decide import decisions
from cashflow.rebuild import copy_store
from cashflow.web import texts, ui_data

from benchmark.adapters._shared import row_id
from benchmark.conversations.contract import Turn
from benchmark.paid import PaidCalls, total

Json = dict[str, Any]
NOT_SUPPORTED, FAILED = "not supported", "failed"


class Calls(PaidCalls):
    """Every model call of one case, stored raw. A resumed case starts over and replays them."""

    def __init__(self, folder: str, inner: Any) -> None:
        super().__init__(os.path.join(folder, "calls"), inner, None, None)


class Person:
    """One person in one case: the engine's memory. An engine overrides what it can do."""

    def __init__(self, engine: Engine, turn: Turn) -> None:
        self.engine, self.today, self.talk = engine, turn.today, turn.conversation
        self.export = turn.export_dir
        self.folder = os.path.join(turn.workdir, turn.user)
        self.calls = engine.calls[turn.workdir]

    def take(self, turn: Turn) -> Json:
        if turn.conversation != self.talk:
            self.talk = turn.conversation
            self.new_session()
        if turn.do == "month":
            self.today = turn.today
            self.move(turn)
            return made("done")
        if turn.do == "confirm":
            return self.confirm()
        return self.say(turn.text)

    def new_session(self) -> None:
        raise NotImplementedError

    def move(self, turn: Turn) -> None:
        raise NotImplementedError

    def confirm(self) -> Json:
        raise NotImplementedError

    def say(self, text: str) -> Json:
        raise NotImplementedError


class Engine:
    """`stores`: the prepared stores, one folder per person. `inner`: the model, or None to use only
    the replies already stored."""

    name = ""
    uses_model = True
    person: Any = Person

    def __init__(self, stores: str, inner: Any = None) -> None:
        self.stores, self.inner = stores, inner
        self.calls: dict[str, Calls] = {}
        self.people: dict[tuple[str, str], Any] = {}

    def reply(self, turn: Turn) -> Json:
        calls = self.calls.setdefault(turn.workdir, Calls(turn.workdir, self.inner))
        used, new, started = len(calls.used), len(calls.new), time.monotonic()
        who = turn.workdir, turn.user
        # nothing is caught here: a fault of an adapter stops the run, and is never scored as the
        # engine's answer. LimitReached goes up too: the case goes on when there is budget.
        if turn.do == "start":
            self.people[who] = self.person(self, turn)
            got = made("done")
        else:
            got = self.people[who].take(turn)
        wall = time.monotonic() - started
        asked, waited = total(calls.used[used:]), total(calls.new[new:])["model_seconds"]
        got["usage"] = {k: asked[k] for k in ("calls", "tokens_in", "tokens_out", "cost_usd")}
        # a replayed call counts the time it took when it was made
        got["usage"]["seconds"] = round(max(0.0, wall - waited) + asked["model_seconds"], 3)
        got["timeouts"] = asked["timeouts"]
        return got

    def store(self, user: str, today: str) -> str:
        """This person's prepared store with only what existed on that day."""
        folder = os.path.join(self.stores, user)
        path = os.path.join(folder, "until-%s.sqlite" % today)
        if not os.path.exists(path):
            with contextlib.closing(sqlite3.connect(os.path.join(folder, "store.sqlite"))) as whole:
                part = ui_data.as_of(whole, today)
            with (
                contextlib.closing(part),
                contextlib.closing(sqlite3.connect(path + ".tmp")) as out,
            ):
                part.backup(out)
                decisions.init(out)  # the log is append-only again
                out.commit()
            os.replace(path + ".tmp", path)
        return path

    def close(self, workdir: str) -> None:
        """Forget a finished case."""
        self.calls.pop(workdir, None)
        for who in [w for w in self.people if w[0] == workdir]:
            del self.people[who]


def made(outcome: str, text: str = "", **more: Any) -> Json:
    return {
        "outcome": outcome,
        "text": text,
        "figures": [],
        "rows_changed": None,
        "language": texts.language_of(text),
        **more,
    }


def ids(keys: Any) -> list[str]:
    return sorted({row_id(k) for k in keys})


def lay(store: str, path: str) -> None:
    """Put a fresh copy of a store at path."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    for end in ("", "-wal", "-shm"):
        with contextlib.suppress(FileNotFoundError):
            os.remove(path + end)
    copy_store(store, path)


def empty(folder: str) -> str:
    shutil.rmtree(folder, ignore_errors=True)
    os.makedirs(folder)
    return folder


MONEY = re.compile(r"([-−]\s?)?R\$\s?([-−]\s?)?(\d[\d.,]*)")


def amounts(text: Any) -> list[int]:
    """The amounts in a text, in cents, in order. The last mark is the decimal one when two digits
    follow it; both languages' ways of writing are read."""
    out = []
    for before, after, digits in MONEY.findall(str(text)):
        digits = digits.rstrip(".,")
        whole, cents = (
            (digits[:-3], digits[-2:]) if re.search(r"[.,]\d\d$", digits) else (digits, "00")
        )
        number = int(Decimal(re.sub(r"\D", "", whole) or 0)) * 100 + int(cents)
        out.append(-number if before or after else number)
    return out


class Capped(llm.ClaudeCodeClient):
    """The campaign's own hard limit, kept in its own file under a lock, in front of the project's
    shared one: several processes may ask at once."""

    def __init__(self, path: str, max_calls: int, max_cost: float, inner: Any) -> None:
        super().__init__(path, max_calls, max_cost)
        self.inner = inner

    def _send(self, model: str, system: str, prompt: str) -> Any:
        return self.inner.call(model, system, prompt)
