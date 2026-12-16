"""Turning the answer before into a view: "can you make a view of that?". Code reads the stored plan
of that answer, so the view counts the same rows. No model call is needed."""

from __future__ import annotations

import re
import sqlite3
from typing import TYPE_CHECKING, Any

from cashflow.chat import helping, intent, picture, questions
from cashflow.decide import corrections, names
from cashflow.decide import judgment as jd
from cashflow.web.texts import say

if TYPE_CHECKING:
    from cashflow.web import ui_data as ud

VIEW = re.compile(r"\b(visao|visoes|views?|tabelas?|tables?|graficos?|charts?)\b")
KEEP = re.compile(r"\b(salv\w+|guard\w+|save|keep|store|fix(a|ar|e)|pin)\b")
THAT = re.compile(
    r"\b(isso|disso|nisso|isto|disto|aquilo|daquilo|ess[ea]s?|dess[ea]s?|est[ea]s?|dest[ea]s?"
    r"|that|this|it|those|these|them|(a |sua |the |your )(ultima |last )?(resposta|answer))\b"
)
WORDS = """
cria criar crie monta montar monte faz fazer faca uma um a o visao view tabela table grafico chart
pode consegue da pra para mim me voce vc por favor pf pfv e ai ok entao agora make create build can
could you please turn into for i want quero em to
"""
PLAIN = set(WORDS.split())
GROUP = {
    "month": r"\b(por|ao|cada|by|per|each) (mes|month)\b",
    "category": r"\b(por|by|per) (categorias?|category)\b",
    "payee": r"\b(por|by|per) (favorecidos?|pessoas?|lojas?|payees?|person|shop)\b",
}


def wanted(text: str) -> bool:
    """Whether the message asks for a view of the answer before it and names nothing else."""
    t = intent.fold(text)
    words = re.findall(r"[a-z]+", t)
    if intent.named_months(text) or re.search(r"\d", t) or intent.ONE_MONTH.search(t):
        return False
    if VIEW.search(t):
        return bool(THAT.search(t)) or set(words) <= PLAIN
    return bool(KEEP.search(t) and THAT.search(t)) and len(words) <= 6


def view_of(v: ud.View, args: dict[str, Any]) -> tuple[dict[str, Any] | None, str | None]:
    """(the view with the rows of an answer, or the nearest one; why it is only the nearest)."""
    want = set(args["facts"])
    spending = in_general()
    if not want <= corrections.WHOLE:
        p = questions.view_for(v, dict(args, also=None))  # type: ignore[no-untyped-call]
        return (dict(p) if p else None), "both" if args.get("also") else None
    if "one_offs" in want:
        out = {"direction": "out", "one_off": True, "group_by": "payee"}
        return dict(out, title=title_of("one_offs")), None
    if "subscriptions" in want:
        keys = subscribed(v)
        out = {"direction": "out", "keys": keys, "group_by": "payee"}
        return (dict(out, title=title_of("subscriptions")), None) if keys else (spending, "none")
    if want & {"above_average", "costs"}:
        labels = picture.rose(v)
        out = {"direction": "out", "labels": labels, "group_by": "month"}
        return (dict(out, title=title_of("above_average")), None) if labels else (spending, "none")
    if "unexplained" in want:
        out = {"direction": "out", "labels": sorted(jd.OPEN), "group_by": "payee"}
        return dict(out, title=title_of("unexplained")), "both"
    if "recurring" in want:
        return spending, None
    if "fees" in want:
        out = {"direction": "out", "labels": ["taxes_fees"], "group_by": "month"}
        return dict(out, title=v.label("taxes_fees")), "fees"
    if "instalments" in want:
        keys = sorted({e["dkey"] for _, _, e in v.plans})
        out = {"direction": "out", "keys": keys, "group_by": "month"}
        title = say("follow.instalments")
        return (dict(out, title=title), "instalments") if keys else (spending, "none")
    if "cash_flow" in want:
        by_month = dict(spending, group_by="month", title=say("follow.by_month"))
        return by_month, "cash_flow"
    return spending, "overview" if "overview" in want else "changes"


def in_general() -> dict[str, Any]:
    return {"direction": "out", "group_by": "category", "title": say("follow.by_category")}


def title_of(fact: str) -> str:
    return helping.cap(say("help.fact." + fact))


def subscribed(v: ud.View) -> list[str]:
    from cashflow.web import ui_data as ud

    scopes = {i["scope"] for i in ud.subscriptions(v)["items"]}
    return sorted({e["dkey"] for e in v.live if "key:" + ud.ref(e["dkey"]) in scopes})


def reply(
    store: sqlite3.Connection, v: ud.View, cut: str, text: str, turns: list[dict[str, Any]]
) -> dict[str, Any] | None:
    """The preview of the view, a sentence on why there is none, or None: an ordinary request."""
    from cashflow.web import ui_data as ud

    if not wanted(text):
        return None
    last = turns[-1] if turns else None
    if last is None:
        return dict(helping.reply(v, "views"), text=say("follow.nothing"))
    if last["status"] == "proposed":
        return {"status": "no_answer", "reason": say("follow.waiting")}
    if last["status"] != "question" or not last["args"].get("facts"):
        return None
    got = names.resolve(v.conn, v.rows, v.deny, cut, text)  # type: ignore[no-untyped-call]
    if "which" in got or got["allowed"] is not None or any(m for _, m in got["unknown"]):
        return None  # it names somebody: an ordinary request
    args = last["args"]
    p, near = view_of(v, args)
    whole = set(args["facts"]) <= corrections.WHOLE
    if p is not None and whole and not v.view(dict(p, measure="sum"))["rows"]:
        p, near = in_general(), "none"  # nothing like it in this person's data
    if p is None:
        return {"status": "no_answer", "reason": say("follow.none")}
    p = dict(p, measure="sum", title=p["title"][:100])
    for g, form in GROUP.items():
        if re.search(form, intent.fold(text)):
            p["group_by"] = g
    p.pop("display", None)
    if p["group_by"] == "month" and "first_day" not in p:
        p["display"] = "trend"
        p.setdefault("ahead", 6)
    same = questions.kept(v, p)  # type: ignore[no-untyped-call]
    if same:
        return {"status": "no_answer", "reason": say("follow.same", title=ud.scrub(same))}
    before = store.execute(
        "SELECT MAX(id) FROM correction_proposals WHERE status='question'"
    ).fetchone()[0]
    pid = ud.suggest(store, cut, text, got["text"], before, p)
    ws = ud.as_of(store, cut)
    try:
        r = corrections.refresh(ws, pid)
    finally:
        ws.close()
    if r["status"] != "changed":
        store.execute("UPDATE correction_proposals SET status='refused' WHERE id=?", (pid,))
        store.commit()
        return {"status": "no_answer", "reason": say("follow.none")}
    out = ud.reply_json(v, dict(r, status="proposed", token=ud.token(store, pid)), store)
    return dict(out, intro=say("follow.near." + near)) if near else dict(out)
