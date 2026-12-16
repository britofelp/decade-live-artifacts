"""The conversation on the page: what the person typed and what the page replied, kept in the UI's
own store.

A reply is stored as it was shown, with its language and the month it was about, and is not computed
again. Whether a proposal was confirmed is read from the proposal itself. Later requests may refer
to earlier ones, so the last few turns go with them: the masked request (`shown`) and the checked
plan, never a reply's text or numbers, and never a typed name. The words as typed stay on this
machine: in the message the person sees, and in `raw` to finish a request that had to ask "which
one?"."""

from __future__ import annotations

import json
import sqlite3
from collections.abc import Sequence, Set
from typing import Any

from cashflow.chat import asking, reuse
from cashflow.decide import corrections, names
from cashflow.decide import privacy as pv
from cashflow.decide.judgment import Row
from cashflow.util import Json, schema
from cashflow.web import texts
from cashflow.web import ui_data as ud

TURNS, TURN_CHARS = 4, 300  # how much of the conversation a new request carries
SHOWN = 400  # messages the page gets


def init(conn: sqlite3.Connection) -> None:
    conn.execute(schema("chat"))


def changes(conn: sqlite3.Connection) -> int:
    (n,) = conn.execute(
        "SELECT COUNT(*) FROM corrections WHERE kind NOT IN ('view', 'track')"
    ).fetchone()
    return int(n)


def add(
    conn: sqlite3.Connection,
    v: ud.View,
    raw: str,
    r: Json,
    choices: Sequence[str] = (),
    after: int | None = None,
    typed: str | None = None,
) -> None:
    """Store one request and its reply. after: the "which one?" message this answers. raw: the whole
    request, when what was typed only goes on with the one before it."""
    init(conn)
    args = None
    if r.get("id"):
        (args,) = conn.execute(
            "SELECT args FROM correction_proposals WHERE id=?", (r["id"],)
        ).fetchone() or (None,)
    shown = json.loads(args or "{}").get("shown")
    sugg = (r.get("suggest") or {}).pop("id", None)
    # their own words; what a prompt gets is `shown`, where every name is masked
    me: Json = {"text": " ".join(str(typed or raw).split())}
    if after:
        (prev,) = conn.execute("SELECT body FROM chat_messages WHERE id=?", (after,)).fetchone()
        prev = dict(json.loads(prev), picked=choices[-1])
        conn.execute(
            "UPDATE chat_messages SET body=? WHERE id=?",
            (json.dumps(prev, ensure_ascii=False), after),
        )
        me["text"] = next(
            (c["name"] for c in prev["candidates"] if c["choice"] == choices[-1]), me["text"]
        )
        me["picked"] = True
    conn.execute(
        "INSERT INTO chat_messages VALUES (NULL,?,?,?,?,?,?,?)",
        (v.cut, "me", json.dumps(me, ensure_ascii=False), None, shown, r.get("id"), None),
    )
    body = {k: x for k, x in r.items() if k not in ("id", "token", "scope")}
    if r["status"] == "which_one":
        body["choices"] = list(choices)
    conn.execute(
        "INSERT INTO chat_messages VALUES (NULL,?,?,?,?,?,?,?)",
        (
            v.cut,
            "page",
            json.dumps(dict(body, changes=changes(conn)), ensure_ascii=False),
            raw if r["status"] == "which_one" else None,
            None,
            r.get("id"),
            sugg,
        ),
    )
    conn.commit()


def cost(conn: sqlite3.Connection, cut: str) -> dict[str, float]:
    """Model calls made from the page up to this month: requests, and the answers worded."""
    corrections._proposals(conn)
    n, usd = conn.execute(
        "SELECT COUNT(*), COALESCE(SUM(cost_usd), 0) FROM llm_calls WHERE cut<=? AND (id IN "
        "(SELECT llm_call FROM correction_proposals) OR fields_sent=?)",
        (cut, ud.ANSWER_FIELDS),
    ).fetchone()
    return {"calls": n, "usd": usd, "reused": reuse.count(conn, cut)}


