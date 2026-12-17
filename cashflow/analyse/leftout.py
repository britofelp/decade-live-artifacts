"""Transactions the bank still marks as pending: in no total, but not left out without a word."""

from __future__ import annotations

import sqlite3

from cashflow.web import texts
from cashflow.web.texts import say


def sentences(conn: sqlite3.Connection, cut: str) -> list[str]:
    """What is pending at the cut, in the language in use: how many card rows and how much, how many
    of them since an earlier month, and the account rows. Nothing if nothing is pending."""
    rows = conn.execute(
        "SELECT kind, cents, first_seen, bought FROM ledger_entries WHERE status='pending'"
    ).fetchall()
    lang = texts.now()
    cards, rest = [r for r in rows if r[0] == "card"], [r for r in rows if r[0] != "card"]
    old = [r for r in cards if r[2][:7] < cut[:7]]
    out = []
    for key, g in (("card", cards), ("old", old), ("account", rest)):
        if g:
            days = [r[3] for r in g if r[3]]
            first = (
                {"month": texts.month_long(lang, min(days)[:7])} if key == "old" and days else {}
            )
            value = texts.money(lang, sum(r[1] or 0 for r in g))
            if key == "old" and not first:
                continue
            out.append(texts.many("pending." + key, len(g), value=value, **first))
    return out


def title() -> str:
    return say("pending.title")
