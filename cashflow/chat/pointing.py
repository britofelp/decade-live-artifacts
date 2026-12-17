"""A change that does not say which payment, or what it should be: "fix that transfer". Code asks
which one, with payments from the data, and then what it should be. No model call is needed."""

from __future__ import annotations

import json
import re
import sqlite3
from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

from cashflow.chat import asking, intent, questions
from cashflow.decide import corrections, names
from cashflow.decide import judgment as jd
from cashflow.decide import privacy as pv
from cashflow.web.texts import say

if TYPE_CHECKING:
    from cashflow.decide.judgment import Row
    from cashflow.web import ui_data as ud

Option = dict[str, Any]  # {"tx", "key"} or {"key"}; with "label", what it should become

_FIX = (
    r"(?:arrum\w+|corri[gj]\w+|consert\w+|mud(?:a|ar|e|o|amos)|troc(?:a|ar|o)|troque\w*|alter\w+"
    r"|ajust\w+|acert(?:a|ar|e|o)|mex(?:e|er|a)|(?:re)?classifi\w+|(?:re)?categori[sz]\w+"
    r"|mov(?:a|e|er)|coloc(?:a|ar|o)|coloque|bota|desfaz\w*|desfaca|fix|correct|change|edit|move"
    r"|update|adjust|relabel|set|put|switch|undo|revert)"
)
# "organise my spending" may well be a view: these count only once the model has turned them down
TIDY = r"(?:organi[sz]\w+|clean|tidy|sort|limp(?:a|ar|e)|revis(?:a|ar|e)|review)"
CHANGE = re.compile(r"\b%s\b" % _FIX)
# what asks for something to be done: not a question, so no figures are offered in its place
ACTS = re.compile(
    r"\b(?:%s|%s|errad\w+|wrong|divid\w+|distribu\w+|split|spread|cancel\w*|acompanh\w+|track|follow"
    r"|salv\w+|save|cri(?:a|ar|e)|mont(?:a|ar|e)|create|make|build|apag\w+|remov\w+|delete|tir(?:a|ar|e)"
    r"|exclu\w+|separ\w+|separate|junt\w+|join|merge|renome\w+|rename|adicion\w+|add)\b"
    % (_FIX, TIDY)
)
WRONG = re.compile(
    r"\b(errad[oa]s?|incorret[oa]s?|erro|wrong|incorrect|mistakes?|mislabel\w*"
    r"|(nao|n) (esta|ta|e|eh|foi) (bem )?(cert[oa]|corret[oa]|isso)|(isn'?t|not) (right|correct))\b"
)
_THING = (
    r"\b(transfer\w*|pix|teds?|docs?|pagamentos?|payments?|compras?|purchases?|lancamentos?"
    r"|transac\w+|transactions?|gastos?|despesas?|expenses?|charges?|cobrancas?|debitos?|boletos?"
    r"|depositos?|deposits?|recebimentos?|itens|item|items|entry|entries|categorias?|categor(?:y|ies))\b"
)
THING = re.compile(_THING)
POINT = re.compile(
    r"\b(aquel[ea]s?|ess[ea]s?|est[ea]s?|isso|isto|aquilo|disso|disto|daquilo|daquel[ea]s?|dess[ea]s?"
    r"|dest[ea]s?|naquel[ea]s?|ness[ea]s?|that|this|those|these|it|them)\b"
)
NO_NAME = (
    r"\b(sem categorias?|desconhecid[oa]s?|unknowns?|uncategori[sz]ed|without (a )?category"
    r"|unexplained)\b"
)
TRANSFER = re.compile(r"\b(transfer\w*|pix|teds?|docs?)\b")
SPENT = re.compile(
    r"\b(compras?|purchases?|gastos?|despesas?|expenses?|charges?|cobrancas?|debitos?|boletos?)\b"
)
RECEIVED = re.compile(r"\b(depositos?|deposits?|recebimentos?)\b")
LAST = re.compile(r"\b(ultim[oa]s?|last|latest|most recent)\b")
MAY_I = re.compile(r"\b(pode|podes|poderia|consegue|da|daria|can|could|would|will)\b")
WORDS = """
a o as os um uma uns umas algum alguma alguns algumas algo coisa coisas tudo todos todas de da do
das dos em no na nos nas e ai la ali aqui ver que quero queria preciso gostaria pode podes poderia
consegue da daria vc voce pra para por favor pf pfv mim me eu q meu minha meus minhas acho
parece ta esta tao estao eh foi ficou bem so agora entao ei oi ola opa errado cert certo certa
correto correta nao n ajuda ajude ajudar sem ultimo ultima ultimos ultimas valor nome tipo
the an i my of in on is are was were there here just so please can could would will you want need
would like to for help with looks seems think some something thing things everything all one ones
not isn isnt t s right correct wrong hey hi hello now then last latest most recent again up and
label type name amount your day other back gotta have
"""
FILLER = set(WORDS.split())
INTO = {"para", "pra", "pro", "como", "em", "no", "na", "to", "as", "into", "in", "is", "s", "e"}
INTO |= {"for", "eh", "era", "foi", "ser", "seria", "deveria", "be", "should", "was"}
AMOUNT = re.compile(
    r"(?:\b(?:de|of|for|no valor de)\s+)?(?:r\$\s*)?"
    r"\b(\d{1,3}(?:[.,]\d{3})+(?:[.,]\d{2})?|\d+(?:[.,]\d{1,2})?)\b"
    r"(?:\s*(?:reais|real|conto|contos|pila))?"
)
ASKS = re.compile(
    r"\b(quant[oa]s?|qual|quais|quando|onde|quem|como|mostr\w+|list\w+|cri[ae]\w*|mont[ae]\w*|quero"
    r"|how|what|which|when|where|who|show|create|make|build|give|want)\b|\?"
)