def waiting(conn: sqlite3.Connection, mid: int) -> tuple[str, str, list[str], list[str]]:
    """A "which one?" not answered yet -> (cut, the request as typed, the choices already made,
    those offered)."""
    init(conn)
    row = conn.execute(
        "SELECT cut, raw, body FROM chat_messages WHERE id=? AND who='page'", (mid,)
    ).fetchone()
    b = json.loads(row[2]) if row else {}
    if b.get("status") != "which_one" or b.get("picked") or not row[1]:
        raise ud.Refused(texts.say("chat.answered"))
    return row[0], row[1], b["choices"], [c["choice"] for c in b["candidates"]]


def picked(conn: sqlite3.Connection, mid: int, choice: str) -> dict[str, str] | None:
    """What a choice of an "unclear" question stands for, or None for a name picked in a "which
    one?"."""
    if not str(choice).startswith("=") or choice == asking.OTHER:
        return None
    (args,) = conn.execute(
        "SELECT p.args FROM chat_messages m JOIN correction_proposals p ON p.id=m.proposal WHERE "
        "m.id=?",
        (mid,),
    ).fetchone()
    option: dict[str, str] = json.loads(args)["options"][int(choice[1:]) - 1]
    return option


def _open(conn: sqlite3.Connection) -> list[Json]:
    """The questions asked in a row up to now, newest first: [(message, its body, the request, its
    proposal's args)]."""
    init(conn)
    corrections._proposals(conn)
    out = []
    for i, cut, raw, body, made, args in conn.execute(
        "SELECT m.id, m.cut, m.raw, m.body, p.proposal, p.args FROM chat_messages m LEFT JOIN "
        "correction_proposals p ON p.id=m.proposal"
        " WHERE m.who='page' ORDER BY m.id DESC LIMIT 12"
    ).fetchall():
        b = json.loads(body)
        if b.get("status") == "which_one":
            out.append(
                {
                    "id": i,
                    "cut": cut,
                    "raw": raw,
                    "body": b,
                    "args": json.loads(args or "{}"),
                    "by_code": "asked_by" in (made or ""),
                }
            )
        elif not b.get("reworded"):
            break
    return out


def asked_before(conn: sqlite3.Connection) -> tuple[dict[str, list[Json]], bool]:
    """-> ({what the questions just asked by code were about: the choices}, whether the last one was
    the model's): the same question is never asked twice in a row."""
    was = _open(conn)
    return {q["args"]["about"]: q["args"]["options"] for q in was[::-1] if q["by_code"]}, bool(
        was
    ) and not was[0]["by_code"]


def in_own_words(conn: sqlite3.Connection, mid: int) -> str:
    """The key of the reply to "something else"."""
    q = next((q for q in _open(conn) if q["id"] == mid), None)
    about = q["args"]["about"] if q and q["by_code"] else ""
    return "unclear.other_" + about if about in ("row", "becomes") else "unclear.other"


def goes_on(
    conn: sqlite3.Connection, v: ud.View, text: str
) -> tuple[str, str, list[Any], dict[str, str] | None]:
    """What was typed, with the question it answers if there is one -> (month, request, names
    chosen, what was picked)."""
    # it reads the answers, which read the corrections, which read this
    from cashflow.chat import pointing

    was = _open(conn)
    q = was[0] if was and was[0]["by_code"] else None
    if not q or q["body"].get("picked") not in (None, asking.OTHER) or not q["raw"]:
        return v.cut, text, [], None
    more = pointing.goes_on(v, text, q["args"])
    if more is None:
        return v.cut, text, [], None
    of = q["args"].get("of")
    picks = [c for c in q["body"].get("choices", ()) if not c.startswith("=")]
    return q["cut"], "%s: %s" % (q["raw"], text), picks, dict(of, **more) if of else None


