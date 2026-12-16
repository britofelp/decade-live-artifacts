"""Asking back once, when a request fits several things. The model says which ones it means by their
refs; code checks them against the data and writes the question and the choices."""

from __future__ import annotations

from collections.abc import Collection, Mapping, Sequence
from typing import TYPE_CHECKING, Any

from cashflow.decide import judgment as jd
from cashflow.web.texts import say

if TYPE_CHECKING:
    from cashflow.decide.judgment import Row
    from cashflow.web import ui_data as ud

MOST = 4  # choices offered, besides "something else"
OTHER = "=other"
ABOUT = {"payee": "refs", "payment": "refs", "category": "labels", "meaning": "facts"}
Option = dict[str, str]  # one of {"key"}, {"tx", "key"}, {"label"}, {"fact"}

PROMPT = """
- {"op": "unclear", "about": "payee|payment|category|meaning", "refs": [...] or "labels": [...] or "facts": [...]}: only if the request fits two to four different things about equally, and picking one would be a guess. The person is then asked which one they mean. payee: "refs", the payees it may mean. payment: "refs" with the one payee whose single payment it speaks of without saying which. category: "labels", the categories it may mean. meaning: "facts", the things it may be asking for. Use it here instead of "refuse" for a request that is unclear or matches several refs. Refs with the same name are one payee: use the first and do not ask. Never use it if one reading is clearly likelier, for a general question, or for something no operation does."""  # noqa: E501
CHOSEN = """
"chosen" is what the person picked when asked what this request means. Carry out the request with exactly that and nothing else in its place."""  # noqa: E501
NO_MORE = """
The person was already asked once what they mean: never reply "unclear"."""


def options(
    prop: Mapping[str, Any],
    refs: Mapping[str, str],
    rows: Sequence[Row],
    allowed: Collection[str] | None,
    labels: Collection[str],
    facts: Collection[str],
) -> list[Option]:
    """The choices of an "unclear" reply that exist in the data, at most MOST."""
    kind = prop.get("about")
    given = prop.get(ABOUT.get(str(kind), ""))
    names = list(dict.fromkeys(x for x in given if isinstance(x, str))) if given else []
    if kind == "category":
        return [{"label": x} for x in names if x in labels][:MOST]
    if kind == "meaning":
        return [{"fact": x} for x in names if x in facts][:MOST]
    keys = list(dict.fromkeys(refs[x] for x in names if x in refs))
    # a generic card label is nobody in particular, and no change can be about it
    keys = [k for k in keys if not k.startswith("label:") and (allowed is None or k in allowed)]
    if kind == "payment":
        mine = sorted((e for e in rows if e["dkey"] in keys[:1]), key=lambda e: e["date"])[::-1]
        if len(mine) < 2:
            return []
        single = [{"tx": e["key"], "key": e["dkey"]} for e in mine[: MOST - 1]]
        return [*single, {"key": keys[0]}]
    by_party: dict[str, str] = {}  # one payee may have a ref for each means of payment
    for k in keys:
        by_party.setdefault(jd.party_key(k), k)
    return [{"key": k} for k in by_party.values()][:MOST]


def in_words(chosen: Option, ref_of: Mapping[str, str]) -> dict[str, str]:
    """What the model is told of the choice: refs and codes, as in the rest of the request."""
    if "label" in chosen:
        return {"category": ref_of.get(chosen["label"], chosen["label"])}
    if "fact" in chosen:
        return {"fact": chosen["fact"]}
    out = {"ref": ref_of[chosen["key"]]}
    return dict(out, payment="one of them, known to the code") if "tx" in chosen else out


def keep(prop: Any, chosen: Option) -> Any:
    """The model's reply held to the choice, where its ref is not checked already."""
    if not isinstance(prop, dict):
        return prop
    op, out = prop.get("op"), dict(prop)
    if "fact" in chosen and op != "view":
        f = prop.get("filter") if op == "ask" else None
        return {"op": "ask", "filter": f or {"direction": "out"}, "facts": [chosen["fact"]]}
    if "label" in chosen:
        if op == "reclassify":
            out["label"] = chosen["label"]
        elif op in ("view", "ask") and isinstance(prop.get("filter"), dict):
            out["filter"] = dict(prop["filter"], labels=[chosen["label"]])
    return out


def question(v: ud.View, r: Mapping[str, Any]) -> dict[str, Any]:
    """The page's question, in the same form as "which of these payees?"."""
    from cashflow.web import ui_data as ud

    if not r["options"]:  # already asked once, or nothing in the data to choose from
        return {"status": "no_answer", "id": r["id"], "reason": say("unclear.still")}
    out = []
    for n, x in enumerate(r["options"], 1):
        if "label" in x:
            name, hit = v.label(x["label"]), [e for e in v.live if e["label"] == x["label"]]
        elif "fact" in x:
            name, hit = ud.cap(say("help.fact." + x["fact"])), []
        else:
            party = jd.party_key(x["key"])
            hit = [e for e in v.live if jd.party_key(e["dkey"]) == party]
            name = ud.name_pt(hit[0]["name"], hit[0]["dkey"]) if hit else say("which.own")
        if "tx" in x:
            e = next(e for e in v.rows if e["key"] == x["tx"])
            name = "%s, %s" % (ud.brl_pt(e["cents"]), ud.day_long(e["date"]))
            hit = []
        elif r["about"] == "payment":
            name = say("unclear.all", name=name)
        out.append({"choice": "=%d" % n, "name": name, "facts": ud.which_facts(hit) if hit else ""})
    out.append({"choice": OTHER, "name": say("unclear.something_else"), "facts": ""})
    key = "unclear." + r["about"]
    return {
        "status": "which_one",
        "id": r["id"],
        "question": say(key),
        "candidates": out,
        "sent": True,
    }