STATES = re.compile(  # "that transfer was for rent"
    r"(?:(?:oi|ei|hey|hi|a|o|the),? )*%s %s (?:e|eh|era|foi|is|was)\b(?! (?:muito|too|very|so)\b)"
    % (POINT.pattern, THING.pattern)
)


@dataclass
class Read:
    """What the words of a message leave to be asked."""

    text: str  # folded
    amounts: set[int] = field(default_factory=set)  # cents
    months: set[int] = field(default_factory=set)
    rest: list[str] = field(default_factory=list)  # words that name something
    into: str = ""  # what it should be, as typed


def read(text: str, loose: bool = False) -> Read | None:
    """The message, if it asks to fix something; `rest` is empty when it does not say what."""
    t = intent.fold(text).replace("’", "'")
    fix = re.compile(r"%s|\b%s\b" % (CHANGE.pattern, TIDY)) if loose else CHANGE
    asks = fix.search(t) or WRONG.search(t) or STATES.match(t)
    if not asks or "?" in t and not MAY_I.search(t):
        return None
    bare = re.sub(NO_NAME, " ", t)
    out = Read(t, months=intent.named_months(text))
    for m in AMOUNT.finditer(bare):
        out.amounts |= cents(m.group(1))
    bare = AMOUNT.sub(" ", bare)
    if out.months:
        bare = re.sub(r"\b(%s)\b" % "|".join(intent.MONTHS), " ", bare)
    known = re.compile(r"(?:%s)" % "|".join(x.pattern for x in (fix, THING, POINT, LAST, WRONG)))
    words = re.findall(r"[a-z0-9_]+", bare)
    for n, w in enumerate(words):
        if w in FILLER or w in INTO or known.fullmatch(w):
            continue
        if (
            n
            and words[n - 1] in INTO | {"a", "an", "o", "the", "uma", "um"}
            and known_before(words[:n])
        ):
            out.into = " ".join(words[n:])
        else:
            out.rest = words[n:]
        break
    return out


def known_before(words: list[str]) -> bool:
    """Whether a word that points at something stands before what it should be: "that to rent"."""
    said = " ".join(words)
    return bool(words and set(words) & INTO and (POINT.search(said) or THING.search(said)))


def cents(number: str) -> set[int]:
    """1.234,56, 1,234.56, 500 and 1.234 in cents, whichever way they are written."""
    main, _, part = re.sub(r"[.,](\d{1,2})$", r"|\1", number).partition("|")
    return {int(re.sub(r"\D", "", main)) * 100 + int(part.ljust(2, "0"))}


