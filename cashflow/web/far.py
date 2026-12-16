"""The page's questions about payments far from what a taught rule or a followed theme covered.

What is far, and what an answer covers, is decided in decide/stretched.py."""

from __future__ import annotations

from collections.abc import Iterator
from typing import TYPE_CHECKING, Any

from cashflow.decide import stretched
from cashflow.web import texts
from cashflow.web.texts import say

if TYPE_CHECKING:
    from cashflow.decide.judgment import Row
    from cashflow.decide.stretched import Far

Group = tuple["Far", list["Row"]]


def themes(v: Any) -> dict[int, tuple[set[str], dict[str, Far]]]:
    """{number of a followed theme: (its rows, why each row it leaves out waits)}"""
    out = {}
    for c in v.cors:
        if c["kind"] == "track":
            rows, apart = stretched.theme(v.conn, v.rows, v.cut, c)
            out[c["id"]] = {e["key"] for e in rows}, apart
    return out


def groups(v: Any) -> dict[str, Group]:
    """{ref of a question: (why, its payments)}, of categories and of themes."""
    from cashflow.web import ui_data as ud

    out: dict[str, Group] = {}
    for e in v.rows:
        found = [("beyond", e["beyond"])] if "beyond" in e else []
        found += [("theme", apart[e["key"]]) for _, apart in v.themes.values() if e["key"] in apart]
        for kind, f in found:
            r = ud.ref("%s:%d|%s" % (kind, f["correction"], f["first"]))
            out.setdefault(r, (f, []))[1].append(e)
    return out


def questions(v: Any) -> Iterator[dict[str, Any]]:
    from cashflow.web import ui_data as ud

    for r, (f, g) in sorted(
        groups(v).items(), key=lambda x: (-sum(e["cents"] for e in x[1][1]), x[0])
    ):
        e, cents = g[0], sum(x["cents"] for x in g)
        theme = f["correction"] in v.themes
        way = "in" if e["direction"] == "in" else "card" if e["kind"] == "card" else "out"
        name = ud.name_pt(ud.shown_name(g), e["dkey"])
        what = say("ask.title." + way, total=ud.brl_pt(cents), name=name)
        label = ud.theme_pt(title(v, f["correction"])) if theme else v.label(e["likely"])
        kind = "theme" if theme else "label"
        q = {
            "ref": r,
            "beyond": True,
            "same": theme,
            "title": say("ask.far.title." + kind, what=what, label=label),
            "why": texts.many(
                "ask.far.why." + ("up" if f["up"] else "down"),
                f["settled"],
                label=label,
                usual=ud.brl_pt(f["usual"]),
            )
            + " "
            + say("ask.far.until." + kind, label=label),
            "facts": texts.join([texts.date(texts.now(), x["date"]) for x in g[:3]], "word.and")
            if len(g) < 4
            else texts.many("word.rows", len(g)),
            "dir": e["direction"],
            "cents": cents,
            "rows": len(g),
            "generic": e["dkey"].startswith(("label:", "row:")),
            "person": False,
            "settled": "",
            "scope": "ask:" + r,
        }
        if theme:
            q.update(yes=say("ask.far.yes"), no=say("ask.far.no"))
        else:
            q["likely"] = label
        yield q


def title(v: Any, cid: int) -> str:
    return str(next(c["params"]["theme"] for c in v.cors if c["id"] == cid))


def note(v: Any, cid: int) -> str:
    """What a followed theme leaves out until the person answers, as a sentence, or nothing."""
    from cashflow.web import ui_data as ud

    apart = v.themes[cid][1]
    cents = sum(e["cents"] for e in v.rows if e["key"] in apart)
    return texts.many("view.theme.apart", len(apart), value=ud.brl_pt(cents)) if apart else ""
