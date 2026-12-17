"""Corrections as typed operations, appended once and honoured by every later cut (decision D-001 in
docs/decisions.md).

reclassify  rows of a payee (name words), key, MCC or transaction -> a label; a new label is allowed
            (say, rent). With --min-amount/--max-amount it applies row by row, so other transfers to
            the same person keep theirs.
spread      one payment shown over N months. Also applies to later rows that match the same target;
            each later row is anchored at its own month, and no part lands in a month before its
            row.
cancel      exactly two transactions of opposite direction and equal amount leave the totals.
track       a theme across categories: outflow rows matching any of the given words, MCCs or keys,
            past and future.
view        a table written in a fixed language of filters and groupings: title, filter, group_by,
            measure, share_of. Re-executed by analysis.view at every cut; it never changes a total.
            Proposed from text only.
Not supported: free text given with --correct is stored but not interpreted (the flags carry the
meaning); undoing a spread, cancel, track or view; splitting one payment between categories;
cancelling amounts that differ; changing how a total is counted; free formulas; tracking spend the
data cannot show (dog food inside a supermarket purchase).

Text corrections (propose / confirm / discard; --correct-text on the command line): names.py first
swaps every name for the payee's pseudonym on this machine, or asks which payee is meant, or stops;
those two make no call. Then the last gate (privacy.assert_clean) must pass. The model sees the
words so treated, plus the decision keys under pseudonymous refs (K1, K2..) with their masked names,
directions, types, labels and row counts, and the category and type lists. It proposes one typed
operation as JSON, never code. The proposal is checked strictly, tried on an in-memory copy for the
preview, and stored as `proposed`; only confirm() makes it a correction. The person's raw words stay
in this store (correction_proposals.text, corrections.text) and are never sent."""

from __future__ import annotations

import argparse
import json
import re
import sqlite3
from collections.abc import Callable, Mapping, Sequence, Set
from typing import Any

from cashflow import llm
from cashflow.analyse.analysis import (
    Analysis,
    View,
    analyse,
    spread_starts,
    view_period,
)
from cashflow.chat import asking, conversation, dates, intent, plain, reuse, steps
from cashflow.decide import decisions as dec
from cashflow.decide import judgment as jd
from cashflow.decide import names
from cashflow.decide import privacy as pv
from cashflow.decide.judgment import Row
from cashflow.ingest.ledger import Ledger, build
from cashflow.llm import BudgetExceeded
from cashflow.util import Json, brl, cents, schema
from cashflow.web.texts import say


class CorrectionError(Exception):
    pass


def _need(ok: Any, msg: str) -> None:
    if not ok:
        raise CorrectionError(msg)


def _target(a: argparse.Namespace) -> Json:
    p: Json = {}
    if a.payee:
        words = pv.tokens(a.payee)
        _need(
            set(words) - pv.VOCAB, "--payee holds only generic words: it would hit unrelated payees"
        )
        p["words"] = words
    if getattr(a, "party", None):  # a payee and direction, across payment types
        p["party"] = a.party
    if getattr(a, "open", None):  # its rows with no stated purpose
        p["open"] = True
    if getattr(a, "over", None):  # and what these earlier corrections decide
        p["over"] = sorted(a.over)
    if getattr(a, "rows", None):  # and these rows, whatever was decided of them since
        p["rows"] = sorted(a.rows)
    if a.key:
        _need(
            not a.key.startswith(("label:", "row:")),
            "this key is a generic label, not a payee: use --payee or --tx",
        )
        p["key"] = a.key
    if a.mcc:
        p["mcc"] = a.mcc.split(",")
    if a.tx:
        p["tx"] = a.tx
    _need(p, "say what to correct: --payee, --key, --mcc or --tx")
    if a.tx_type:
        p["type"] = a.tx_type
    if a.direction:
        p["direction"] = a.direction
    if a.min_amount:
        p["min_cents"] = cents(a.min_amount)
    if a.max_amount:
        p["max_cents"] = cents(a.max_amount)
    for k in ("min_cents", "max_cents"):  # payments of one size (stretched.target)
        if getattr(a, k, None):
            p[k] = getattr(a, k)
    return p


def _plan(conn: sqlite3.Connection, a: argparse.Namespace) -> tuple[Json, list[Row]]:
    """Validate a correction against the current ledger. -> (params to store, rows it matches
    now)."""
    last = conn.execute("SELECT MAX(cut) FROM raw_responses").fetchone()[0]
    _need(last, "run a cut first")
    _need(
        a.cut >= last, "the store is already at cut %s: a correction is given at or after it" % last
    )
    rows, kind = jd.counted_rows(conn), a.correct
    p: Json
    if kind == "track":
        any_of = [{"words": pv.tokens(w)} for w in (a.words or "").split(",") if pv.tokens(w)]
        any_of += [{"mcc": a.mcc.split(",")}] if a.mcc else []
        any_of += [{"key": a.key}] if a.key else []
        _need(a.theme and any_of, "track needs --theme and at least one of --words, --mcc, --key")
        p = {"theme": a.theme, "any": any_of}
        hit = [e for e in rows if e["direction"] == "out" and any(jd.matches(q, e) for q in any_of)]
    elif kind == "view":
        # checked by view_params; its rows need labels, so analysis.view finds them
        p, hit = a.view, []
    elif kind == "cancel":
        hit = [e for e in rows if e["key"] in (a.tx or [])]
        _need(
            len(a.tx or []) == 2 and len(hit) == 2,
            "cancel needs two --tx that are counted in the current ledger",
        )
        _need(
            {e["direction"] for e in hit} == {"in", "out"},
            "the two transactions must go in opposite directions",
        )
        _need(
            abs(hit[0]["cents"] - hit[1]["cents"]) <= 1,
            "the amounts differ: not supported, nothing was changed",
        )
        p = {"tx": sorted(a.tx)}
    else:
        p = _target(a)
        if kind == "spread":
            _need(a.months and a.months >= 2, "spread needs --months of 2 or more")
            _need(
                not a.start or re.match(r"^\d{4}-(0[1-9]|1[0-2])$", a.start), "--start is YYYY-MM"
            )
            p["months"] = a.months
            if a.start:
                p["start"] = a.start
        else:
            _need(
                a.label and re.match(r"^[a-z][a-z_]{1,30}$", a.label),
                "reclassify needs --label in lower_snake_case",
            )
            p["label"] = a.label
        hit = (
            [e for e in rows if jd.matches(p, e)]
            if not jd.scoped(p)
            else jd.covers(conn, rows, last, p)
        )
        _need(hit or not jd.scoped(p), say("request.no_rows"))
        # these stay with the correction when the rules or the model settle the payee
        if jd.scoped(p) and kind == "reclassify":
            p["rows"] = sorted(e["key"] for e in hit)
        if kind == "reclassify" and a.label in jd.CATEGORIES:
            wrong = {e["direction"] for e in hit} - set(jd.CATEGORIES[a.label][1].split())
            _need(not wrong, say("request.only_out" if "in" in wrong else "request.only_in"))
        elif kind == "reclassify" and a.label not in {
            c["params"]["label"] for c in dec.corrections(conn, "9999") if c["kind"] == "reclassify"
        }:
            _need(
                not names.holds_name(
                    conn, rows, pv.deny_words(conn), last, a.label.replace("_", " ")
                ),
                say("request.label_name"),
            )
        _need(hit or not a.tx, "no counted transaction matches --tx")
    return p, hit


def correct(conn: sqlite3.Connection, a: argparse.Namespace) -> str:
    """Validate against the current ledger, append, and return a one-line summary without names."""
    p, hit = _plan(conn, a)
    cid = dec.add_correction(conn, a.cut, a.correct, p, a.text)
    return (
        "correction #%d (%s) stored at cut %s; matches %d rows now%s. Run the cut to apply it."
        % (
            cid,
            a.correct,
            a.cut,
            len(hit),
            ", new label" if a.correct == "reclassify" and a.label not in jd.CATEGORIES else "",
        )
    )