def label_in(v: ud.View, words: str) -> str | None:
    """The one category that these words name, or None."""
    ws = [w for w in re.findall(r"[a-z]+", intent.fold(words)) if w not in FILLER and w not in INTO]
    labels = set(jd.CATEGORIES) | {e["label"] for e in v.rows}
    known = {x: questions.called(v, x) for x in labels - set(jd.OPEN)}
    got = intent.categories(words, [ws], known) if ws else []
    return got[0] if len(got) == 1 else None


def of_payee(v: ud.View, words: Iterable[str]) -> list[str]:
    """One decision key for each payee whose name has all these words."""
    ws = {w for w in words if w not in FILLER}
    by: dict[str, str] = {}
    for e in v.live:
        if ws and ws <= set(pv.tokens(e["name"])) and not e["dkey"].startswith(("label:", "row:")):
            by.setdefault(jd.party_key(e["dkey"]), e["dkey"])
    return list(by.values())


def allowed(label: str | None, direction: str) -> bool:
    """Whether a category is for money that goes this way; one the person made is for both."""
    return label not in jd.CATEGORIES or direction in jd.CATEGORIES[label][1].split()


def choices(v: ud.View, r: Read, last: dict[str, Any] | None) -> list[Option]:
    """The payments it may mean, at most four, or one thing if the message before was about it."""
    args = (last or {}).get("args") or {}
    if last and last["status"] != "question" and args.get("correct") in ("reclassify", "spread"):
        mine = [e for e in v.live if e["key"] in (args.get("tx") or ())]
        mine = mine or [e for e in v.live if jd.party_key(e["dkey"]) == args.get("party")]
        if len({jd.party_key(e["dkey"]) for e in mine}) == 1:
            single = len(mine) == 1 and args.get("tx")
            return [
                {"tx": mine[0]["key"], "key": mine[0]["dkey"]}
                if single
                else {"key": mine[0]["dkey"]}
            ]
    shown: list[Row] = []
    view = args.get("view") or {}
    narrow = {
        "labels",
        "keys",
        "words",
        "mcc",
        "type",
        "first_day",
        "weekdays",
        "one_off",
        "from",
        "min_cents",
    }
    if last and last["status"] == "question" and (set(view) & narrow or args.get("only_one_offs")):
        seen = {e["key"]: e for e, _, _ in v.parts_of("asked:%d" % last["id"])}
        shown = list(seen.values())
    parties = {jd.party_key(e["dkey"]) for e in shown}
    if (
        len(parties) == 1
        and len(shown) > 1
        and not shown[0]["dkey"].startswith("label:")
        and not (THING.search(r.text) or r.amounts or r.months)
    ):
        return [{"key": shown[0]["dkey"]}]  # "muda isso", after an answer about one payee
    into = label_in(v, r.into) if r.into else None
    live = [e for e in v.live if e["label"] not in jd.INTERNAL and allowed(into, e["direction"])]
    shown = [e for e in shown if allowed(into, e["direction"])]
    unexplained = [e for e in live if e["label"] in jd.OPEN]
    exact = bool(r.amounts or r.months)
    for rows in (shown, live if exact else unexplained, live):
        found = [e for e in rows if fits(e, r)]
        if found:
            by = (lambda e: (e["date"], e["cents"], e["key"])) if LAST.search(r.text) else (
                lambda e: (e["cents"], e["date"], e["key"]))  # fmt: skip
            found.sort(key=by, reverse=True)
            first: dict[str, Row] = {}  # one of each payee before a second of any
            for e in found:
                first.setdefault(jd.party_key(e["dkey"]), e)
            found.sort(key=lambda e: first[jd.party_key(e["dkey"])] is not e)
            return [{"tx": e["key"], "key": e["dkey"]} for e in found[: asking.MOST]]
    return []


def fits(e: Row, r: Read) -> bool:
    if r.amounts and e["cents"] not in r.amounts:
        return False
    if r.months and int(e["month"][5:]) not in r.months:
        return False
    if TRANSFER.search(r.text):
        return e["tx_type"] in jd.TRANSFER_TYPES or e["label"] == "transfer_person"
    if SPENT.search(r.text):
        return bool(e["direction"] == "out")
    return not RECEIVED.search(r.text) or bool(e["direction"] == "in")


