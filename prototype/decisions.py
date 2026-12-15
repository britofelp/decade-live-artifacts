"""Append-only decision log, model-call log, corrections and pseudonyms. Follows D-001 (accepted
2026-12-14).

Enforced by SQLite triggers, not by convention: no UPDATE or DELETE; a second decision on a key must
name the latest one in `supersedes`; only a user decision may supersede a user decision.
"""

from __future__ import annotations

import json
import sqlite3
from collections.abc import Collection, Mapping, Sequence
from typing import Any, TypedDict, cast

Params = dict[str, Any]  # a correction's arguments as stored: which ones depends on its kind


class Correction(TypedDict):
    id: int
    cut: str
    kind: str  # reclassify, spread, cancel, track or view
    params: Params


class Decision(TypedDict):
    id: int
    key: str
    label: str
    confidence: str
    reason: str
    evidence: str  # JSON: the first rows and how many there were
    source: str  # rule, user or the model id
    cut: str
    supersedes: int | None
    llm_call: int | None
    correction: int | None


TABLES = ("llm_calls", "corrections", "decisions", "pseudonyms")
SCHEMA = """
CREATE TABLE IF NOT EXISTS llm_calls (
  id INTEGER PRIMARY KEY AUTOINCREMENT, cut TEXT NOT NULL, tier TEXT NOT NULL, model_id TEXT NOT NULL,
  fields_sent TEXT NOT NULL, items INTEGER NOT NULL, prompt TEXT NOT NULL, reply TEXT NOT NULL, ok INTEGER NOT NULL,
  error TEXT NOT NULL, tokens_in INTEGER NOT NULL, tokens_out INTEGER NOT NULL, cost_usd REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS corrections (
  id INTEGER PRIMARY KEY AUTOINCREMENT, cut TEXT NOT NULL, kind TEXT NOT NULL, params TEXT NOT NULL, text TEXT
);
CREATE TABLE IF NOT EXISTS decisions (
  id INTEGER PRIMARY KEY AUTOINCREMENT, key TEXT NOT NULL, label TEXT NOT NULL, confidence TEXT NOT NULL,
  reason TEXT NOT NULL, evidence TEXT NOT NULL, source TEXT NOT NULL, cut TEXT NOT NULL,
  supersedes INTEGER UNIQUE, llm_call INTEGER, correction INTEGER
);
CREATE INDEX IF NOT EXISTS decisions_key ON decisions (key, id);
CREATE TABLE IF NOT EXISTS pseudonyms (
  id INTEGER PRIMARY KEY AUTOINCREMENT, kind TEXT NOT NULL, ref TEXT NOT NULL UNIQUE, n INTEGER NOT NULL, cut TEXT NOT NULL
);
CREATE TRIGGER IF NOT EXISTS decisions_chain BEFORE INSERT ON decisions
  WHEN NEW.supersedes IS NOT (SELECT MAX(id) FROM decisions WHERE key = NEW.key)
  BEGIN SELECT RAISE(ABORT, 'a key already decided changes only through a superseding record'); END;
CREATE TRIGGER IF NOT EXISTS decisions_user_wins BEFORE INSERT ON decisions
  WHEN NEW.source <> 'user' AND (SELECT source FROM decisions WHERE id = NEW.supersedes) = 'user'
  BEGIN SELECT RAISE(ABORT, 'only the user may supersede a user decision'); END;
""" + "".join(  # noqa: E501, S608 - SQL as stored; fixed names
    """
CREATE TRIGGER IF NOT EXISTS %s_no_%s BEFORE %s ON %s BEGIN SELECT RAISE(ABORT, '%s is append-only'); END;
"""  # noqa: E501 - SQL as stored
    % (t, op.lower(), op, t, t)
    for t in TABLES
    for op in ("UPDATE", "DELETE")
)
COLS = "id, key, label, confidence, reason, evidence, source, cut, supersedes, llm_call, correction"


# Added to llm_calls on 2026-12-15 (telemetry.py). Kept out of CREATE TABLE, so old and new stores
# get them the same way and in the same order: some code copies rows by position. NULL on calls made
# before, which were not measured.
CALL_COLUMNS = (
    ("ms", "REAL"),
    ("claude_ms", "INTEGER"),
    ("api_ms", "INTEGER"),
    ("tokens_new", "INTEGER"),
    ("tokens_cache_write", "INTEGER"),
    ("tokens_cache_read", "INTEGER"),
)


def init(conn: sqlite3.Connection) -> None:
    """Create what is missing in a store that was just opened, and bring an older one up to date."""
    conn.executescript(SCHEMA)
    migrate(conn)