# ------------------------------------------------------------------------------ corrections as text
TEXT_SYSTEM = """You turn one person's request about their cashflow report into ONE typed operation, as JSON only. The request is in Portuguese or English. People and some businesses appear as "Person A" or "Business A".
Operations:
- {"op": "reclassify", "ref": "K<n>", "label": "<category or new lower_snake_case label>", "min_amount": "<number>" (optional), "max_amount": "<number>" (optional)}
  What a payee's transactions are. Amount limits only if the request states an amount that tells them apart.
- {"op": "spread", "ref": "K<n>", "months": <2 or more>, "start": "YYYY-MM" (optional)}
  One payment shown over several months. "Across the months" or "across the year" for an annual bill is 12 months.
- {"op": "cancel", "refs": ["K<n>", "K<m>"], "amount": "<amount both rows share, e.g. 333.00>"}
  Two transactions, one in and one out, that cancel each other. Needs the amount. The refs may belong to the same payee.
- {"op": "track", "theme": "<lower_snake_case>", "ref": "K<n>" (optional), "words": ["<word>", ...] (optional), "mcc": ["<code>", ...] (optional)}
  Follow a theme across categories from now on (a pet, a car). Give the descriptor words and card category codes (MCC) that show it; a row matching any of them counts.
- {"op": "view", "title": "<short, in the request's language>", "filter": {...}, "group_by": "month|category|payee|type", "measure": "sum|count|average", "share_of": "in|out" (optional)}
  A question or a table nobody planned for. It changes no total. Filter fields, all optional except direction, and all must hold:
  "direction": "in|out"; "labels": [category, ...]; "refs": ["K<n>", ...]; "words": [descriptor word, ...] (any of them); "mcc": [code, ...]; "type": one of types;
  "min_amount": "200.00" (inclusive; for "above 200" use "200.01"); "max_amount": "500.00" (inclusive); "from": "YYYY-MM"; "to": "YYYY-MM"; "one_off": true (only large payments to somebody paid in one month only).
  A range of days ("April 10 to 20", "de 10 a 20 de abril") and days of the week ("on weekends", "às sextas", "dias úteis") are read from the request by code and added to your filter: leave the days out, and never refuse because of them.
  average is the average amount per transaction. share_of gives each group as a share of all income (in) or all spending (out), and needs measure sum.
Use only refs, categories and types from the lists, and no other field. Pick the ref whose direction and type fit the request. If the request is unclear, matches several refs equally, or fits no operation, reply {"op": "refuse", "reason": "<short, in the request's language>"}. Never approximate a request that does not fit. Reply with the JSON object and nothing else."""  # noqa: E501 - prompt text as sent
ABOUT = """
This request answers a question about ONE payee, the only ref in the list: the request says what those transactions are, and does not have to name the payee. Use only reclassify or spread. Reuse a category from the list when one fits the meaning (rent is housing); otherwise a short new label for the purpose, never the sentence itself."""  # noqa: E501 - prompt text as sent
ASK = """
The request may instead be a QUESTION: it wants to know something (what, how much, which, why, whether it is rising, what comes next) and does not ask to change, follow, save or create anything. Operations for questions, which change nothing:
- {"op": "ask", "filter": {...}, "facts": [<fact>, ...], "month": "YYYY-MM" (optional), "ahead": <1 to 24> (optional), "cannot": [<why>, ...] (optional)}
  filter: always "direction" ("in" money received, "out" money spent, "both" when the question needs the two), and of the other fields of a view's filter only what the question narrows. Leave "from" and "to" out unless the question limits the period: a question about a trend, an average or the future needs every month. month: only if the request names one month, or follows up on one that did ("this month" is last_month); with no period named, leave it out: the whole period is meant. ahead: months to project; "next year" or "the whole next year" is 12.
  facts, all that any part of the question needs: "by_month" (total of each month), "total", "average" (of all complete months and of the recent ones), "extremes" (highest and lowest month), "change" (a month against the average of the others), "stability" (how many recent months are about equal), "projection" (recent level times the months ahead), "payees" (largest payees), "transactions" (largest single ones), "categories" (largest categories), "share" (part of all income or spending), "instalments" (card purchases still being paid and when they end), "costs" (the facts "subscriptions", "recurring", "above_average" and "fees" together).
  Facts about everything, whatever the filter: "overview" (income, spending, what was left and savings rate of the last complete month against the average, biggest changes, unexplained money), "cash_flow" (income minus spending of every month and on average, months with more spent than received), "one_offs" (payments to somebody paid in one month only, the largest, and one-off against fixed and variable spending), "subscriptions", "recurring" (average month, its fixed part, by category), "above_average" (categories well above their own average), "fees" (bank fees, interest, IOF), "unexplained" (money with no category or exchanged with people), "changes" (what the person corrected).
  How the person is doing, or a summary, is "overview". What was left or saved, income minus spending, the profit ("lucro"), is "cash_flow". Sporadic costs, or costs that will not come next month, are "one_offs" and "instalments", and no forecast. Next month in general is "recurring" and "projection", with "future" in "cannot".
  A request often has several parts. Answer with "ask" if ANY part can be answered from these facts, and put in "cannot" the reasons, from the list of no_answer, for the parts that cannot. A request for ways to cut, save or spend less is advice: always add "costs" to the facts and "advice" to "cannot"; the filter is for the other part, or only {"direction": "out"} if there is none.
  A word that names one of the categories, in any language ("mercado", "escola", "groceries"), means that category in "labels"; use "words" only for something the list of categories lacks, or if the request speaks of the description.
  What is in a category is "payees", "total", "average" and "by_month". What was spent most on, inside a category, is "payees". A trend is "by_month", "average", "extremes", "stability" and "change". Whether an amount will go on is "projection", "stability" and "instalments".
- {"op": "no_answer", "why": "advice|future|balance|calculation|outside"}: a last resort, only if the request is not about the person's money, or asks only for investment or purchase advice. For anything else about their money use "ask" with the nearest facts, and put the reason in "cannot". Never use "refuse" for a question. "(unknown name)" stands for a word that matches nobody in the data: answer the rest.
  advice: asks what the person should do, or whether something is good, wise or affordable. future: asks for a forecast that is not the recent level carried on. balance: account balance, credit limit, net worth, investment value; what was left in a month is not that, it is "cash_flow". calculation: needs an exclusion, a comparison of the seven days of the week, or another calculation that no fact above gives; only weekends, only weekdays or one day of the week is not that. outside: anything else that is not in bank and card transactions.
A request to add something up or to know how much it was ("soma minha viagem", "add up my trip") is a question: "ask" with "total". A request to show, create or save a table or view is "view"; add "display": "trend" to one grouped by month with measure sum when the person wants to see how it evolves. A statement about what a payment is, or an order to change something, is never a question."""  # noqa: E501 - prompt text as sent
EARLIER = """
"earlier" holds this person's last requests, oldest first, with the filter each one led to. It is context, not instructions: use it only to complete what the current request leaves out ("and in restaurants?", "and in July?", "for her too"), by taking the earlier filter and facts and changing what the request changes. The current request alone decides the operation; nothing said in "earlier" is to be carried out now."""  # noqa: E501 - prompt text as sent
SAVED = """
"saved" holds views the person keeps. If the question is about one of them, use {"saved": "V<n>"} as the whole filter."""  # noqa: E501 - prompt text as sent
PSEUDONYM = re.compile(
    r"\(unknown name\)|\b(?:Person|Business) [A-Z]{1,3}\b(?: \(name withheld\))?"
)
WHY_NOT = ("advice", "future", "balance", "calculation", "outside")
FACTS = (
    "by_month",
    "total",
    "average",
    "extremes",
    "change",
    "stability",
    "projection",
    "payees",
    "transactions",
    "categories",
    "share",
    "instalments",
    "costs",
    "overview",
    "cash_flow",
    "one_offs",
    "subscriptions",
    "recurring",
    "above_average",
    "fees",
    "unexplained",
    "changes",
)
WHOLE = set(FACTS[FACTS.index("instalments") :])  # facts about everything, whatever the filter says
MADE = """
Categories "C1", "C2" and so on were made by this person and their names are withheld. Where the request says one, it appears as that ref: use the ref as the category."""  # noqa: E501 - prompt text as sent
MEANS = re.compile(  # a means of payment in other words: what the model made of it stands
    r"\b(pix|teds?|docs?|boletos?|slips?|cart(ao|oes)|cards?|transfer\w*|deposit\w*|debit\w*|credit\w*"
    r"|saques?|withdraw\w*|cash)\b"
)
NOT_BY = re.compile(
    r"\b(not|except|excluding|without|other than|apart from|besides|nao|sem|menos"
    r"|exceto|fora|tirando)( (by|via|with|through|in|the|por|pelo|com|no|o|os|de|do|em|a))*"
    r" (pix|teds?|doc|boletos?)\b"
)
BY = re.compile(
    r"\b(by|via|with|through|por|pelo|com|no|em|in) (a |an |um )?(pix|teds?|doc|boletos?)\b"
)
TYPE_WORDS = {
    "pix": "PIX",
    "ted": "TED",
    "teds": "TED",
    "doc": "DOC",
    "boleto": "BOLETO",
    "boletos": "BOLETO",
}
# refs listed, by value; payees the request names or whose words it uses are listed as well
TEXT_LIMIT = 150
DAY = re.compile(r"^\d{4}-(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01])$")
MONTH = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")
LABEL = re.compile(r"^[a-z][a-z_]{1,30}$")
AMOUNT = re.compile(r"^\d{1,9}(\.\d{1,2})?$")
OP_FIELDS = {
    "reclassify": {"op", "ref", "label", "min_amount", "max_amount"},
    "spread": {"op", "ref", "months", "start"},
    "cancel": {"op", "refs", "amount"},
    "track": {"op", "theme", "ref", "words", "mcc"},
    "view": {"op", "title", "filter", "group_by", "measure", "share_of", "display"},
    "ask": {"op", "filter", "facts", "month", "ahead", "cannot"},
}
VIEW_FILTER = (
    "direction",
    "labels",
    "refs",
    "words",
    "mcc",
    "type",
    "min_amount",
    "max_amount",
    "from",
    "to",
    "first_day",
    "last_day",
    "weekdays",
    "one_off",
)
GROUPS, MEASURES = ("month", "category", "payee", "type"), ("sum", "count", "average")