def row_of(v: ud.View, x: Option) -> tuple[Row, str]:
    """(a row of the choice, its name on the page)."""
    from cashflow.web import ui_data as ud

    party = jd.party_key(x["key"])
    e = next(
        e
        for e in v.live
        if (e["key"] == x["tx"] if "tx" in x else jd.party_key(e["dkey"]) == party)
    )
    return e, ud.name_pt(e["name"], e["dkey"])


def keep(
    store: sqlite3.Connection,
    cut: str,
    text: str,
    about: str,
    opts: list[Option],
    of: Option | None = None,
) -> int:
    """The question asked, on record with its choices. No model was called."""
    corrections._proposals(store)
    args = {"options": opts, "about": about, "of": of}
    pid = store.execute(
        "INSERT INTO correction_proposals (cut, text, proposal, args, status, llm_call)"
        " VALUES (?,?,?,?,'unclear',NULL)",
        (
            cut,
            text,
            '{"asked_by": "code"}',
            json.dumps(args),
        ),
    ).lastrowid
    store.commit()
    return int(pid or 0)


def which(store: sqlite3.Connection, v: ud.View, text: str, opts: list[Option]) -> dict[str, Any]:
    from cashflow.web import ui_data as ud

    out = []
    for n, x in enumerate(opts, 1):
        e, name = row_of(v, x)
        way = say(
            "unclear.row." + e["direction"], date=ud.day_long(e["date"]), label=v.label(e["label"])
        )
        out.append(
            {"choice": "=%d" % n, "name": "%s, %s" % (name, ud.brl_pt(e["cents"])), "facts": way}
        )
    return asked(store, v, text, "row", opts, say("unclear.row"), out)


def becomes(store: sqlite3.Connection, v: ud.View, text: str, x: Option) -> dict[str, Any]:
    """What the payment should be: the categories this person uses most, the same way round."""
    from cashflow.web import ui_data as ud

    e, name = row_of(v, x)
    use: dict[str, int] = {}
    out_of_place = (*jd.OPEN, *jd.INTERNAL, e["label"])
    for o in v.live:
        if o["direction"] == e["direction"] and o["label"] not in out_of_place:
            use[o["label"]] = use.get(o["label"], 0) + o["cents"]
    top = sorted(use, key=lambda k: (-use[k], k))
    top += [
        k for k in jd.CATEGORIES if k not in (*top, *out_of_place) and allowed(k, e["direction"])
    ]
    top = top[: asking.MOST]
    if "tx" in x:
        name = "%s, %s, %s" % (name, ud.brl_pt(e["cents"]), ud.day_long(e["date"]))
    out = [{"choice": "=%d" % n, "name": v.label(k), "facts": ""} for n, k in enumerate(top, 1)]
    ask = say("unclear.becomes", name=name, label=v.label(e["label"]))
    return asked(store, v, text, "becomes", [dict(x, label=k) for k in top], ask, out, x)


def asked(
    store: sqlite3.Connection,
    v: ud.View,
    text: str,
    about: str,
    opts: list[Option],
    ask: str,
    out: list[Any],
    of: Option | None = None,
) -> dict[str, Any]:
    out.append({"choice": asking.OTHER, "name": say("unclear.something_else"), "facts": ""})
    got: dict[str, Any] = {
        "status": "which_one",
        "id": keep(store, v.cut, text, about, opts, of),
        "about": about,
    }
    return dict(got, question=ask, candidates=out, sent=False)


def _masked(v: ud.View, text: str, picks: list[str]) -> dict[str, Any]:
    return dict(names.resolve(v.conn, v.rows, v.deny, v.cut, text, picks))


def change(
    store: sqlite3.Connection, v: ud.View, text: str, x: Option, picks: list[str]
) -> dict[str, Any]:
    """The preview of the change, when both the payment and its category are known."""
    from cashflow.web import ui_data as ud

    way = row_of(v, x)[0]["direction"]
    if not allowed(x["label"], way):
        reason = ud.sentence(say("request.only_out" if way == "in" else "request.only_in"))
        return {"status": "refused", "code": "invalid", "reason": reason}
    target: dict[str, Any] = {"tx": [x["tx"]]} if "tx" in x else {"party": jd.party_key(x["key"])}
    a = vars(corrections._ns(v.cut, text, correct="reclassify", label=x["label"], **target))
    masked = _masked(v, text, picks).get("text")
    args = dict(a, shown=masked, basis=ud._last(store, "corrections"))
    pid = keep(store, v.cut, text, "", [])
    store.execute(
        "UPDATE correction_proposals SET status='proposed', args=? WHERE id=?",
        (json.dumps(args, sort_keys=True), pid),
    )
    store.commit()
    ws = ud.as_of(store, v.cut)
    try:
        r = corrections.refresh(ws, pid)
    finally:
        ws.close()
    if r["status"] != "changed":
        store.execute("UPDATE correction_proposals SET status='refused' WHERE id=?", (pid,))
        store.commit()
        return {"status": "refused", "code": "invalid", "reason": r["reason"]}
    out: dict[str, Any] = ud.reply_json(
        v, dict(r, status="proposed", token=ud.token(store, pid)), store
    )
    return out


