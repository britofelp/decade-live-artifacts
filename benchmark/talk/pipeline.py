"""The two engines of the first benchmark that have no conversation.

resolve_once: each payee decided once into the fixed categories. It can take one request: give a
payee another of those categories. It has no answer to a question.
rules_only: rules and code, never a model. It cannot read a message at all.

A turn they cannot take by construction is "not supported", with no model call. For resolve_once that
is a message with a question mark, or with none of the words the product itself knows a change by. Any
other message it has to ask the model about: if that turns out to be no such change, it refuses.
"""

from __future__ import annotations

import contextlib
import os
import sqlite3

from cashflow.chat import intent, pointing
from cashflow.decide import corrections, privacy

from benchmark.adapters.resolve_once import ENGINE as ResolveOnceAdapter
from benchmark.conversations.contract import NO_REPLY, NOT_SUPPORTED, Turn
from benchmark.talk.base import Engine, Json, Person, empty, ids, lay, made

ONLY = "This can only give a payee one of the existing categories."


class NoChat(Person):
    def new_session(self) -> None:
        pass

    def move(self, turn: Turn) -> None:
        pass

    def confirm(self) -> Json:
        return made(NOT_SUPPORTED)

    def say(self, text: str) -> Json:
        return made(NOT_SUPPORTED)


class OneCategory(NoChat):
    def __init__(self, engine: Engine, turn: Turn) -> None:
        super().__init__(engine, turn)
        self.user = turn.user
        self.path = os.path.join(empty(self.folder), "store.sqlite")
        lay(engine.store(turn.user, turn.today), self.path)
        self.preview: int | None = None
        self.took = False  # whether the last message was one it can take

    def open(self) -> sqlite3.Connection:
        privacy.load_holder(os.path.join(self.export, "customer_data.json"))
        return sqlite3.connect(self.path)

    def new_session(self) -> None:
        self.preview = None

    def say(self, text: str) -> Json:
        self.preview, self.took = None, False
        if "?" in text or not pointing.ACTS.search(intent.fold(text)):
            return made(NOT_SUPPORTED)
        self.took = True
        with contextlib.closing(self.open()) as store:
            got = corrections.propose(store, self.today, text, self.calls, questions=True)
            if got.get("code") == "invalid" and got["calls"]:  # the one retry every engine gets
                got = corrections.propose(store, self.today, text, self.calls, questions=True)
            store.commit()
            if got["status"] in ("question", "no_answer", "help"):  # read as no change at all
                return made("refusal", ONLY, read_as=got["status"])
            if got["status"] == "unclear":
                return made("question", "What do you mean?")
            if got["status"] == "which_one":
                names = [str(c["name"]) for c in got["candidates"]]
                return made("question", "\n".join([got["question"], *names]))
            if got["status"] != "proposed":
                return made("refusal", got["reason"])
            no = ResolveOnceAdapter().no_place_for(got)
            if no:
                corrections.discard(store, got["id"])
                return made("refusal", no)
        self.preview = got["id"]
        return made("preview", got["summary"], rows_changed=ids(got["keys"]))

    def confirm(self) -> Json:
        if self.preview is None:
            return made(NO_REPLY, error="nothing to confirm") if self.took else made(NOT_SUPPORTED)
        with contextlib.closing(self.open()) as store:
            done = corrections.confirm(store, self.preview)
            store.commit()
        self.preview = None
        if done["status"] != "confirmed":
            return made(NO_REPLY, error=done.get("reason", ""))
        return made("done")

    def move(self, turn: Turn) -> None:
        """The store of the later day, with the person's own corrections added to it."""
        with contextlib.closing(sqlite3.connect(self.path)) as old:
            mine = old.execute(
                "SELECT cut, kind, params, text FROM corrections ORDER BY id"
            ).fetchall()
        lay(self.engine.store(self.user, self.today), self.path)
        with contextlib.closing(sqlite3.connect(self.path)) as store:
            there = store.execute("SELECT cut, kind, params, text FROM corrections").fetchall()
            for cut, kind, params, text in mine:
                if (cut, kind, params, text) not in there:
                    store.execute(
                        "INSERT INTO corrections (cut, kind, params, text) VALUES (?,?,?,?)",
                        (cut, kind, params, text),
                    )
            store.commit()


class ResolveOnce(Engine):
    name = "resolve_once"
    person = OneCategory


class RulesOnly(Engine):
    name = "rules_only"
    uses_model = False
    person = NoChat