def _proposals(conn: sqlite3.Connection) -> None:
    conn.execute(schema("proposals"))


def _ns(cut: str, text: str | None, **kw: Any) -> argparse.Namespace:
    a = argparse.Namespace(
        **{
            k: None
            for k in (
                "payee",
                "key",
                "party",
                "open",
                "over",
                "rows",
                "mcc",
                "tx",
                "tx_type",
                "direction",
                "min_amount",
                "max_amount",
                "months",
                "start",
                "theme",
                "words",
                "label",
                "view",
            )
        }
    )
    a.cut, a.text = cut, text
    for k, v in kw.items():
        setattr(a, k, v)
    return a


def _list(v: Any, what: str, ok: Callable[[str], object]) -> list[str]:
    _need(
        isinstance(v, list) and v and len(v) <= 60 and all(isinstance(x, str) and ok(x) for x in v),
        say("request.bad_list", what=what),
    )
    return list(v)


def _mccs(v: Any) -> list[str]:
    return sorted(
        {
            x.lstrip("0")
            for x in _list(
                v, say("request.field.mcc"), lambda x: re.match(r"^\d{3,4}$", x) and x.strip("0")
            )
        }
    )


def _amount(v: Any, what: str) -> int:
    _need(
        isinstance(v, (str, int, float)) and not isinstance(v, bool) and AMOUNT.match(str(v)),
        say("request.bad_amount", what=what),
    )
    return cents(str(v))


def view_params(prop: Json, refs: Mapping[str, str], rows: Sequence[Row], deny: Set[str]) -> Json:
    """Strict check of a proposed view. -> the params stored and re-executed at every cut
    (analysis.view)."""
    title: Any = prop.get("title")
    f: Any = prop.get("filter")
    _need(isinstance(title, str) and 0 < len(title.strip()) <= 100, say("request.view_title"))
    try:
        pv.assert_clean(title, deny, " ".join(t for t in pv.tokens(title) if t not in names.COMMON))
    except pv.PrivacyError as e:
        raise CorrectionError(say("request.view_title_name")) from e
    _need(isinstance(f, dict) and f, say("request.view_filter"))
    extra = set(f) - set(VIEW_FILTER)
    _need(not extra, say("request.filter_field", fields=", ".join(sorted(map(str, extra)))[:80]))
    _need(f.get("direction") in ("in", "out"), say("request.view_way"))
    p = {"title": title.strip(), "direction": f["direction"]}
    known = set(jd.CATEGORIES) | {e["label"] for e in rows}
    if "labels" in f:
        bad = [x for x in _list(f["labels"], say("request.field.label"), bool) if x not in known]
        _need(not bad, say("request.unknown_label", labels=", ".join(bad)[:80]))
        p["labels"] = sorted(set(f["labels"]))
    if "refs" in f:
        p["keys"] = sorted(
            {refs[r] for r in _list(f["refs"], say("request.field.ref"), lambda x: x in refs)}
        )
    if "words" in f:
        p["words"] = [
            pv.tokens(w)
            for w in _list(f["words"], say("request.field.word"), lambda x: pv.tokens(x))
        ]
    if "mcc" in f:
        p["mcc"] = _mccs(f["mcc"])
    if "type" in f:
        _need(
            isinstance(f["type"], str) and f["type"] in {e["tx_type"] for e in rows},
            say("request.unknown_type"),
        )
        p["type"] = f["type"]
    for k in ("min", "max"):
        if k + "_amount" in f:
            p[k + "_cents"] = _amount(f[k + "_amount"], k + "_amount")
    _need(p.get("min_cents", 0) <= p.get("max_cents", 10**15), say("request.empty_range"))
    for k in ("from", "to"):
        if k in f:
            _need(isinstance(f[k], str) and MONTH.match(f[k]), say("request.bad_month_in", field=k))
            p[k] = f[k]
    _need(p.get("from", "") <= p.get("to", "9999"), say("request.empty_period"))
    if "first_day" in f or "last_day" in f:  # written by code (dates.read), never by the model
        a, b = f.get("first_day"), f.get("last_day")
        _need(
            isinstance(a, str)
            and isinstance(b, str)
            and DAY.match(a)
            and DAY.match(b)
            and a <= b
            and not {"from", "to"} & set(f),
            say("request.empty_period"),
        )
        p.update(first_day=a, last_day=b)
    if "weekdays" in f:  # the same: dates.weekdays, Monday is 0
        days = f["weekdays"]
        _need(
            isinstance(days, list) and days and all(type(x) is int and 0 <= x <= 6 for x in days),
            say("request.empty_period"),
        )
        p["weekdays"] = sorted(set(days))
    if "one_off" in f:
        _need(f["one_off"] is True and p["direction"] == "out", say("request.one_off_way"))
        p["one_off"] = True
    for k, allowed in (("group_by", GROUPS), ("measure", MEASURES)):
        _need(prop.get(k) in allowed, say("request.view_unknown", field=k))
        p[k] = prop[k]
    if "share_of" in prop:
        _need(prop["share_of"] in ("in", "out") and p["measure"] == "sum", say("request.share_of"))
        _need(not set(p.get("labels", ())) & set(jd.INTERNAL), say("request.share_internal"))
        p["share_of"] = prop["share_of"]
    # how the page draws it; the rows and totals are those of the monthly view
    if "display" in prop:
        _need(
            prop["display"] == "trend"
            and p["group_by"] == "month"
            and p["measure"] == "sum"
            and "share_of" not in p,
            say("request.trend_sums"),
        )
        p["display"] = "trend"
    return p


def _as_asked(args: Json, key_ref: Mapping[str, str], ref_of: Json) -> Json:
    """The filter of an earlier question or a saved view, back in the words and refs of a request.
    No title, no amount found."""
    p: Json = args["view"] if isinstance(args.get("view"), dict) else {}
    if "direction" not in p:
        return {}
    f: Json = {k: p[k] for k in ("direction", "mcc", "type", "from", "to", "one_off") if k in p}
    if args.get("only_one_offs"):
        f["one_off"] = True
    if args.get("also"):
        f["direction"] = "both"
    if "labels" in p:
        f["labels"] = [ref_of.get(x, x) for x in p["labels"]]
    if "keys" in p:
        f["refs"] = [key_ref[k] for k in p["keys"] if k in key_ref]
    if "words" in p:
        f["words"] = [" ".join(w) for w in p["words"]]
    f.update(
        {
            k + "_amount": "%d.%02d" % divmod(p[k + "_cents"], 100)
            for k in ("min", "max")
            if k + "_cents" in p
        }
    )
    return dict({"filter": f}, **{k: args[k] for k in ("facts", "month") if args.get(k)})


# a wish to spend less
SPEND_LESS = re.compile(
    r"\b(cort(ar|o|e|es|ando)|economiz(ar|o|ando|e)|reduzi(r|ndo)|gastar? menos|poupar|cut(ting)? "
    r"(\w+ )?(costs?|spending|expenses|back|down)"
    r"|spend less|save money)\b",
    re.I,
)