def reply(
    store: sqlite3.Connection,
    v: ud.View,
    text: str,
    picks: list[str],
    chosen: Option | None,
    turns: list[dict[str, Any]],
    before: dict[str, list[Option]],
    sure: bool = True,
) -> dict[str, Any] | None:
    """A question, a preview, or None: a request for the model, with
    `chosen` if a payment was picked.

    before: what the last replies already asked. sure=False: after the model turned the request
    down, so words that name something else no longer stop the question."""
    r = read(text, not sure)
    if chosen and "label" in chosen and "key" in chosen:
        return change(store, v, text, chosen, picks)
    if r is None or chosen and not {"key", "tx"} & set(chosen):
        return None
    if chosen:
        x, label = chosen, label_in(v, r.into) if r.into else None
        if label:
            return change(store, v, text, dict(x, label=label), picks)
        return None if r.into or "becomes" in before else becomes(store, v, text, x)
    got = _masked(v, text, picks)
    if "which" in got:
        return None
    if sure and (got["unknown"] or got["allowed"] is not None or r.rest):
        return named(store, v, text, r, got, before) if not r.into else None
    if not sure and not (POINT.search(r.text) or THING.search(r.text)):
        return None
    opts = choices(v, r, turns[-1] if turns else None)
    if not opts:
        return None
    if opts == before.get("row"):
        return {"status": "no_answer", "reason": say("unclear.still")}
    if len(opts) > 1:
        return which(store, v, text, opts)
    label = label_in(v, r.into) if r.into else None
    if label:
        return change(store, v, text, dict(opts[0], label=label), picks)
    if r.into:  # new words for a category: the model reads them, about this payment
        return {"status": "chosen", "option": opts[0]}
    return becomes(store, v, text, opts[0])


def named(
    store: sqlite3.Connection,
    v: ud.View,
    text: str,
    r: Read,
    got: dict[str, Any],
    before: dict[str, Any],
) -> dict[str, Any] | None:
    """It names a payee and only says that something is to be fixed: ask what it should be."""
    if got["unknown"] or r.amounts or r.months or "becomes" in before:
        return None
    if got["allowed"]:
        alone = read(corrections.PSEUDONYM.sub(" ", got["text"]))
        if alone is None or alone.rest or alone.into:
            return None
        by: dict[str, str] = {}
        for k in sorted(got["allowed"]):
            by.setdefault(jd.party_key(k), k)
        keys = list(by.values())
    else:
        keys = [] if label_in(v, " ".join(r.rest)) else of_payee(v, r.rest)
    if len(keys) == 1:
        return becomes(store, v, text, {"key": keys[0]})
    if not 1 < len(keys) <= asking.MOST or "payee" in before:
        return None
    opts = [{"key": k} for k in keys]
    pid = keep(store, v.cut, text, "payee", opts)
    return dict(
        asking.question(v, {"id": pid, "about": "payee", "options": opts}),
        about="payee",
        sent=False,
    )


def goes_on(v: ud.View, typed: str, args: dict[str, Any]) -> Option | None:
    """What an answer typed under a question adds to the choice: its {"label"}, or nothing but its
    words. None: a message of its own."""
    from cashflow.chat import helping

    r = read(typed)
    if helping.topic_of(typed) or ASKS.search(intent.fold(typed)) or r and not (r.into or r.rest):
        return None
    if r and CHANGE.search(r.text):
        return None
    what = args["about"] == "becomes"
    if what:
        label = label_in(v, typed)
        if label:
            return {"label": label}
    return {} if len(typed.split()) <= (6 if what else 10) else None
