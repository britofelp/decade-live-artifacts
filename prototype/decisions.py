"""Append-only decision log, model-call log, corrections and pseudonyms. Follows D-001 (accepted 2026-12-14).

Enforced by SQLite triggers, not by convention: no UPDATE or DELETE; a second decision on a key must name the latest
one in `supersedes`; only a user decision may supersede a user decision.
"""
import json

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
""" + "".join("""
CREATE TRIGGER IF NOT EXISTS %s_no_%s BEFORE %s ON %s BEGIN SELECT RAISE(ABORT, '%s is append-only'); END;
""" % (t, op.lower(), op, t, t) for t in TABLES for op in ("UPDATE", "DELETE"))
COLS = "id, key, label, confidence, reason, evidence, source, cut, supersedes, llm_call, correction"


def init(conn):
    conn.executescript(SCHEMA)


def _dict(row):
    return dict(zip(COLS.split(", "), row)) if row else None


def active(conn, key, cut):
    """Latest decision on the key at or before the cut (later corrections stay invisible to earlier cuts)."""
    return _dict(conn.execute("SELECT %s FROM decisions WHERE key=? AND cut<=? ORDER BY id DESC LIMIT 1" % COLS,
                              (key, cut)).fetchone())


def chain(conn, key):
    return [_dict(r) for r in conn.execute("SELECT %s FROM decisions WHERE key=? ORDER BY id" % COLS, (key,))]


def all_until(conn, cut):
    return [_dict(r) for r in conn.execute("SELECT %s FROM decisions WHERE cut<=? ORDER BY id" % COLS, (cut,))]


def record(conn, key, label, confidence, reason, rows, source, cut, supersedes=None, llm_call=None, correction=None):
    ev = json.dumps({"rows": sorted(rows)[:20], "rows_total": len(rows)}, sort_keys=True)
    cur = conn.execute("INSERT INTO decisions (key, label, confidence, reason, evidence, source, cut, supersedes,"
                       " llm_call, correction) VALUES (?,?,?,?,?,?,?,?,?,?)",
                       (key, label, confidence, reason, ev, source, cut, supersedes, llm_call, correction))
    return cur.lastrowid


def corrections(conn, cut):
    return [{"id": i, "cut": c, "kind": k, "params": json.loads(p)} for i, c, k, p in
            conn.execute("SELECT id, cut, kind, params FROM corrections WHERE cut<=? ORDER BY id", (cut,))]


def add_correction(conn, cut, kind, params, text):
    cur = conn.execute("INSERT INTO corrections (cut, kind, params, text) VALUES (?,?,?,?)",
                       (cut, kind, json.dumps(params, sort_keys=True), text))
    conn.commit()
    return cur.lastrowid


def letters(n):
    s = ""
    while n:
        n, r = divmod(n - 1, 26)
        s = chr(65 + r) + s
    return s


def pseudonym(conn, kind, ref, cut):
    """Stable 'Person A' / 'Business A (name withheld)', numbered in order of first appearance."""
    row = conn.execute("SELECT n FROM pseudonyms WHERE ref=?", (ref,)).fetchone()
    if not row:
        row = (conn.execute("SELECT COUNT(*) FROM pseudonyms WHERE kind=?", (kind,)).fetchone()[0] + 1,)
        conn.execute("INSERT INTO pseudonyms (kind, ref, n, cut) VALUES (?,?,?,?)", (kind, ref, row[0], cut))
    return "Person " + letters(row[0]) if kind == "person" else "Business %s (name withheld)" % letters(row[0])