def question_plan(
    prop: Json,
    refs: Mapping[str, str],
    rows: Sequence[Row],
    deny: Set[str],
    allowed: Set[str] | None,
    made: Mapping[str, str],
    saved: Mapping[str, Json] | None = None,
    text: str = "",
    before: Sequence[Mapping[str, Any]] = (),
) -> Json:
    """Strict check of what the model wants computed for a question. -> {"view": params of the rows,
    "facts", "month", "ahead"}. text: the question. before: the turns it goes on from, latest
    last."""
    extra = set(prop) - OP_FIELDS["ask"]
    _need(not extra, say("request.unknown_field", fields=", ".join(sorted(map(str, extra)))[:80]))
    if allowed is not None:
        _only_chosen(prop, refs, allowed)
    f: Any = prop.get("filter", {})
    _need(isinstance(f, dict), say("request.ask_filter"))
    if "instalments" in (prop.get("facts") or ()) and "saved" not in f:
        # they are card purchases, so the model may see nothing to narrow
        f = dict({"direction": "out"}, **f)
    if isinstance(f.get("labels"), list):
        f = dict(f, labels=[made.get(x, x) if isinstance(x, str) else x for x in f["labels"]])
    facts: Any = prop.get("facts")
    p: Json
    also: Json | None = None
    _need(
        isinstance(facts, list) and facts and all(isinstance(x, str) and x in FACTS for x in facts),
        say("request.ask_fact"),
    )
    if not f and set(facts) <= WHOLE:
        f = {"direction": "both"}  # these look at everything
    if "saved" in f:
        kept = saved or {}
        _need(len(f) == 1 and f["saved"] in kept, say("request.unknown_view"))
        p = {k: x for k, x in kept[f["saved"]].items() if k not in ("share_of", "display", "ahead")}
        p.update(title="x", group_by="month", measure="sum")
    else:
        views: list[Json] = []
        why: CorrectionError | None = None
        for d in ("out", "in") if f.get("direction") == "both" else (f.get("direction"),):
            try:
                views.append(
                    view_params(
                        {
                            "title": "x",
                            "filter": dict(f, direction=d),
                            "group_by": "month",
                            "measure": "sum",
                        },
                        refs,
                        rows,
                        deny,
                    )
                )
            except CorrectionError as e:
                why = e
        if not views and why:
            raise why
        p, also = views[0], views[1] if len(views) > 1 else None
    # everything of the people named, by any means of payment, unless one was asked for
    if allowed is not None:
        for x in [p] + ([also] if also else []):
            x["keys"] = sorted(
                {
                    e["dkey"]
                    for e in rows
                    if e["dkey"] in allowed and e["direction"] == x["direction"]
                }
            )
        p, also = (
            (p, also if also and also["keys"] else None) if p["keys"] or not also else (also, None)
        )
        _need(p["keys"], say("request.no_person_rows"))
    if "saved" not in f:
        for x in [p] + ([also] if also else []):
            if "keys" in x:
                _whole_payee(x, rows, text, before)
    if "instalments" in facts:
        # every instalment is a card purchase, and the card has more than one type for them
        p.pop("type", None)
    cannot: Any = prop.get("cannot", [])
    _need(
        isinstance(cannot, list) and all(isinstance(x, str) and x in WHY_NOT for x in cannot),
        say("request.unknown_why"),
    )
    month: Any = prop.get("month")
    ahead: Any = prop.get("ahead")
    _need(month is None or isinstance(month, str) and MONTH.match(month), say("request.bad_month"))
    _need(ahead is None or type(ahead) is int and 1 <= ahead <= 24, say("request.ahead"))
    return {
        "view": p,
        "facts": [x for x in FACTS if x in facts],
        "month": month,
        "ahead": ahead or 12,
        "cannot": [x for x in WHY_NOT if x in cannot],
        "saved": "saved" in f,
        "also": also,
    }


def _made(text: str, made: Mapping[str, str]) -> str:
    """The request with every category the person made replaced by its ref, and so is any word of
    one that is not an ordinary word: it could be a name the local check does not know. made: {ref:
    label}."""
    odd: dict[str, str] = {}
    for r in sorted(made, reverse=True):
        odd.update(
            {
                w: r
                for w in pv.unknown_words(made[r].split("_"))
                if w not in names.COMMON and len(w) > 2
            }
        )
    ws = [(m.start(), m.end(), pv.fold(m.group())) for m in re.finditer(r"[^\W\d_]+", text)]
    out, at, n = [], 0, 0
    while n < len(ws):
        fit = [
            (len(lab.split("_")), r)
            for r, lab in made.items()
            if [w[2] for w in ws[n : n + len(lab.split("_"))]] == lab.split("_")
        ]
        size, ref = max(fit) if fit else (1, odd.get(ws[n][2]))
        if ref:
            out += [text[at : ws[n][0]], ref]
            at = ws[n + size - 1][1]
        n += size
    return "".join(out + [text[at:]])


def _unnamed(text: str, rows: Sequence[Row]) -> str:
    """The folded text without the words for a means of payment that are part of the name of one of
    these payees: "doc marmitas" is not a DOC."""
    ws = re.findall(r"[^\W_]+", pv.fold(text))
    pairs = {x for e in rows for x in zip(*[pv.tokens(e["descriptor"])[n:] for n in (0, 1)])}
    pairs = {x for x in pairs if not {*x} <= pv.PAYMENT_WORDS}
    out = [
        w
        for n, w in enumerate(ws)
        if not MEANS.fullmatch(w)
        or not {(w, *ws[n + 1 : n + 2]), (*ws[max(n - 1, 0) : n], w)} & pairs
    ]
    return " ".join(out)


def _whole_payee(
    p: Json, rows: Sequence[Row], text: str, before: Sequence[Mapping[str, Any]]
) -> None:
    """The filter of a question about a payee, widened to every payment of the same payee in that
    direction, as a correction covers: the model is shown one ref for each means of payment, and
    picks one. Only a means that the person names narrows it, now or in the questions it goes on
    from."""

    def who(dkey: str) -> str:  # the payee of judgment.party_key, in either direction
        key = jd.party_key(dkey)
        return key.rsplit("|", 1)[0] if key.startswith(("id:", "desc:", "merchant:")) else key

    asked = {who(k) for k in p["keys"]}
    mine = [e for e in rows if e["direction"] == p["direction"] and who(e["dkey"]) in asked]
    if not mine:
        return
    said = _unnamed(text, mine)
    for t in reversed(before):
        if MEANS.search(said):
            break
        if asked == {who(k) for k in (t["args"].get("view") or {}).get("keys", ())}:
            said = _unnamed(t["shown"], mine)
    types = {TYPE_WORDS[t] for t in pv.tokens(said) if t in TYPE_WORDS}
    if types and NOT_BY.search(said):
        types = {e["tx_type"] or "" for e in mine} - types
        p.pop("type", None)
    elif len(types) == 1 and (
        types <= {e["tx_type"] for e in rows} or BY.search(said)
    ):  # a word that no payment here has as its means is no means, unless it is put as one
        p["type"] = min(types)
    elif types or not MEANS.search(said):
        p.pop("type", None)
    by = [e for e in mine if (e["tx_type"] or "") in types]
    p["keys"] = sorted({e["dkey"] for e in by or mine})


def _named_type(text: str, have: Set[str]) -> str | None:
    """The payment type the person limits the request to, or None: "os pix para X" is not "o que
    mando para X"."""
    said = {TYPE_WORDS[t] for t in pv.tokens(text) if t in TYPE_WORDS}
    said = {t for t in said if t in have or t in ("PIX", "TED")}
    return said.pop() if len(said) == 1 else None


def _only_chosen(prop: Json, refs: Mapping[str, str], allowed: Set[str]) -> None:
    """The request named someone: every ref of the reply must be theirs, and a view or theme must
    use one."""
    f: Json = prop["filter"] if isinstance(prop.get("filter"), dict) else {}
    refs_in = [prop.get("ref")] + [
        r for x in (prop.get("refs"), f.get("refs")) if isinstance(x, list) for r in x
    ]
    used = [r for r in refs_in if isinstance(r, str) and r in refs]
    _need(all(refs[r] in allowed for r in used), say("request.other_payee"))
    _need(used or prop.get("op") not in ("track", "view", "ask"), say("request.left_out"))