def renew(conn: sqlite3.Connection, pid: int, r: Json) -> None:
    """A proposal was previewed again: the message shows the new preview."""
    init(conn)
    for i, old, sugg in conn.execute(
        "SELECT id, body, suggested FROM chat_messages WHERE who='page' AND ? IN (proposal, "
        "suggested)",
        (pid,),
    ).fetchall():
        old, new = json.loads(old), {k: x for k, x in r.items() if k not in ("id", "token")}
        new["lang"] = old.get("lang", "pt")
        if sugg == pid:
            new = dict(old, suggest={"title": r["title"], "block": r["block"], "changed": True})
        conn.execute(
            "UPDATE chat_messages SET body=? WHERE id=?",
            (json.dumps(dict(new, changes=changes(conn)), ensure_ascii=False), i),
        )
    conn.commit()


def lang_of(conn: sqlite3.Connection, pid: int) -> str:
    """The language of the message that shows a proposal; the page's own if no message does."""
    init(conn)
    row = conn.execute(
        "SELECT body FROM chat_messages WHERE who='page' AND ? IN (proposal, suggested)", (pid,)
    ).fetchone()
    return json.loads(row[0]).get("lang", "pt") if row else texts.now()


def clear(conn: sqlite3.Connection) -> None:
    init(conn)
    conn.execute("DELETE FROM chat_messages")
    conn.commit()


def thread(conn: sqlite3.Connection) -> list[Json]:
    """The messages as the page shows them, oldest first."""
    init(conn)
    now, out = changes(conn), []
    state = (
        dict(conn.execute("SELECT id, status FROM correction_proposals").fetchall())
        if ud.table(conn, "correction_proposals", "id")
        else {}
    )
    for i, cut, who, body, pid, sugg in conn.execute(
        "SELECT id, cut, who, body, proposal, suggested FROM chat_messages"
        " ORDER BY id DESC LIMIT ?",
        (SHOWN,),
    ):
        # no mark: from before there were two languages
        m = dict(
            {"lang": "pt"} if who == "page" else {}, **dict(json.loads(body), n=i, cut=cut, who=who)
        )
        if m.get("status") == "proposed":
            m.update(id=pid, token=ud.token(conn, pid), state=state.get(pid))
        elif m.get("status") == "answer":
            m["scope"] = "asked:%d" % pid
            m["old"] = now != m["changes"]
            if sugg:
                m["suggest"].update(id=sugg, token=ud.token(conn, sugg), state=state.get(sugg))
        out.append(m)
    return out[::-1]


def turns(conn: sqlite3.Connection, most: int = TURNS) -> list[Json]:
    """The last requests that reached the model, oldest first: [{"shown", "cut", "status",
    "args"}]."""
    init(conn)
    corrections._proposals(conn)
    rows = conn.execute(
        "SELECT m.shown, m.cut, p.status, p.args, p.id FROM chat_messages m JOIN "
        "correction_proposals p ON p.id=m.proposal WHERE m.who='me' AND m.shown IS NOT NULL AND "
        "p.status NOT IN ('unclear', 'help') ORDER BY m.id DESC LIMIT ?",
        (most,),
    ).fetchall()
    return [
        {"shown": s[:TURN_CHARS], "cut": c, "status": st, "args": json.loads(a or "{}"), "id": i}
        for s, c, st, a, i in reversed(rows)
    ]


def safe(
    conn: sqlite3.Connection, rows: Sequence[Row], deny: Set[str], cut: str, text: str
) -> bool:
    """An earlier request may go along only if nothing in it reads as a name today."""
    bare = corrections.PSEUDONYM.sub(" ", text)
    if names.holds_name(conn, rows, deny, cut, bare):
        return False
    try:
        pv.assert_clean(json.dumps(text), deny, bare)
    except pv.PrivacyError:
        return False
    return True
