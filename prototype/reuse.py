"""Judgment already made is used again instead of asked for again.

A question costs two model calls: one to read it into a plan, one to word the answer. Both results
are stored in the person's own copy of the store when the checks accept them:

- readings: the plan of a question, under the message, the language, the prompt and what the model
  read beside it (see corrections._propose). Payees are kept by their own key, never by the refs of
  one call. On use, code checks the plan again as if the model had just sent it.
- wordings: the text of an answer, under the exact facts it was written from, the plan, the language
  and the prompt. On use, the text goes through the same checks against the facts of today.

No figure is ever taken from here: code computes the facts first, and a text is found only if they
are the same. Requests that change something are never stored, and neither is a failure. The rows
cannot be changed or deleted. They belong to the copy: emptying the conversation keeps them, going
back to the original data sets them aside with the rest, and undoing that brings them back.
"""

from __future__ import annotations

import hashlib
import json
import re
import sqlite3
import unicodedata
from collections.abc import Iterable, Mapping
from typing import Any

import intent
import texts

TABLES = {
    "readings": "key TEXT NOT NULL, month TEXT NOT NULL, reply TEXT NOT NULL",
    "wordings": "key TEXT NOT NULL, text TEXT NOT NULL",
    "reused": "kind TEXT NOT NULL",
}
# Words that lean on what was said before, beyond those of intent.FOLLOWS.
LEANS = re.compile(
    r"\b(isso|isto|aquilo|aquel[ea]s?|ess[ea]s?|est[ea]s?|dess[ea]s?|dest[ea]s?|naquel[ea]s?|del[ea]s?"
    r"|mesm[oa]s?|outr[oa]s?|anterior(es)?|tambem|it|its|this|that|these|those|them|they|same"
    r"|other|others|previous|also|too|again|de novo|seguintes?|proxim[oa]s?|next|more|mais)\b"
)
# "gastei com alimentação": spent, paid or received, and on what. A period or a total is no subject.
SUBJECT = re.compile(
    r"\b(?:gast\w*|pag\w*|receb\w*|compr\w*|spen[dt]\w*|pa(?:y|id)\w*|receive\w*|bought|buy)\b.*?"
    r"\b(?:com|em|de|do|da|no|na|nos|nas|on|from|to|at|for|in)\s+"
    r"(?:o |a |os |as |the |my )?([a-z]{4,})"
)
NO_SUBJECT = re.compile(
    r"total|tudo|geral|media|average|everything|all|mes(es)?|months?|year|todos?|todas?|cada|each|"
    + "|".join(map(re.escape, sorted(intent.MONTHS)))
)
# A period said without a month's name still moves with the calendar.
TIMED = re.compile(
    r"\d|\b(hoje|ontem|agora|atual|atualmente|recente(s|mente)?|ultim[oa]s?|passad[oa]s?|semanas?|dias?"
    r"|ano|anos|trimestre|semestre|today|yesterday|now|current(ly)?|recent(ly)?|last|past|weeks?|days?"
    r"|years?|quarter)\b"
)
YES_NO = re.compile(r"(^|[.!?:;]\s+)\W*(sim|nao|yes|no|correto|certo|exato|correct|right)\b")


def same(text: str) -> str:
    """The message without case, accents, extra spaces and final punctuation, and nothing more."""
    bare = "".join(c for c in unicodedata.normalize("NFD", text) if not unicodedata.combining(c))
    return re.sub(r"[\s.!?…]+$", "", " ".join(bare.casefold().split()))


def category_words(text: str) -> set[str]:
    """The words of the message that name a category, in either language of the page."""
    names = {
        k[4:]: " ".join(t[k] for t in texts.TEXTS.values())
        for k in texts.TEXTS["pt"]
        if k.startswith("cat.")
    }
    words = set(re.findall(r"[a-z]+", intent.fold(text)))
    return {w for w in words if intent.categories(w, [[w]], names)}


def leans(text: str) -> bool:
    t = intent.fold(text)
    return bool(intent.FOLLOWS.search(t) or LEANS.search(t))


def stands_alone(text: str, named: bool) -> bool:
    """Whether the message itself says what it is about. named: a payee or a category."""
    said = [m.group(1) for m in SUBJECT.finditer(intent.fold(text))]
    subject = any(not NO_SUBJECT.fullmatch(w) for w in said)
    return (named or subject or bool(intent.topics(text))) and not leans(text)


def before(text: str, turns: list[dict[str, Any]], named: bool) -> list[Any]:
    """The earlier turns a reading depended on: none when the message stands alone."""
    if stands_alone(text, named):
        return []
    turns = list(turns)
    while turns and not leans(text) and same(turns[-1]["shown"]) == same(text):
        turns.pop()  # asked twice in a row: the first time it had the same context
    return [[t["shown"], t["status"], t["cut"], t["args"]] for t in turns]