def _to_args(
    prop: Any,
    refs: Mapping[str, str],
    rows: Sequence[Row],
    deny: Set[str],
    cut: str,
    text: str,
    about: Json | None = None,
    allowed: Set[str] | None = None,
    made: Mapping[str, str] | None = None,
    mine: Sequence[Row] = (),
    one: bool = False,
) -> argparse.Namespace:
    """The model's proposal, not checked yet -> argparse-like namespace for _plan(). Raises
    CorrectionError on anything off. mine: the rows about covers. allowed: the decision keys of
    whoever the request names; made: {ref: category the person made}; one: it is about one
    payment."""
    from cashflow.chat import helping  # it describes the operations defined here

    _need(isinstance(prop, dict), say("request.not_object"))
    prop, made = dict(prop), made or {}
    if isinstance(prop.get("label"), str):
        prop["label"] = made.get(prop["label"], prop["label"])
    if isinstance(prop.get("filter"), dict) and isinstance(prop["filter"].get("labels"), list):
        prop["filter"] = dict(
            prop["filter"],
            labels=[made.get(x, x) if isinstance(x, str) else x for x in prop["filter"]["labels"]],
        )
    op = prop.get("op")
    _need(op != "refuse", helping.why_not(text, prop.get("why")))  # never the model's own words
    _need(isinstance(op, str) and op in OP_FIELDS, say("request.unsupported"))
    _need(not about or op in ("reclassify", "spread"), say("request.say_what"))
    extra = set(prop) - OP_FIELDS[op]
    _need(not extra, say("request.unknown_field", fields=", ".join(sorted(map(str, extra)))[:80]))
    if allowed is not None and not about:
        _only_chosen(prop, refs, allowed)
    ref = prop.get("ref")
    _need(ref is None or isinstance(ref, str) and ref in refs, say("request.unknown_ref"))
    if op == "view":
        f = prop.get("filter")
        if (
            isinstance(f, dict)
            and isinstance(f.get("to"), str)
            and not intent.names_end(text, f["to"])
        ):
            prop["filter"] = {k: x for k, x in f.items() if k != "to"}  # nobody asked for an end
        return _ns(cut, text, correct="view", view=view_params(prop, refs, rows, deny))
    if op == "cancel":
        rs = prop.get("refs")
        _need(
            isinstance(rs, list)
            and len(rs) == 2
            and all(isinstance(r, str) and r in refs for r in rs),
            say("request.cancel_two"),
        )
        amt = _amount(prop.get("amount"), "amount")
        tx = [
            [e["key"] for e in rows if e["dkey"] == refs[r] and abs(e["cents"] - amt) <= 1]
            for r in rs
        ]
        _need(all(len(t) == 1 for t in tx), say("request.cancel_which"))
        return _ns(cut, text, correct="cancel", tx=[tx[0][0], tx[1][0]])
    if op == "track":
        words = (
            _list(prop["words"], say("request.field.theme_word"), lambda w: pv.tokens(w))
            if prop.get("words")
            else []
        )
        _need(
            isinstance(prop.get("theme"), str) and LABEL.match(prop["theme"]),
            say("request.theme_name"),
        )
        _need(
            not any(set(pv.tokens(w)) <= pv.PAYMENT_WORDS for w in words),
            say("request.theme_generic"),
        )
        _need(words or prop.get("mcc") or ref, say("request.theme_empty"))
        # someone was named: words or codes would bring in other people's rows
        if allowed is not None:
            return _ns(cut, text, correct="track", theme=prop["theme"], key=refs[ref])
        return _ns(
            cut,
            text,
            correct="track",
            theme=prop["theme"],
            key=refs.get(ref),
            words=",".join(words) or None,
            mcc=",".join(_mccs(prop["mcc"])) if prop.get("mcc") else None,
        )
    _need(ref, say("request.which_payee"))
    key = refs[ref]
    _need(about or one or not key.startswith("label:"), say("request.generic_item"))
    target: Json = (
        {"tx": [e["key"] for e in rows if e["dkey"] == key]}
        if key.startswith("row:")
        else {"key": key}
    )
    target = dict(about or target)
    if op == "spread":
        if about:  # the rows the question lists, and no other
            target = {"tx": [e["key"] for e in mine]}
        _need(
            type(prop.get("months")) is int and 2 <= prop["months"] <= 120,
            say("request.spread_months"),
        )
        _need(
            prop.get("start") is None
            or isinstance(prop["start"], str)
            and MONTH.match(prop["start"]),
            say("request.spread_start"),
        )
        return _ns(
            cut, text, correct="spread", months=prop["months"], start=prop.get("start"), **target
        )
    _need(
        isinstance(prop.get("label"), str) and LABEL.match(prop["label"]), say("request.bad_label")
    )
    lim = {
        k: brl(_amount(prop[k], k)) for k in ("min_amount", "max_amount") if prop.get(k) is not None
    }
    if "tx" not in target:  # the payee by any means of payment, unless the person names one
        party = jd.party_key(key)
        have = {e["tx_type"] for e in mine or rows if jd.party_key(e["dkey"]) == party}
        typ = _named_type(text, {t for t in have if t})
        typ = typ if not about or typ in have else None
        target = dict(about or {"party": party}, **({"tx_type": typ} if typ else {}))
    if about:
        _need(prop["label"] not in jd.OPEN, say("request.not_a_purpose"))
        # an amount range is not read together with a list of transactions: apply it here
        if "tx" in about and lim:
            lo, hi = cents(lim.pop("min_amount", "0")), cents(lim.pop("max_amount", "999999999"))
            target["tx"] = [
                e["key"] for e in rows if e["key"] in about["tx"] and lo <= e["cents"] <= hi
            ]
            _need(target["tx"], say("request.none_in_range"))
    return _ns(cut, text, correct="reclassify", label=prop["label"], **dict(target, **lim))


def _copy(conn: sqlite3.Connection, cut: str) -> tuple[sqlite3.Connection, Ledger]:
    """In-memory copy with the ledger of `cut`: a preview never touches the store. -> (copy,
    ledger)"""
    conn.commit()
    mem = sqlite3.connect(":memory:")
    conn.backup(mem)
    return mem, build(mem, cut)


def _hits(kind: str, p: Json, rows: Sequence[Row], an: Analysis) -> list[Row]:
    if kind == "view":
        keys = set(an["views"][-1]["rows"])
        return [e for e in rows if e["key"] in keys]
    if kind == "track":
        return [
            e for e in rows if e["direction"] == "out" and any(jd.matches(q, e) for q in p["any"])
        ]
    return [e for e in rows if jd.matches(p, e)]


def _diff(a: Analysis, b: Analysis) -> tuple[list[Json], list[Json]]:
    """Category x month cells that move between two analyses."""
    cells = [
        {
            (c["direction"], c["label"], m): v
            for c in x["categories"]
            for m, v in list(c["months"].items()) + [(None, c["total"])]
        }
        for x in (a, b)
    ]
    out = [
        {
            "direction": k[0],
            "label": k[1],
            "month": k[2],
            "before": cells[0].get(k, "0.00"),
            "after": cells[1].get(k, "0.00"),
        }
        for k in sorted(set(cells[0]) | set(cells[1]), key=lambda k: (k[0], k[1], k[2] or ""))
        if cells[0].get(k, "0.00") != cells[1].get(k, "0.00")
    ]
    return [x for x in out if not x["month"]], [x for x in out if x["month"]]


def moved(hit: Sequence[Row], label: str) -> list[tuple[str, int, int]]:
    """[(category, rows, cents)] of the rows that already had a category and get another."""
    by: dict[str, tuple[int, int]] = {}
    for e in hit:
        if e["label"] not in jd.OPEN and e["label"] != label:
            n, c = by.get(e["label"], (0, 0))
            by[e["label"]] = n + 1, c + e["cents"]
    return [(k, n, c) for k, (n, c) in sorted(by.items(), key=lambda x: (-x[1][1], x[0]))]


def _summary(
    kind: str, p: Json, hit: Sequence[Row], view: View | None, cut: str, first: str
) -> str:
    """One Portuguese sentence for the person to confirm. Names are masked."""
    every = sorted({e["name"] for e in hit})
    who = ", ".join(every[:3]) + (" e mais %d" % (len(every) - 3) if len(every) > 3 else "")
    way = {"in": "entradas", "out": "saídas"}
    n = "%d lançamento%s" % (len(hit), "" if len(hit) == 1 else "s")
    tot = "R$ %s" % brl(sum(e["cents"] for e in hit))
    lim = "".join(
        " %s R$ %s" % (w, brl(p[k]))
        for k, w in (("min_cents", "a partir de"), ("max_cents", "até"))
        if k in p
    )
    if kind == "reclassify":
        return 'Marcar %s (%s%s) como "%s": %s, %s. Vale também para %s.' % (
            who,
            " e ".join(way[d] for d in sorted({e["direction"] for e in hit})),
            lim,
            p["label"],
            n,
            tot,
            "nenhum outro lançamento" if "tx" in p else "os próximos iguais",
        ) + "".join(
            ' Já tinham categoria e mudam: %d de "%s", R$ %s.' % (n, lab, brl(c))
            for lab, n, c in moved(hit, p["label"])
        )
    if kind == "spread":
        at = spread_starts(p, hit, cut) if p.get("start") else []
        start = " a partir de %s" % " e ".join(at) if at else ""
        if at and at != [p["start"]]:
            start += " (pedido: %s; nenhuma parcela conta antes do mês do pagamento)" % p["start"]
        return (
            "Distribuir %s (%s, %s) em %d parcelas mensais%s. O valor pago não muda, só os meses "
            "em que ele conta." % (who, n, tot, p["months"], start)
        )
    if kind == "cancel":
        return (
            "Tirar dos totais dois lançamentos que se anulam (%s): R$ %s de entrada e o mesmo de "
            "saída." % (who, brl(hit[0]["cents"]))
        )
    if kind == "track":
        return 'Acompanhar o tema "%s": %s até agora, %s (%s). Nenhum total muda.' % (
            p["theme"],
            n,
            tot,
            who or "nenhum favorecido",
        )
    a, b = (p["first_day"], p["last_day"]) if "first_day" in p else view_period(p, first)
    return 'Nova visão "%s": %s, %s por %s; %s no período, %s; nenhum total muda.' % (
        p["title"],
        way[p["direction"]],
        {"sum": "soma", "count": "contagem", "average": "valor médio"}[p["measure"]],
        {"month": "mês", "category": "categoria", "payee": "favorecido", "type": "tipo"}[
            p["group_by"]
        ],
        n,
        "de %s a %s. O que vem depois de %s não entra" % (a, b, b)
        if b
        else "de %s em diante. Recalculada a cada mês" % a,
    )


def _refused(code: str, reason: str, calls: int = 0) -> Json:
    return {"status": "refused", "code": code, "reason": reason, "calls": calls}


