"""This project's conversation, through the functions behind the page's own API: /api/chat,
/api/confirm, /api/clear-chat, and /api/page when a month arrives. A reply is recorded as the page
gets it. There is no second try that the page does not make.

What the page reuses (cashflow/chat/reuse.py) it keeps in the person's own copy of the store. Here
that copy is made new for each person, case and run, and outlives a new session, as on the page."""

from __future__ import annotations

import contextlib
import sqlite3
from typing import Any

from cashflow import paths
from cashflow.decide import corrections
from cashflow.web import server, texts, ui_data

from benchmark.adapters._shared import row_id
from benchmark.conversations.contract import NO_REPLY, Turn
from benchmark.conversations.scoring import amounts
from benchmark.paid import LimitReached
from benchmark.talk.base import Engine, Json, Person, empty, ids, lay, made

ONE = "1"  # the only person in these stores
OUTCOME = {
    "answer": "answer",
    "help": "help",
    "proposed": "preview",
    "which_one": "question",
    "refused": "refusal",
    "no_answer": "refusal",
}


GROUPS, ROWS = 12, 5  # lines of a view, and rows of a preview, that the page shows unopened


def view_lines(block: Json) -> list[str]:
    said = ui_data.brl_pt if block["money"] else str
    lines = [block["title"], block["filter"]]
    for g in block["groups"][:GROUPS]:
        lines.append("%s: %s" % (g["name"], "—" if g["value"] is None else said(g["value"])))
    return lines


def words(m: Json) -> list[str]:
    """What the page shows of a reply before anything is opened, from top to bottom (ui.html). The
    folded table of figures under an answer is not in it, nor are the page's fixed captions."""
    some = [m.get(k) for k in ("intro", "title", "text", "question", "reason", "next")]
    some += m.get("more") or []
    if m["status"] == "proposed":
        some += [m["moves"], m["replaces"], *(view_lines(m["block"]) if m.get("block") else [])]
        for x in m["lines"]:
            both = ui_data.brl_pt(x["before"]), ui_data.brl_pt(x["after"])
            some.append("%s: %s" % (x["name"], " → ".join(dict.fromkeys(both))))
        if m["rows_total"] <= ROWS:
            some += ["%s %s" % (r["name"], ui_data.brl_pt(r["cents"])) for r in m["rows"]]
    for c in m.get("candidates") or ():
        some.append(" · ".join(str(c[k]) for k in ("name", "facts") if c.get(k)))
    if m["status"] == "answer":
        some += [m["filter"], *m["limits"]]
        if m.get("reused"):
            some.append(m["reused"])
        if m.get("suggest"):
            some += view_lines(m["suggest"]["block"])
    some += m.get("examples") or []
    return [str(x) for x in some if x]


def unasked(page: Json) -> dict[str, str]:
    """What the page says by itself: its findings and the questions it has for the person, each under
    what makes it the same one next month."""
    out = {x["title"]: "%s. %s" % (x["title"], x["text"]) for x in page["insights"]}
    for q in page["questions"]["open"]:
        lines = [str(q[k]) for k in ("title", "facts", "why") if q.get(k)]
        out["question " + str(q.get("ref") or q.get("title"))] = "Asks: " + " ".join(lines)
    return out


class Page(Person):
    def __init__(self, engine: Engine, turn: Turn) -> None:
        super().__init__(engine, turn)
        self.folders = paths.under(empty(self.folder))
        self.main = self.folders.main(int(ONE))
        lay(engine.store(turn.user, turn.today), self.main)
        self.user = turn.user
        self.app = server.App(self.folders, "", self.export, client=self.calls, model="claude")
        self.known = set(unasked(self.app.page(ONE, self.today)))
        self.last: Json = {}  # the newest message, as the page's buttons have it

    def new_session(self) -> None:
        self.app.clear(ONE)
        self.last = {}

    def move(self, turn: Turn) -> Json:
        lay(self.engine.store(self.user, self.today), self.main)
        page = self.app.page(ONE, self.today)
        if page["cut"] != self.today or page["notice"]:
            raise RuntimeError("the page did not get the new month: %s" % page["notice"])
        now, before = unasked(page), self.known
        self.known = set(now)
        return {"all": list(now.values()), "new": [x for k, x in now.items() if k not in before]}

    def say(self, text: str) -> Json:
        try:
            self.last = self.app.chat(ONE, self.today, text)["chat"][-1]
        except ui_data.Refused as refused:  # the page shows it as an error
            return made("refusal", str(refused))
        except LimitReached:
            raise
        except Exception as broken:  # the page answers "something went wrong" (a 500)
            return made(NO_REPLY, error="%s: %s" % (type(broken).__name__, broken))
        return self.read(self.last)

    def confirm(self) -> Json:
        # the preview itself, or the view an answer offers to keep
        asked = (
            self.last if self.last.get("status") == "proposed" else self.last.get("suggest") or {}
        )
        if not asked.get("id"):
            return made(NO_REPLY, error="nothing to confirm")
        got = self.app.decide(ONE, asked["id"], asked["token"], True)
        if got["status"] == "proposed":  # something changed since: a new preview, nothing applied
            self.last = got
            return self.read(got)
        self.last = {}
        return made("done")

    def touched(self, proposal: int) -> list[str]:
        """Every row a preview is about: the page lists the first 30. Worked out again by the
        product's own code on a copy, so the page's store is not touched."""
        with contextlib.closing(sqlite3.connect(self.app._path(int(ONE)))) as store:
            copy = ui_data.as_of(store, self.today)
        with contextlib.closing(copy):
            return list(corrections.refresh(copy, proposal).get("keys") or ())

    def read(self, m: Json) -> Json:
        with texts.use(m.get("lang")):
            text = "\n".join(words(m))
        figures = [{"cents": c, "rows": None} for c in amounts(text)]
        changed = None
        if m["status"] == "answer":
            behind = self.app._with(ONE, m["cut"], lambda _, v: Behind(v, m["scope"]))
            figures = [{"cents": f["cents"], "rows": behind.rows(f["cents"])} for f in figures]
        elif m["status"] == "proposed" and m["kind"] in ("reclassify", "spread", "cancel"):
            changed = ids(self.touched(m["id"]))
        return made(
            OUTCOME.get(m["status"], NO_REPLY),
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