def timed(text: str, plan: Mapping[str, Any]) -> bool:
    """Whether a reading holds for its month only."""
    p = plan["view"]
    dated = plan.get("month") or {"from", "to", "first_day", "last_day", "type"} & set(p)
    return bool(dated or intent.named_months(text) or TIMED.search(intent.fold(text)))


def swap(reply: Mapping[str, Any], names: Mapping[str, str]) -> dict[str, Any] | None:
    """The plan with its payees under other names (refs for keys, or back), or None."""
    f = reply.get("filter")
    refs = f.get("refs") if isinstance(f, dict) else None
    if refs is None:
        return dict(reply)
    if not isinstance(refs, list) or not all(isinstance(x, str) and x in names for x in refs):
        return None
    return dict(reply, filter=dict(f or {}, refs=[names[x] for x in refs]))


def init(conn: sqlite3.Connection) -> None:
    for t, columns in TABLES.items():
        conn.execute(
            "CREATE TABLE IF NOT EXISTS %s (id INTEGER PRIMARY KEY, cut TEXT NOT NULL, %s)"
            % (t, columns)
        )
        for op in ("UPDATE", "DELETE"):
            conn.execute(
                "CREATE TRIGGER IF NOT EXISTS %s_no_%s BEFORE %s ON %s "
                "BEGIN SELECT RAISE(ABORT, '%s is append-only'); END" % (t, op.lower(), op, t, t)
            )


def carry(old: sqlite3.Connection, new: sqlite3.Connection) -> None:
    """Take everything kept in one copy to another made for the same person."""
    init(old)
    init(new)
    for t in TABLES:
        cols = [r[1] for r in old.execute("PRAGMA table_info(%s)" % t)][1:]
        what = ", ".join(cols)
        have = set(new.execute("SELECT %s FROM %s" % (what, t))) if t != "reused" else set()  # noqa: S608 - names from TABLES
        for row in old.execute("SELECT %s FROM %s ORDER BY id" % (what, t)).fetchall():  # noqa: S608 - names from TABLES
            if row not in have:
                marks = ",".join("?" * len(cols))
                new.execute("INSERT INTO %s (%s) VALUES (%s)" % (t, what, marks), row)  # noqa: S608 - names from TABLES


def count(conn: sqlite3.Connection, cut: str) -> int:
    """Model calls saved up to this month."""
    init(conn)
    (n,) = conn.execute("SELECT COUNT(*) FROM reused WHERE cut<=?", (cut,)).fetchone()
    return int(n)


class Kept:
    """What one copy of the store keeps, for one question asked at a cut."""

    def __init__(self, conn: sqlite3.Connection, cut: str) -> None:
        self.conn, self.cut, self.fresh = conn, cut, False
        init(conn)

    @staticmethod
    def key(*what: Any) -> str:
        body = json.dumps([texts.now(), *what], ensure_ascii=False, sort_keys=True)
        return hashlib.sha256(body.encode()).hexdigest()

    def reading(self, key: str, month: str, refs: Mapping[str, str]) -> str | None:
        """The reply stored for this message, in the refs of this call. refs: {payee key: ref}."""
        if self.fresh:
            return None
        row = self.conn.execute(
            "SELECT reply FROM readings WHERE key=? AND month IN ('', ?) ORDER BY id DESC LIMIT 1",
            (key, month),
        ).fetchone()
        reply = swap(json.loads(row[0]), refs) if row else None
        return None if reply is None else json.dumps(reply, ensure_ascii=False)

    def keep_reading(
        self,
        key: str,
        month: str,
        reply: Mapping[str, Any],
        keys: Mapping[str, str],
        named: Iterable[str],
    ) -> None:
        """keys: {ref: payee key}. A plan with a payee the message does not name came from the list
        the model was shown, which changes: it is not kept."""
        out = swap(reply, keys)
        if out is None or not set((out.get("filter") or {}).get("refs") or ()) <= set(named):
            return
        self._add("readings", key, month, json.dumps(out, ensure_ascii=False, sort_keys=True))

    def wording(self, facts_key: str, message: str) -> str | None:
        for key in (self.key(facts_key, same(message)), facts_key):
            row = self.conn.execute(
                "SELECT text FROM wordings WHERE key=? ORDER BY id DESC LIMIT 1", (key,)
            ).fetchone()
            if row:
                return str(row[0])
        return None

    def keep_wording(self, facts_key: str, message: str, text: str) -> None:
        """A text that says yes or no answers one question, not every question with these facts."""
        own = YES_NO.search(intent.fold(text))
        self._add("wordings", self.key(facts_key, same(message)) if own else facts_key, text)

    def used(self, kind: str) -> None:
        self._add("reused", kind)

    def _add(self, table: str, *values: str) -> None:
        marks = ",?" * len(values)
        self.conn.execute("INSERT INTO %s VALUES (NULL,?%s)" % (table, marks), (self.cut, *values))  # noqa: S608 - names from TABLES
        self.conn.commit()
