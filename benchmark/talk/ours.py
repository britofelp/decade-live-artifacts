"""This project's conversation, through the functions behind the page's own API: /api/chat,
/api/confirm, /api/clear-chat, and /api/page when a month arrives. A reply is recorded as the page
gets it. There is no second try that the page does not make."""

from __future__ import annotations

import contextlib
import os
import sqlite3
from typing import Any

from cashflow import paths
from cashflow.decide import corrections
from cashflow.web import server, ui_data

from benchmark.adapters._shared import row_id
from benchmark.conversations.contract import Turn
from benchmark.paid import LimitReached
from benchmark.talk.base import FAILED, Engine, Json, Person, amounts, empty, ids, lay, made

ONE = "1"  # the only person in these stores
OUTCOME = {
    "answer": "answer",
    "help": "help",
    "proposed": "preview",
    "which_one": "question",
    "refused": "refusal",
    "no_answer": "refusal",
}


def words(m: Json) -> list[str]:
    """The sentences of a reply, in the order the page shows them."""
    out = []
    for key in ("intro", "title", "text", "question", "reason"):
        if isinstance(m.get(key), str) and m[key] and m[key] not in out:
            out.append(m[key])
    for key in ("more", "limits"):
        out += [s for s in m.get(key) or () if isinstance(s, str)]
    return out + [
        " · ".join(str(c[k]) for k in ("name", "facts") if c.get(k))
        for c in m.get("candidates") or ()
    ]


class Page(Person):
    def __init__(self, engine: Engine, turn: Turn) -> None:
        super().__init__(engine, turn)
        self.folders = paths.under(empty(self.folder))
        self.main = self.folders.main(int(ONE))
        lay(engine.store(turn.user, turn.today), self.main)
        self.user = turn.user
        self.app = server.App(self.folders, "", self.export, client=self.calls, model="claude")
        self.app.page(ONE, self.today)
        self.last: Json = {}  # the newest message, as the page's buttons have it

    def new_session(self) -> None:
        self.app.clear(ONE)
        self.last = {}

    def move(self, turn: Turn) -> None:
        lay(self.engine.store(self.user, self.today), self.main)
        page = self.app.page(ONE, self.today)
        if page["cut"] != self.today or page["notice"]:
            raise RuntimeError("the page did not get the new month: %s" % page["notice"])

    def say(self, text: str) -> Json:
        try:
            self.last = self.app.chat(ONE, self.today, text)["chat"][-1]
        except ui_data.Refused as refused:  # the page shows it as an error
            return made("refusal", str(refused))
        except LimitReached:
            raise
        except Exception as broken:  # the page answers "something went wrong" (a 500)
            return made(FAILED, error="%s: %s" % (type(broken).__name__, broken))
        return self.read(self.last)

    def confirm(self) -> Json:
        # the preview itself, or the view an answer offers to keep
        asked = (
            self.last if self.last.get("status") == "proposed" else self.last.get("suggest") or {}
        )
        if not asked.get("id"):
            return made(FAILED, error="nothing to confirm")
        got = self.app.decide(ONE, asked["id"], asked["token"], True)
        if got["status"] == "proposed":  # something changed since: a new preview, nothing applied
            self.last = got
            return self.read(got)
        self.last = {}
        return made("done")

    def touched(self, proposal: int) -> list[str]:
        """Every row a preview is about: the page lists the first 30. Worked out again by the
        product's own code on a copy, so the page's store is not touched."""
        path = os.path.join(self.folders.page, "u" + ONE, "store.sqlite")
        with contextlib.closing(sqlite3.connect(path)) as store:
            copy = ui_data.as_of(store, self.today)
        with contextlib.closing(copy):
            return list(corrections.refresh(copy, proposal).get("keys") or ())

    def read(self, m: Json) -> Json:
        text = "\n".join(words(m))
        figures: list[Json] = []
        changed = None
        if m["status"] == "answer":
            behind = self.app._with(ONE, m["cut"], lambda _, v: Behind(v, m["scope"]))
            # the page does not mark which amounts are the answer: all, as they are read
            shown = amounts(m.get("text"))
            shown += [
                c for x in m.get("numbers") or () for c in amounts(x["value"]) if c not in shown
            ]
            figures = [{"cents": c, "rows": behind.rows(c)} for c in shown]
        elif m["status"] == "proposed":
            block = m.get("block")
            if block and block["money"]:
                figures = [
                    {"cents": g["value"], "rows": None}
                    for g in block["groups"]
                    if g["value"] is not None
                ]
            else:
                figures = [{"cents": x["after"], "rows": None} for x in m["lines"]]
            if m["kind"] in ("reclassify", "spread", "cancel"):
                changed = ids(self.touched(m["id"]))
        return made(
            OUTCOME.get(m["status"], FAILED),
            text,
            figures=figures,
            rows_changed=changed,
            page=m,  # everything the page was given: nothing is lost in this translation
        )


class Behind:
    """What opens under an answer (/api/detail): the rows of the whole answer, of one of its months,
    of its monthly average, or one row. A figure that is none of these has no rows of its own."""

    def __init__(self, v: Any, scope: str) -> None:
        parts = [(m, {"id": row_id(e["key"]), "cents": c}) for e, m, c in v.parts_of(scope)]
        complete = [x for x in parts if x[0] in v.complete]
        self.groups = [([r for _, r in parts], 1)]
        self.groups += [([r for m, r in parts if m == x], 1) for x in sorted({m for m, _ in parts})]
        for months in (v.window, v.complete):
            if months:
                self.groups.append(([r for m, r in complete if m in months], len(months)))
        self.groups += [([r], 1) for _, r in parts]

    def rows(self, cents: int) -> list[Json] | None:
        for rows, over in self.groups:
            if rows and round(sum(r["cents"] for r in rows) / over) == abs(cents):
                return rows
        return None


class ENGINE(Engine):
    name = "ours"
    person = Page