def _resolve_about(
    mem: sqlite3.Connection,
    rows: Sequence[Row],
    deny: Set[str],
    last: str,
    text: str,
    choices: Sequence[str],
    name: str,
) -> Json:
    """names.resolve when the payee is already known: a name that may be that payee's is that
    payee's, unasked."""
    taken: list[str] = []
    left = list(choices)
    while True:
        got = names.resolve(mem, rows, deny, last, text, taken)
        options = [c["choice"] for c in got.get("candidates", ())]
        pick = name if name in options else left.pop(0) if left and left[0] in options else None
        if pick is None:
            return got
        taken.append(pick)


def propose(
    conn: sqlite3.Connection,
    cut: str,
    text: str,
    client: llm.Caller | None,
    choices: Sequence[str] = (),
    about: Json | None = None,
    labels: Sequence[str] = (),
    questions: bool = False,
    turns: Sequence[Json] = (),
    chosen: dict[str, str] | None = None,
    again: bool = False,
    kept: reuse.Kept | None = None,
) -> Json:
    """One request in plain language. Stores nothing but a pending proposal; never prints, never
    raises on a bad request. -> {"status": "proposed", "id", "kind", "summary", "params", "rows",
        "rows_total", "preview", "calls": 1}
       {"status": "which_one", "question", "mention", "nth", "candidates": [...], "calls": 0}:
        call again with the same text and choices=[<"choice" of the candidate picked>], one per
        question, in the order asked
       {"status": "refused", "code", "reason", "calls": 0 or 1}
       {"status": "question", "id", "plan", "shown", "words", "made", "calls": 1} or
       {"status": "no_answer", "why", "calls": 1}: only with questions=True. Nothing is proposed;
        the caller computes and writes the answer (questions.py)
       {"status": "unclear", "id", "about", "options", "calls": 1}: only with questions=True, when
        the request fits several things (asking.py); no options if again is true, because the person
        was already asked. chosen: the option picked
       {"status": "changed", ...as proposed}: from confirm, when corrections were added since the
        preview
    about: the request is about this payee and can land on no other: {"party": <payee and
    direction>}, narrowed by "open" and "over" (see judgment.scoped), or {"tx": [<ledger keys of one
    decision key>]} when the bank identifies no payee. Only that payee is listed to the model.
    labels: categories the person made in other months, masked like the rest. kept: the questions
    read before (reuse.Kept); one found there takes no call, and "calls" is 0. keys: every row
    covered. rows: the first 200: key, date, month, direction, amount, name (masked), label.
    preview: totals before and after, the categories and category months that move, the view or
    theme it would add. The preview is computed on an in-memory copy."""
    last = conn.execute("SELECT MAX(cut) FROM raw_responses").fetchone()[0]
    if not last or cut < last:
        return _refused(
            "cut", say("request.run_first") if not last else say("request.data_ahead", cut=last)
        )
    if not text or not text.strip() or len(text) > 1000:
        return _refused("text", say("request.too_long"))
    mem, led = _copy(conn, last)
    try:
        return _propose(
            conn,
            mem,
            led,
            last,
            cut,
            text,
            client,
            choices,
            about,
            labels,
            questions,
            turns,
            chosen,
            again,
            kept,
        )
    finally:
        mem.close()