def _missing(conn: sqlite3.Connection) -> list[tuple[str, str]]:
    have = {r[1] for r in conn.execute("PRAGMA table_info(llm_calls)")}
    return [c for c in CALL_COLUMNS if c[0] not in have] if have else []


def migrate(conn: sqlite3.Connection) -> None:
    """Add the columns an older store lacks; no row changes. Both stores need it before rows are
    copied between them."""
    if _missing(conn):
        conn.commit()
        # another process may be doing the same: look again once it is done
        conn.execute("BEGIN IMMEDIATE")
        for name, kind in _missing(conn):
            conn.execute("ALTER TABLE llm_calls ADD COLUMN %s %s" % (name, kind))
        conn.commit()


def measured(reply: Mapping[str, object]) -> tuple[object, ...]:
    """The values of CALL_COLUMNS in a reply of llm.Client.call, in order. None for what a client
    does not report."""
    return tuple(reply.get(name) for name, _ in CALL_COLUMNS)


def _dict(row: Sequence[object]) -> Decision:
    return cast("Decision", dict(zip(COLS.split(", "), row)))


def active(conn: sqlite3.Connection, key: str, cut: str) -> Decision | None:
    """Latest decision on the key at or before the cut (later corrections stay invisible to earlier
    cuts)."""
    row = conn.execute(
        "SELECT %s FROM decisions WHERE key=? AND cut<=? ORDER BY id DESC LIMIT 1" % COLS,  # noqa: S608 - fixed columns
        (key, cut),
    ).fetchone()
    return _dict(row) if row else None


def chain(conn: sqlite3.Connection, key: str) -> list[Decision]:
    return [
        _dict(r)
        for r in conn.execute("SELECT %s FROM decisions WHERE key=? ORDER BY id" % COLS, (key,))  # noqa: S608 - fixed columns
    ]


def all_until(conn: sqlite3.Connection, cut: str) -> list[Decision]:
    return [
        _dict(r)
        for r in conn.execute("SELECT %s FROM decisions WHERE cut<=? ORDER BY id" % COLS, (cut,))  # noqa: S608 - fixed columns
    ]


def record(
    conn: sqlite3.Connection,
    key: str,
    label: str,
    confidence: str,
    reason: str,
    rows: Collection[str],
    source: str,
    cut: str,
    supersedes: int | None = None,
    llm_call: int | None = None,
    correction: int | None = None,
) -> int:
    ev = json.dumps({"rows": sorted(rows)[:20], "rows_total": len(rows)}, sort_keys=True)
    cur = conn.execute(
        "INSERT INTO decisions (key, label, confidence, reason, evidence, source, cut, supersedes,"
        " llm_call, correction) VALUES (?,?,?,?,?,?,?,?,?,?)",
        (key, label, confidence, reason, ev, source, cut, supersedes, llm_call, correction),
    )
    return cast("int", cur.lastrowid)  # an INSERT always sets it


def corrections(conn: sqlite3.Connection, cut: str) -> list[Correction]:
    return [
        {"id": i, "cut": c, "kind": k, "params": json.loads(p)}
        for i, c, k, p in conn.execute(
            "SELECT id, cut, kind, params FROM corrections WHERE cut<=? ORDER BY id", (cut,)
        )
    ]


def add_correction(
    conn: sqlite3.Connection, cut: str, kind: str, params: Params, text: str | None
) -> int:
    cur = conn.execute(
        "INSERT INTO corrections (cut, kind, params, text) VALUES (?,?,?,?)",
        (cut, kind, json.dumps(params, sort_keys=True), text),
    )
    conn.commit()
    return cast("int", cur.lastrowid)  # an INSERT always sets it


def letters(n: int) -> str:
    s = ""
    while n:
        n, r = divmod(n - 1, 26)
        s = chr(65 + r) + s
    return s


def pseudonym(conn: sqlite3.Connection, kind: str, ref: str, cut: str) -> str:
    """Stable 'Person A' / 'Business A (name withheld)', numbered in order of first appearance."""
    row = conn.execute("SELECT n FROM pseudonyms WHERE ref=?", (ref,)).fetchone()
    if not row:
        row = (
            conn.execute("SELECT COUNT(*) FROM pseudonyms WHERE kind=?", (kind,)).fetchone()[0] + 1,
        )
        conn.execute(
            "INSERT INTO pseudonyms (kind, ref, n, cut) VALUES (?,?,?,?)", (kind, ref, row[0], cut)
        )
    return (
        "Person " + letters(row[0])
        if kind == "person"
        else "Business %s (name withheld)" % letters(row[0])
    )