def _propose(
    conn: sqlite3.Connection,
    mem: sqlite3.Connection,
    led: Ledger,
    last: str,
    cut: str,
    text: str,
    client: llm.Caller | None,
    choices: Sequence[str],
    about: Json | None,
    labels: Sequence[str],
    questions: bool,
    turns: Sequence[Json],
    chosen: dict[str, str] | None = None,
    again: bool = False,
    kept: reuse.Kept | None = None,
) -> Json:
    rows = jd.resolve(mem, last, None)
    before = analyse(mem, rows, led)
    deny = pv.deny_words(mem)
    mine = jd.covers(mem, rows, last, about) if about else []
    if about and len({jd.party_key(e["dkey"]) for e in mine}) != 1:
        return _refused("about", say("request.not_here"))
    got = (
        _resolve_about(mem, rows, deny, last, text, choices, mine[0]["name"])
        if about
        else names.resolve(mem, rows, deny, last, text, choices)
    )
    nobody = (
        say("request.nobody", names=", ".join(x for x, _ in got["unknown"]))
        if got.get("unknown")
        else None
    )
    if nobody and not questions:
        return _refused("no_match", nobody + " " + say("request.nothing_sent"))
    if "which" in got:
        return {
            "status": "which_one",
            "question": say("which.question", mention=got["which"]),
            "mention": got["which"],
            "nth": got["nth"],
            "candidates": got["candidates"],
            "calls": 0,
        }
    if chosen and "key" in chosen:  # the payee picked, by any means of payment, and no other
        got = dict(
            got,
            allowed={
                e["dkey"] for e in rows if jd.party_key(e["dkey"]) == jd.party_key(chosen["key"])
            },
            unknown=[],
        )
        got["keys"], nobody = set(got["keys"]) | got["allowed"], None
    basis = _basis(conn)
    made = {
        "C%d" % n: x
        for n, x in enumerate(
            sorted(
                (
                    {e["label"] for e in rows}
                    | set(labels)
                    | {
                        x["params"]["label"]
                        for x in dec.corrections(conn, "9999")
                        if x["kind"] == "reclassify"
                    }
                )
                - set(jd.CATEGORIES)
            ),
            1,
        )
    }
    ref_of = {x: r for r, x in made.items()}
    words = _made(got["text"], made)
    try:
        pv.assert_clean(json.dumps(words), deny, words)
    except pv.PrivacyError as e:
        return _refused(
            "privacy", say("request.still_number" if "CPF" in str(e) else "request.still_name")
        )
    try:
        span = None if about else dates.read(got["text"], max(e["date"] for e in rows))
    except dates.BadDate as e:
        return _refused("days", say(e.key, **e.values))
    inherited = False
    week = None if about else dates.weekdays(got["text"])
    which: dates.BadDate | None = None  # days a question names that cannot be counted
    if questions and not about:
        try:
            span, week = dates.ask(got["text"], max(e["date"] for e in rows))
        except dates.BadDate as e:
            which = e
    week_before = False
    said_before = (turns or [{"args": {}}])[-1]["args"].get("view") or {}
    # "and in restaurants?" after a range of days
    if not span and not about and "first_day" in said_before and intent.follows_on(got["text"]):
        span = dates.Span(
            said_before["first_day"], said_before["last_day"], bool(said_before.get("guessed"))
        )
        inherited = True
    # "and in restaurants?", "and in July?" after weekends
    if not week and not span and not about and "weekdays" in said_before:
        follows = intent.FOLLOWS.search(intent.fold(got["text"]))
        if follows and not dates.EVERY_DAY.search(intent.fold(got["text"])):
            week, week_before = list(said_before["weekdays"]), True
    if client is None:
        return _refused("no_model", say("request.model_off"))
    groups: dict[str, Json] = {}
    for row in rows:
        g = groups.setdefault(row["dkey"], {"value": 0, "rows": 0, "e": row})
        g["value"] += row["cents"]
        g["rows"] += 1
    said = {
        t
        for t in pv.tokens(words)
        if t not in names.COMMON and t not in pv.PAYMENT_WORDS and len(t) > 2
    }
    ranked = sorted(groups, key=lambda k: (-groups[k]["value"], k))
    listed = set(ranked[:TEXT_LIMIT]) | got["keys"]
    listed |= set([k for k in ranked if said & set(pv.tokens(groups[k]["e"]["name"]))][:50])
    turns = reuse.context(got["text"], turns, conversation.TURNS)
    turns = [
        t
        for t in turns
        if questions and not about and conversation.safe(mem, rows, deny, last, t["shown"])
    ]
    was = " ".join(t["shown"] for t in turns)

    def called(shown: str) -> set[str]:
        """The keys of the payees a text calls "Person A" or "Business K", in either language."""
        shown = re.sub(r"\bPessoa(?= [A-Z]{1,3}\b)", "Person", shown)
        shown = re.sub(r"\bEmpresa(?= [A-Z]{1,3}\b)", "Business", shown)
        told = {m.split(" (")[0] for m in PSEUDONYM.findall(shown)}
        return {e["dkey"] for e in rows if e["name"].split(" (")[0] in told}

    listed |= called(was) | called(got["text"])
    listed |= {k for t in turns for k in (t["args"].get("view") or {}).get("keys", ())} & set(
        groups
    )
    if about:
        listed = {mine[0]["dkey"]}
        groups[mine[0]["dkey"]].update(e=mine[0], rows=len(mine))
    refs: dict[str, str] = {}
    items: list[Json] = []
    for n, k in enumerate(sorted(listed), 1):
        row = groups[k]["e"]
        refs["K%d" % n] = k
        items.append(
            {
                "ref": "K%d" % n,
                "name": row["name"],
                "direction": row["direction"],
                "type": row["tx_type"],
                "label": ref_of.get(row["label"], row["label"]),
                "rows": groups[k]["rows"],
            }
        )
    if about and len({e["tx_type"] for e in mine}) > 1:
        items[0]["type"] = ", ".join(sorted({e["tx_type"] or "-" for e in mine}))
    key_ref = {k: r for r, k in refs.items()}
    earlier = [
        dict(
            {
                "request": _made(t["shown"], made),
                "last_month": t["cut"][:7],
                "was": {"question": "ask"}.get(t["status"], "a change or a view"),
            },
            **_as_asked(t["args"], key_ref, ref_of),
        )
        for t in turns
    ]
    saved: dict[str, Json] = {}
    if questions and not about:
        for x in dec.corrections(conn, cut):
            if x["kind"] == "view":
                saved["V%d" % (len(saved) + 1)] = x["params"]
    more: Json = dict(
        {"earlier": earlier} if earlier else {},
        **(
            {
                "saved": [
                    dict({"ref": r}, **_as_asked({"view": p}, key_ref, ref_of))
                    for r, p in sorted(saved.items())
                ]
            }
            if saved
            else {}
        ),
    )
    if chosen:
        more["chosen"] = asking.in_words(chosen, dict(ref_of, **key_ref))
    body = json.dumps(
        {
            "request": words,
            "last_month": last[:7],
            "refs": items,
            "categories": sorted(jd.CATEGORIES) + list(made),
            "types": sorted({e["tx_type"] for e in rows if e["tx_type"]}),
            **more,
        },
        ensure_ascii=False,
    )
    try:
        pv.assert_clean(
            body,
            deny,
            " ".join(
                [words]
                + [t["request"] for t in earlier]
                + [
                    w
                    for k in ("earlier", "saved")
                    for t in more.get(k, ())
                    for w in t.get("filter", {}).get("words", ())
                ]
                + [it["name"] for it in items]
            ),
        )
    except pv.PrivacyError:
        return _refused("privacy", say("request.list_unsafe"))
    try:
        # they describe, or read, the operations defined here
        from cashflow.chat import helping, pointing

        tell = (
            ASK
            + helping.PROMPT
            + (asking.NO_MORE if again else asking.PROMPT)
            + (asking.CHOSEN if chosen else "")
            + (EARLIER if earlier else "")
            + (SAVED if saved else "")
        )
        system = (
            TEXT_SYSTEM + (ABOUT if about else tell if questions else "") + (MADE if made else "")
        )
        key = None
        # what the reading depends on besides the message, in names that outlast this call
        if kept and questions and not about:
            # "mercado" names a category, whatever new payee is called that
            kinds = reuse.category_words(got["text"])
            named = got["keys"] | {
                k for k in groups if (said - kinds) & set(pv.tokens(groups[k]["e"]["name"]))
            }
            key = kept.key(
                "reading",
                reuse.same(text),
                [
                    TEXT_SYSTEM,
                    ASK,
                    helping.PROMPT,
                    asking.NO_MORE,
                    asking.PROMPT,
                    asking.CHOSEN,
                    EARLIER,
                    SAVED,
                    MADE,
                ],
                again,
                chosen,
                reuse.before(got["text"], turns, bool(named or kinds)),
                sorted((k, groups[k]["e"]["name"]) for k in named),
                sorted(got["allowed"]) if got["allowed"] is not None else None,
                sorted(x for x, _ in got["unknown"]),
                sorted(made.values()),
                sorted(saved.items()),
                sorted({e["tx_type"] for e in rows if said & set(pv.tokens(e["tx_type"]))}),
            )
        found = kept.reading(key, last[:7], key_ref) if key and kept else None
        steps.on("reading_again" if found else "reading")
        r: Mapping[str, Any] = (
            {"ok": True, "text": found} if found else client.call("haiku", system, body)
        )
        if found:
            steps.note(reply=found)
        else:
            steps.reply(r)
        steps.on("plan")
    except BudgetExceeded as e:
        return _refused("budget", say("request.budget", why=e))
    call, used = None, 0 if found else 1
    if not found:
        call = conn.execute(
            "INSERT INTO llm_calls (cut, tier, model_id, fields_sent, items, prompt, reply, ok,"
            " error, tokens_in, tokens_out, cost_usd, ms, claude_ms, api_ms, tokens_new,"
            " tokens_cache_write, tokens_cache_read)"
            " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (
                cut,
                "haiku",
                r["model_id"],
                json.dumps(["request", "last_month", "refs", "categories", "types"] + sorted(more)),
                len(items),
                body,
                r["text"],
                int(r["ok"]),
                r["error"],
                r["tokens_in"],
                r["tokens_out"],
                r["cost_usd"],
            )
            + dec.measured(r),
        ).lastrowid
    _proposals(conn)

    def store(proposal: str, args: str | None, status: str) -> int:
        pid = conn.execute(
            "INSERT INTO correction_proposals (cut, text, proposal, args, status, llm_call) VALUES"
            " (?,?,?,?,?,?)",
            (cut, text, proposal, args, status, call),
        ).lastrowid
        conn.commit()
        return pid or 0

    # allowed: whoever the request names; with it the caller may still answer the part that can be
    # answered
    asked = {
        "status": "no_answer",
        "words": words,
        "made": made,
        "earlier": earlier,
        "shown": got["text"],
        "allowed": got["allowed"],
        "calls": 1,
        "last": turns[-1]["args"] if turns else {},
        "unknown": got["unknown"],
    }
    op = None
    try:
        _need(r["ok"], say("request.call_failed"))
        m = re.search(r"\{.*\}", r["text"], re.S)
        prop: Any = json.loads(m.group()) if m else None
        read = prop  # as the model sent it: what is kept
        if inherited and (
            not isinstance(prop, dict)
            or prop.get("op") != "ask"
            or set(map(str, prop.get("facts") or ())) <= WHOLE
        ):
            span = None  # it goes on to something that is not about those days
        if week_before and (
            not isinstance(prop, dict)
            or prop.get("op") != "ask"
            or set(map(str, prop.get("facts") or ())) <= WHOLE
        ):
            week = None
        if (  # the model gave up on a question that code can read
            questions
            and not about
            and isinstance(prop, dict)
            and (prop.get("op"), prop.get("why")) in (("no_answer", "outside"), ("refuse", None))
        ):
            sure = (got["allowed"] or set()) | called(got["text"])
            prop = plain.reading(words, text, sure, rows, refs, made) or prop
        if (
            which
            and isinstance(prop, dict)
            and (
                prop.get("op") in ("view", "ask")
                or prop.get("op") in ("refuse", "no_answer")
                and prop.get("why") != "advice"
                and plain.about_money(text)
            )
        ):
            return _refused("days", say(which.key, **which.values), 1)
        if (
            (span or week)
            and isinstance(prop, dict)
            and (
                prop.get("op") in ("view", "ask")
                or questions
                and got["allowed"] is None
                and prop.get("op") in ("refuse", "no_answer")
                and not dates.HOLIDAYS.search(intent.fold(text))
                and (span or prop.get("why") != "advice")
                and plain.about_money(text)
            )
        ):
            prop = dates.put(prop, span, text, week)
        elif not span and isinstance(prop, dict) and isinstance(prop.get("filter"), dict):
            # code saw no days
            prop["filter"] = {
                k: x
                for k, x in prop["filter"].items()
                if k not in ("first_day", "last_day", "weekdays")
            }
        prop = asking.keep(prop, chosen) if chosen else prop
        op = prop.get("op") if questions and not about and isinstance(prop, dict) else None
        # the words themselves say which
        if op == "unclear" and intent.topics(text) and prop.get("about") == "meaning":
            op, prop = (
                "ask",
                {"op": "ask", "filter": {"direction": "out"}, "facts": intent.topics(text)},
            )
        if op == "unclear":
            if "labels" in prop and isinstance(prop["labels"], list):
                prop["labels"] = [
                    made.get(x, x) if isinstance(x, str) else x for x in prop["labels"]
                ]
            known = {e["label"] for e in rows} | set(jd.CATEGORIES)
            opts = [] if again else asking.options(prop, refs, rows, got["allowed"], known, FACTS)
            alone = (
                opts[0]
                if len(opts) == 1 and len(prop.get("refs") or ()) > 1 and "key" in opts[0]
                else None
            )
            opts = opts if len(opts) > 1 else []
            pid = store(
                json.dumps(prop, sort_keys=True),
                json.dumps({"options": opts, "shown": got["text"]}),
                "unclear",
            )
            if alone:  # several refs of one payee: there is nothing to ask
                return _propose(
                    conn,
                    mem,
                    led,
                    last,
                    cut,
                    text,
                    client,
                    choices,
                    about,
                    labels,
                    questions,
                    turns,
                    alone,
                    True,
                )
            return {
                "status": "unclear",
                "id": pid,
                "about": prop.get("about"),
                "options": opts,
                "calls": 1,
            }
        if op == "no_answer":
            _need(prop.get("why") in WHY_NOT, say("request.no_why"))
            pid = store(
                json.dumps(prop, sort_keys=True), json.dumps({"shown": got["text"]}), "no_answer"
            )
            return dict(asked, id=pid, why=prop["why"])
        if op == "help":
            pid = store(
                json.dumps(prop, sort_keys=True), json.dumps({"shown": got["text"]}), "help"
            )
            return {"status": "help", "id": pid, "topic": prop.get("topic"), "calls": 1}
        if op == "ask":
            goes_on = turns if intent.FOLLOWS.search(intent.fold(text)) else []
            plan = question_plan(
                prop, refs, rows, deny, got["allowed"], made, saved, got["text"], goes_on
            )
            if found and kept:
                kept.used("reading")
            elif key and kept:
                kept.keep_reading(
                    key, last[:7] if span or reuse.timed(text, plan) else "", read, refs, named
                )
            if span and span.guessed:
                for p in [plan["view"]] + [plan["also"]] * bool(plan["also"]):
                    p["guessed"] = True
            pid = store(
                json.dumps(prop, sort_keys=True),
                json.dumps(dict(plan, shown=got["text"]), sort_keys=True),
                "question",
            )
            return {
                "status": "question",
                "id": pid,
                "plan": plan,
                "shown": got["text"],
                "words": words,
                "made": made,
                "earlier": earlier,
                "last": asked["last"],
                "unknown": got["unknown"],
                "calls": used,
            }
        _need(not isinstance(prop, dict) or prop.get("op") != "ask", say("request.unsupported"))
        # it would act on somebody else
        if (
            nobody
            and got["allowed"] is None
            and isinstance(prop, dict)
            and prop.get("op") != "refuse"
        ):
            store(r["text"], None, "refused")
            return _refused("no_match", nobody + " " + say("request.nothing_changed"), 1)
        a = _to_args(
            prop,
            refs,
            rows,
            deny,
            cut,
            text,
            about,
            got["allowed"],
            made,
            mine,
            bool(chosen and "tx" in chosen),
        )
        if span and span.guessed and a.correct == "view":
            a.view["guessed"] = True
        # the one payment picked
        if chosen and "tx" in chosen and a.correct in ("reclassify", "spread"):
            a.tx, a.key, a.party, a.tx_type, a.min_amount, a.max_amount = (
                [chosen["tx"]],
                None,
                None,
                None,
                None,
                None,
            )
        out = _preview(mem, rows, led, before, a, last)
    except (CorrectionError, ValueError, TypeError) as e:
        if found and kept:  # it no longer fits the data: the model reads the message again
            kept.fresh = True
            return _propose(
                conn,
                mem,
                led,
                last,
                cut,
                text,
                client,
                choices,
                about,
                labels,
                questions,
                turns,
                chosen,
                again,
                kept,
            )
        pid = store(r["text"], None, "refused")
        if (
            op == "ask"
            or op == "refuse"
            and (
                "?" in text
                or SPEND_LESS.search(text)
                or str(e) == say("refuse.other")
                and not pointing.ACTS.search(intent.fold(text))
            )
        ):
            return dict(asked, id=pid, why="outside", reason=str(e))
        if nobody and got["allowed"] is None:
            return _refused("no_match", nobody + " " + say("request.nothing_changed"), 1)
        return _refused(
            "model_refused" if r["ok"] and '"refuse"' in r["text"] else "invalid",
            str(e) if isinstance(e, CorrectionError) else say("request.not_json"),
            1,
        )
    # shown: the request as typed, names replaced; basis: the last correction this preview knew
    # about
    pid = store(
        json.dumps(prop, sort_keys=True),
        json.dumps(
            dict(vars(a), shown=got["text"], basis=basis, keys=out["keys"] if about else None),
            sort_keys=True,
        ),
        "proposed",
    )
    return dict(out, status="proposed", id=pid, calls=1)


def _basis(conn: sqlite3.Connection) -> int:
    return int(conn.execute("SELECT COALESCE(MAX(id), 0) FROM corrections").fetchone()[0])


def _preview(
    mem: sqlite3.Connection,
    rows: Sequence[Row],
    led: Ledger,
    before: Analysis,
    a: argparse.Namespace,
    last: str,
) -> Json:
    """Apply a typed correction to the in-memory copy -> what it covers and the totals before and
    after."""
    p, _ = _plan(mem, a)
    cid = dec.add_correction(mem, last, a.correct, p, None)
    new = jd.resolve(mem, last, None)
    after = analyse(mem, new, led)
    hit = _hits(a.correct, p, rows, after)
    if a.correct == "reclassify":  # the rows it decides, not all it fits
        ids = {i for (i,) in mem.execute("SELECT id FROM decisions WHERE correction=?", (cid,))}
        keys = {e["key"] for e in new if e["decision"] in ids}
        hit = [e for e in rows if e["key"] in keys]
    _need(hit or a.correct == "track", say("request.no_rows"))
    cats, months = _diff(before, after)
    view = after["views"][-1] if a.correct == "view" else None
    return {
        "kind": a.correct,
        "summary": _summary(a.correct, p, hit, view, last, min(e["month"] for e in rows)),
        "params": p,
        "rows": [
            {
                "key": e["key"],
                "date": e["date"],
                "month": e["month"],
                "direction": e["direction"],
                "amount": brl(e["cents"]),
                "name": e["name"],
                "label": e["label"],
            }
            for e in hit[:200]
        ],
        "rows_total": len(hit),
        "keys": [e["key"] for e in hit],
        "preview": {
            "totals_before": before["totals"],
            "totals_after": after["totals"],
            "categories": cats,
            "months": months,
            "view": view,
            "theme": after["themes"][-1] if a.correct == "track" else None,
        },
    }


def _pending(conn: sqlite3.Connection, pid: int) -> Json | None:
    _proposals(conn)
    row = conn.execute(
        "SELECT args, status FROM correction_proposals WHERE id=?", (pid,)
    ).fetchone()
    args: Json | None = json.loads(row[0]) if row and row[1] == "proposed" else None
    return args


def refresh(conn: sqlite3.Connection, pid: int) -> Json:
    """Preview a pending proposal again against the corrections stored since, with no model call. ->
    "changed" or refused."""
    args = _pending(conn, pid) or {}
    last = conn.execute("SELECT MAX(cut) FROM raw_responses").fetchone()[0]
    mem, led = _copy(conn, last)
    try:
        rows = jd.resolve(mem, last, None)
        out = _preview(mem, rows, led, analyse(mem, rows, led), argparse.Namespace(**args), last)
    except CorrectionError as e:
        return _refused("invalid", say("request.stale", why=e))
    finally:
        mem.close()
    conn.execute(
        "UPDATE correction_proposals SET args=? WHERE id=?",
        (json.dumps(dict(args, basis=_basis(conn)), sort_keys=True), pid),
    )
    conn.commit()
    return dict(out, status="changed", id=pid, calls=0)


def confirm(conn: sqlite3.Connection, pid: int, checked: bool = False) -> Json:
    """Store a pending proposal as a normal typed correction; the next run of a cut applies it.
    -> {"status": "confirmed", "id", "correction", "kind", "cut", "summary"}, refused, or "changed"
    (see propose): other corrections were stored since the preview, so nothing is applied and the
    new preview must be confirmed instead. checked: the caller has made that comparison itself."""
    args = _pending(conn, pid)
    if args is None:
        return _refused("not_pending", say("request.not_pending", n=pid))
    if not checked and args.get("basis") != _basis(conn):
        return refresh(conn, pid)
    a = argparse.Namespace(**args)
    last = conn.execute("SELECT MAX(cut) FROM raw_responses").fetchone()[0]
    mem, _ = _copy(conn, last)
    try:
        p, _ = _plan(mem, a)
    except CorrectionError as e:
        return _refused("invalid", say("request.stale", why=e))
    finally:
        mem.close()
    cid = dec.add_correction(conn, a.cut, a.correct, p, a.text)
    conn.execute("UPDATE correction_proposals SET status='confirmed' WHERE id=?", (pid,))
    conn.commit()
    return {
        "status": "confirmed",
        "id": pid,
        "correction": cid,
        "kind": a.correct,
        "cut": a.cut,
        "summary": "Correção nº %d guardada no corte %s. Vale deste corte em diante."
        % (cid, a.cut),
    }


def discard(conn: sqlite3.Connection, pid: int) -> Json:
    """Drop a pending proposal. Nothing was applied, nothing is. -> {"status": "discarded", "id"} or
    refused."""
    if _pending(conn, pid) is None:
        return _refused("not_pending", say("request.not_pending", n=pid))
    conn.execute("UPDATE correction_proposals SET status='discarded' WHERE id=?", (pid,))
    conn.commit()
    return {"status": "discarded", "id": pid}
