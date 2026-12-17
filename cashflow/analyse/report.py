"""The generated analysis of one cut: outputs/u<N>/report/analysis.md and analysis.html.

Every number is computed here, in plain code, from the ledger, the decision log and the analysis of
the cut; each table row carries a trace id (T1, T2..) whose footnote gives the trace command or the
decision ids behind it. A model writes one short paragraph per section from that section's numbers
only (the facts): it never sees rows, descriptors or names, and _facts_ok refuses any fact string
that is not a label, a month or a number. Every fact sent has a one-line definition in the prompt
(DEFS); a fact that is zero or not measured is never sent: code writes it ("Each of these is zero:
.."). Haiku writes the sections, Sonnet the summary; code appends the uncertainty sentence to the
summary. Paragraphs are cached in the store (prose_cache), keyed by sha256 of (prompt version,
system prompt, full model id, prompt), so a re-run with unchanged numbers makes 0 calls. The check
accepts a paragraph only if every number in it (with its sign) is one of the facts and no field name
appears; it validates digits, not meaning. If not, the model is asked once more, then a template
sentence is used. A template is cached only if the model replied; with no reply nothing is cached.
Demonstration corrections (text "demo:", chosen by a script, not by the person) are left out of
every number: the report is computed from an in-memory copy of the store without them (the store's
append-only log is not touched), and an appendix shows each one's effect on the totals it moves.
Names are masked (decision D-008 in docs/decisions.md): people are "Person A".. (stable pseudonyms
from the store), merchants keep their names, the holder is "Holder"; a possible person behind a
company id is "Business A (name withheld)".
"""

from __future__ import annotations

import datetime
import hashlib
import json
import os
import re
import sqlite3
import statistics
from collections.abc import Collection, Iterable, Iterator, Mapping, Sequence
from decimal import Decimal, InvalidOperation
from html import escape
from typing import Any, Optional, TypedDict, Union, cast

from cashflow.analyse import highlights, leftout, metrics, unsure
from cashflow.analyse.analysis import (
    Analysis,
    AnalysisRow,
    Category,
    CorrectionRef,
    _add_months,
    analyse,
)
from cashflow.decide import decisions as dec
from cashflow.decide import judgment as jd
from cashflow.decide import privacy as pv
from cashflow.decide.judgment import Row
from cashflow.ingest.ledger import Ledger, build
from cashflow.llm import Client
from cashflow.util import amount, brl, canonical, echoes, schema
from cashflow.web import texts

Fact = Union[str, int, float, None, list[str], list[dict[str, str]]]
Facts = dict[str, Fact]  # what a prompt may carry; _facts_ok checks each value
Section = tuple[str, Facts, str, Optional[str]]  # title, facts, fallback text, model tier
Paragraph = tuple[str, str, Optional[str]]  # text, source, cache key
Notes = list[tuple[str, str]]  # trace id, text
Block = tuple[Any, ...]  # ("p", text) or ("table", header cells, rows)
Instalment = tuple[int, int, str]  # instalment n, of total, purchase date
Charge = tuple[int, int, str, str, Row]  # cents, instalment n, month, ledger key, row
Plan = tuple[int, int, Row]  # highest instalment n, total, its row
# kind, name, label, months paid, typical month, this month, decision ids, last month, decision key
Commitment = tuple[str, str, str, int, int, int, list[int], str, str]


class ColdCheck(TypedDict):
    """cold-check/cut-<date>/result.json, the fields read here."""

    rows: int
    rows_differing: int
    value_share_differing: float


PROMPT_VERSION = "prose-v2"
MODEL_IDS = {"haiku": "claude-haiku-5-5", "sonnet": "claude-sonnet-5-5"}
SYSTEM = """You write one short paragraph (two to four sentences, plain English) for one section of a person's cashflow report. You get that section's computed numbers as JSON and a one-line definition of every field; a table after your paragraph shows them in full.
Rules: say what each number means exactly as its definition says, and nothing more. Never write a field name. Use only numbers that appear in the JSON, each with its minus sign if it has one (you may put "R$" before an amount and "%" after a value whose field name ends in _pct). Never compute, round, convert, spell out or invent a number, and write no other digits. Amounts are in BRL; months are YYYY-MM. Labels are category names. Money sent to or received from people has no stated purpose: never call it spending or income, and do not guess what it was for. Give no advice. Reply with the paragraph only: no heading, no list, no markdown."""  # noqa: E501 - prompt text as sent
# The rule on the minus sign until 2026-12-16: one paragraph repeated it to the reader. A paragraph
# paid for before is still used, if it passes the checks of today.
SYSTEM_BEFORE = SYSTEM.replace(
    "each with its minus sign if it has one",
    "copied exactly as written, including a minus sign",
)
FACT_STR = re.compile(r"^[a-z][a-z0-9_]*$|^\d{4}-\d{2}(-\d{2})?$|^-?\d+(\.\d+)?$")
DATE = re.compile(r"\d{4}-\d{2}(?:-\d{2})?")
NUM = re.compile(r"\d[\d,]*(?:\.\d+)?")
SCHEMA = schema("paragraphs")
DEMO = "demo:"

# Every fact a prompt may carry, with the one line the model gets. Noun phrases, so code can list
# zero facts too.
DEFS = {
    "first_month": "first month with data",
    "last_month": "newest month in this cut",
    "months_covered": "number of months with data",
    "inflow_all": "all money in over the months covered, including internal moves",
    "outflow_all": "all money out over the months covered, including internal moves",
    "net_all": "inflow_all minus outflow_all",
    "inflow_excluding_internal_moves": "money in over the months covered, leaving out moves "
    "between the person's own "
    "accounts and investments; includes money received from people",
    "outflow_excluding_internal_moves": "money out over the months covered, leaving out moves "
    "between the person's own "
    "accounts and investments; includes money sent to people",
    "net_excluding_internal_moves": "inflow_excluding_internal_moves minus "
    "outflow_excluding_internal_moves",
    "months_with_negative_net_excluding_internal_moves": "number of months whose net excluding "
    "internal moves is below zero",
    "outflow_categories": "number of outflow categories (internal moves and transfers to people "
    "left out)",
    "outflow_by_category_total": "money out across those categories (internal moves and transfers "
    "to people left out)",
    "largest_outflow_categories": "the largest outflow categories, largest first",
    "label": "category name",
    "total": "money out in that category over the months covered",
    "share_of_outflow_by_category_pct": "that category's share of outflow_by_category_total",
    "loan_or_financing_payees": "number of loan or financing payees detected",
    "loan_or_financing_typical_monthly": "typical monthly payment to loans or financing",
    "fixed_debit_or_subscription_payees": "number of fixed debits or subscriptions detected",
    "fixed_debits_or_subscriptions_monthly_total": "sum of each payee's typical monthly payment",
    "open_card_instalment_plans": "number of card instalment plans with instalments still to come",
    "card_instalments_due_monthly": "monthly amount of those card instalments",
    "card_instalments_still_to_pay": "amount of those card instalments still to pay after this cut",
    "recurring_commitments_monthly_total": "sum of the three monthly amounts above (loans, fixed "
    "debits, card instalments)",
    "people_with_transfers": "number of people money moved to or from (purpose not stated)",
    "person_transfer_rows": "number of transfers to or from people",
    "received_from_people": "money received from people (purpose not stated; not income)",
    "sent_to_people": "money sent to people (purpose not stated; not spending)",
    "net_received_from_people": "received_from_people minus sent_to_people (negative: more was "
    "sent than received)",
    "person_transfers_share_of_all_value_pct": "money moved to or from people as a share of all "
    "money moved",
    "rows_labelled_unknown": "number of transactions labelled unknown",
    "value_labelled_unknown": "value of transactions labelled unknown, money in plus money out",
    "rows_labelled_unknown_pct": "transactions labelled unknown as a share of all transactions",
    "value_labelled_unknown_pct": "money labelled unknown as a share of all money moved",
    "rows_with_no_stored_decision": "number of transactions never judged by a rule or a model",
    "previous_cut": "date of the previous cut, the one compared with",
    "rows_new_since_previous_cut": "number of transactions first seen at this cut",
    "decision_keys_new_since_previous_cut": "number of payees or patterns first seen at this cut",
    "rows_compared_with_previous_cut": "number of transactions present at both cuts",
    "label_flips_without_new_evidence": "number of transactions whose label changed with no new "
    "data and no correction",
    "rows_relabelled_by_a_correction": "number of transactions whose label changed because the "
    "person corrected it",
    "rows_relabelled_with_a_new_row_on_the_same_key": "number of transactions whose label changed "
    "because a new "
    "transaction arrived on the same payee",
    "closed_months_restated": "number of earlier months whose ledger totals moved since the "
    "previous cut",
    "categories_whose_totals_for_earlier_months_changed": "number of categories whose totals for "
    "the months both cuts "
    "cover changed, for any reason (restatements or "
    "corrections, not told apart)",
    "newest_month_inflow_all": "all money in during the newest month, including internal moves",
    "newest_month_outflow_all": "all money out during the newest month, including internal moves",
    "corrections_from_the_person": "number of corrections the person gave that are in force",
    "correction_kinds": "kinds of those corrections",
    "cancelled_inflow": "money in removed because two opposite transactions cancel out",
    "cancelled_outflow": "money out removed because two opposite transactions cancel out",
    "outflow_spread_into_later_months": "money out moved past this cut by a spread correction",
}


# ------------------------------------------------------------------------------------------ prose
def _facts_ok(x: object) -> bool:
    if isinstance(x, dict):
        return all(_facts_ok(k) and _facts_ok(v) for k, v in x.items())
    if isinstance(x, list):
        return all(_facts_ok(v) for v in x)
    if isinstance(x, str):
        return bool(FACT_STR.match(x))
    return x is None or isinstance(x, (int, float, bool))


def _norm(s: str) -> str:
    try:
        return str(Decimal(s.rstrip(",").replace(",", "")).normalize())
    except InvalidOperation:
        return s


def zeroish(v: Fact) -> bool:
    """Zero, empty, not measured or boolean: such a fact is written by code, never sent to the
    model."""
    if v is None or isinstance(v, bool):
        return True
    if isinstance(v, (int, float)):
        return v == 0
    if isinstance(v, (list, dict)):
        return not v
    return bool(re.match(r"^-?\d+(\.\d+)?$", v)) and Decimal(v) == 0


def _walk(x: object) -> Iterator[tuple[str, object]]:
    if isinstance(x, dict):
        for k, v in x.items():
            yield k, v
            yield from _walk(v)
    elif isinstance(x, list):
        for v in x:
            if not isinstance(v, (dict, list)):
                yield "", v  # an item of a list has no name
            yield from _walk(v)


def _keys(facts: object) -> set[str]:
    return {k for k, _ in _walk(facts) if k}


def _signed(text: str) -> tuple[list[str], list[str]]:
    """Numbers in the text with their sign; months/dates taken out first (YYYY-MM is not a
    minus)."""
    t = text.replace("−", "-")
    t = re.sub(r"R\$\s?", "", t)
    dates = DATE.findall(t)
    t = DATE.sub(" ", t)
    out = []
    for m in NUM.finditer(t):
        i = m.start()
        neg = i > 0 and t[i - 1] == "-" and (i < 2 or not t[i - 2].isalnum())
        out.append(("-" if neg else "") + _norm(m.group()))
    return dates, out


def numbers_ok(text: str, facts: Facts) -> bool:
    """Every number in the text, with its sign, is one of the numbers in the facts; every month is
    one of theirs."""
    dates, nums = set(), set()
    for _, v in _walk(facts):
        if isinstance(v, (bool, dict, list)) or v is None:
            continue
        s = str(v)
        if DATE.fullmatch(s):
            dates.add(s)
            nums.add(_norm(s[:4]))
        elif re.fullmatch(r"-?\d+(\.\d+)?", s):
            nums.add(_norm(s))
    got_dates, got = _signed(text)
    return all(d in dates for d in got_dates) and all(n in nums for n in got)


def keys_absent(text: str, facts: Facts) -> bool:
    """No field name (a key with an underscore) appears in the text."""
    return not [k for k in _keys(facts) if "_" in k and k in text]


def zero_sentence(facts: Facts) -> str:
    zero = [k for k, v in facts.items() if zeroish(v) and v is not None]
    none = [k for k, v in facts.items() if v is None]
    out = []
    if zero:
        out.append("Each of these is zero: %s." % "; ".join(DEFS[k] for k in sorted(zero)))
    if none:
        out.append("Not measured: %s." % "; ".join(DEFS[k] for k in sorted(none)))
    return " ".join(out)


def cold_gap(cold: ColdCheck, result_path: str, months: Mapping[str, str]) -> str:
    """How the cold check's rows differ from this report's ("" if they are the same). Only the
    12-month reach of a first sync is given as a cause; any other difference is stated as counts.
    months: {row key: month}."""
    db = os.path.join(os.path.dirname(result_path), "run-1", "store.sqlite")
    if not os.path.exists(db):
        return (
            ""
            if cold["rows"] == len(months)
            else "it covers %d rows, this report %d" % (cold["rows"], len(months))
        )
    c = sqlite3.connect(db)
    keys = {k for (k,) in c.execute("SELECT key FROM ledger_entries WHERE counted=1")}
    c.close()
    first = min(months.values()) if months else ""
    missing = [m for k, m in months.items() if k not in keys]
    early = sum(1 for m in missing if m == first)
    other = len(missing) - early + len(keys - set(months))
    parts = []
    if early:
        parts.append(
            "it starts at the last cut and reaches back 12 months, so it misses %d rows of %s"
            % (early, first)
        )
    if other:
        parts.append("it has %d rows, this report %d" % (cold["rows"], len(months)))
    return "; ".join(parts)


def cold_vs_report(
    result_path: str, cut: str, rows: Sequence[Row]
) -> list[tuple[int, int, int, int, int]]:
    """Each cold run against this report's labels, on the rows both have -> [(run, rows differing,
    rows shared, value differing, value shared)]; a run whose analysis.json is gone is left out."""
    labels, out = {e["key"]: e.get("likely") or e["label"] for e in rows}, []
    for n in (1, 2):
        p = os.path.join(
            os.path.dirname(result_path), "run-%d" % n, "cut-%s" % cut, "analysis.json"
        )
        if os.path.exists(p):
            with open(p, encoding="utf-8") as f:
                both = [x for x in json.load(f)["rows"] if x["row"] in labels]
            diff = [x for x in both if (x.get("likely") or x["label"]) != labels[x["row"]]]
            out.append(
                (
                    n,
                    len(diff),
                    len(both),
                    sum(x["cents"] for x in diff),
                    sum(x["cents"] for x in both),
                )
            )
    return out


def prompt_for(section: str, facts: Facts) -> str:
    lines = ["Section: %s" % section, "What each field means:"]
    lines += ["- %s: %s" % (k, DEFS[k]) for k in sorted(_keys(facts))]
    return "\n".join(lines) + "\nNumbers (JSON):\n" + canonical(facts).decode("utf-8")


def prose(
    conn: sqlite3.Connection,
    client: Client | None,
    section: str,
    tier: str | None,
    facts: Facts,
    fallback: str,
) -> Paragraph:
    """-> (text, source, cache key or None). source: model, template (check failed twice), template
    (model off), or code (no model for this section, or every fact is zero)."""
    if not _facts_ok(facts):
        raise ValueError("a fact is not a label, month or number: refusing to build the prompt")
    missing = sorted(k for k in _keys(facts) if k not in DEFS)
    if missing:
        raise ValueError("facts without a definition: %s" % ", ".join(missing))
    send = {k: v for k, v in facts.items() if not zeroish(v)}
    if tier is None or not send:
        return fallback, "code", None
    tail = zero_sentence(facts)
    model_id = MODEL_IDS[tier]
    conn.executescript(SCHEMA)
    prompt = prompt_for(section, send)
    for system in (SYSTEM_BEFORE, SYSTEM):  # the last one is the key of a new paragraph
        key = hashlib.sha256(
            ("%s|%s|%s|%s" % (PROMPT_VERSION, system, model_id, prompt)).encode("utf-8")
        ).hexdigest()
        hit = conn.execute("SELECT text, source FROM prose_cache WHERE key=?", (key,)).fetchone()
        if hit and not echoes(hit[0]):
            return hit[0], hit[1], key
    if client is None:
        return fallback, "template (model off)", key
    text, source, replied = fallback, "template (check failed twice)", False
    spent = {"calls": 0, "tokens_in": 0, "tokens_out": 0, "cost_usd": 0.0}
    for _ in range(2):
        r = client.call(model_id, SYSTEM, prompt)
        spent["calls"] += 1
        for k in ("tokens_in", "tokens_out", "cost_usd"):
            spent[k] += r[k]
        t = " ".join(r["text"].split())
        replied = replied or (r["ok"] and bool(t))
        good = r["ok"] and t and numbers_ok(t, send) and keys_absent(t, facts)
        if good and not echoes(t):
            text, source = (t + " " + tail).strip(), "model (%s)" % r["model_id"]
            break
    if not replied:
        return text, "template (no model reply)", key
    conn.execute(
        "INSERT INTO prose_cache VALUES (?,?,?,?,?,?,?,?,?,?,?)",
        (
            key,
            section,
            model_id,
            PROMPT_VERSION,
            canonical(send).decode("utf-8"),
            text,
            source,
            spent["calls"],
            spent["tokens_in"],
            spent["tokens_out"],
            spent["cost_usd"],
        ),
    )
    conn.commit()
    return text, source, key


# ------------------------------------------------------------------------------------------ numbers
def pct(x: float | Decimal) -> str:
    return "%.1f" % (100 * x)


def demo_ids(conn: sqlite3.Connection) -> list[int]:
    return [
        r[0]
        for r in conn.execute(
            "SELECT id FROM corrections WHERE text LIKE ? ORDER BY id", (DEMO + "%",)
        )
    ]


def without(conn: sqlite3.Connection, drop: Iterable[int]) -> sqlite3.Connection:
    """In-memory copy of the store minus the given corrections and the decisions they made. The
    store itself is untouched: its log stays append-only; only the throwaway copy loses rows."""
    mem = sqlite3.connect(":memory:")
    conn.commit()
    conn.backup(mem)
    drop = sorted(drop)
    if drop:
        q = ",".join("?" * len(drop))
        for t in ("decisions", "corrections"):
            mem.execute("DROP TRIGGER IF EXISTS %s_no_delete" % t)
        mem.execute("DELETE FROM decisions WHERE correction IN (%s)" % q, drop)  # noqa: S608 - placeholders only
        mem.execute("DELETE FROM corrections WHERE id IN (%s)" % q, drop)  # noqa: S608 - placeholders only
        mem.commit()
    return mem


def _instalments(conn: sqlite3.Connection, rows: Sequence[Row]) -> dict[str, Instalment]:
    """{ledger key: (instalment n, of total, purchase date)} for card rows, from the raw response
    that carried the row."""
    bodies, out = {}, {}
    for e in rows:
        if e["kind"] != "card":
            continue
        if e["raw_id"] not in bodies:
            b = conn.execute("SELECT body FROM raw_responses WHERE id=?", (e["raw_id"],)).fetchone()
            bodies[e["raw_id"]] = (
                {str(t.get("transactionId")): t for t in json.loads(bytes(b[0])).get("data", [])}
                if b
                else {}
            )
        t = bodies[e["raw_id"]].get(e["key"].split("|", 2)[2], {})
        try:
            n, total = int(t.get("chargeIdentificator")), int(t.get("chargeNumber"))
        except (TypeError, ValueError):
            continue
        if total > 1:
            out[e["key"]] = (
                n,
                total,
                (t.get("transactionDateTime") or t.get("transactionDate") or "")[:10],
            )
    return out


SAME_PLAN_CENTS = 10  # a bank may round one instalment a few cents off the others


def _join_dated(dated: Iterable[tuple[str, list[Charge]]]) -> list[list[Charge]]:
    """[(date, rows)] of one payee and number of instalments -> plans. Single rows whose instalment
    numbers follow each other are one plan when the amounts are within SAME_PLAN_CENTS and the dates
    are about a month apart (25 to 37 days; instalment 2 may follow the first one sooner, since the
    first is dated at purchase). Of several candidates the one nearest to 30 days is taken. A group
    with more than one row already shares its purchase date: left alone."""
    chains: list[tuple[datetime.date, list[Charge]]] = []
    out: list[list[Charge]] = []
    for day, p in sorted(dated, key=lambda x: (x[0], x[1][0][:4])):
        if len(p) > 1 or not day:
            out.append(p)
            continue
        cents, n = p[0][:2]
        d = datetime.date.fromisoformat(day)
        fits = []
        for i, (last, c) in enumerate(chains):
            gap = (d - last).days
            if (
                c[-1][1] == n - 1
                and abs(c[-1][0] - cents) <= SAME_PLAN_CENTS
                and (25 if n > 2 else 1) <= gap <= 37
            ):
                fits.append((abs(gap - 30), i))
        if fits:
            i = min(fits)[1]
            chains[i] = (d, chains[i][1] + p)
        else:
            chains.append((d, list(p)))
    return out + [c for _, c in chains]


def join_loan_releases(groups: dict[str, list[Row]]) -> None:
    """A loan instalment seen only in the credit operations (no account debit that month) joins the
    account loan it continues: a month that loan lacks, amount within 2% of that loan's median row.
    With no fit or more than one it stays apart. Changes groups ({decision key: rows}) in place."""
    for e in groups.pop("loan_release", []):
        fits = [
            k
            for k, g in groups.items()
            if k != "loan_release"
            and e["label"] == g[0]["label"] == "loan_payment"
            and e["month"] not in {x["month"] for x in g}
            and abs(e["cents"] - statistics.median(x["cents"] for x in g)) <= 0.02 * e["cents"]
        ]
        groups.setdefault(fits[0] if len(fits) == 1 else "loan_release", []).append(e)


def open_plans(
    rows: Sequence[Row], inst: Mapping[str, Instalment], months: Collection[str]
) -> list[Plan]:
    """Card instalment plans with instalments still to come and one billed in `months` -> [(highest
    n, total, row)]. A plan is (payee key, number of instalments, purchase date); amounts within
    SAME_PLAN_CENTS are one plan. Open only if the highest instalment number in the ledger is below
    the total, so a plan whose instalments were all billed on one bill is closed. A bank may instead
    date each instalment on its own: see _join_dated."""
    groups: dict[tuple[str, int, str], list[Charge]] = {}
    for e in rows:
        if e["key"] in inst and e["direction"] == "out" and e["cents"] > 0:
            n, total, day = inst[e["key"]]
            groups.setdefault((e["dkey"], total, day), []).append(
                (e["cents"], n, e["month"], e["key"], e)
            )
    found: dict[tuple[str, int], list[tuple[str, list[Charge]]]] = {}
    for (dkey, total, day), g in sorted(groups.items(), key=lambda kv: kv[0]):
        plans: list[list[Charge]] = []
        for x in sorted(g, key=lambda x: x[:4]):
            if plans and x[0] - plans[-1][0][0] <= SAME_PLAN_CENTS:
                plans[-1].append(x)
            else:
                plans.append([x])
        found.setdefault((dkey, total), []).extend((day, p) for p in plans)
    out = []
    for (_, total), dated in sorted(found.items(), key=lambda kv: kv[0]):
        for p in _join_dated(dated):
            top = max(p, key=lambda x: (x[1], x[2], x[3]))
            if top[1] < total and any(x[2] in months for x in p):
                out.append((top[1], total, top[4]))
    return out


def commitments(
    conn: sqlite3.Connection, live: Sequence[Row], cm: str
) -> tuple[list[Commitment], list[Plan]]:
    """What is paid regularly, as of month cm -> ([(kind, name, label, months paid, typical month in
    cents, cents in cm, decision ids, last month paid, decision key)], open card instalment plans).
    Grouped by decision key and not by payee, on purpose: what repeats is a charge, and a payee can
    have several. Added together, a fixed phone bill and one other purchase would hide the bill.
    The rule is stated in the report."""
    prev = _add_months(cm, -1)
    inst = _instalments(conn, live)
    last6 = [_add_months(cm, -i) for i in range(5, -1, -1)]
    groups: dict[str, list[Row]] = {}
    recs: list[Commitment] = []
    for e in live:
        if (
            e["direction"] == "out"
            and e["label"] not in jd.INTERNAL
            and e["key"] not in inst
            and e["month"] in last6
            and not e["dkey"].startswith(("row:", "label:"))
        ):
            groups.setdefault(e["dkey"], []).append(e)
    join_loan_releases(groups)
    for k in sorted(groups):
        g = groups[k]
        months: dict[str, int] = {}
        for e in g:
            months[e["month"]] = months.get(e["month"], 0) + e["cents"]
        if len(months) < 3 or not ({cm, prev} & set(months)):
            continue
        is_loan = g[0]["label"] == "loan_payment"
        if not is_loan and max(months.values()) > 1.2 * min(months.values()):
            continue
        recs.append(
            (
                "loan or financing" if is_loan else "fixed debit or subscription",
                g[0]["name"],
                g[0]["label"],
                len(months),
                int(statistics.median(months.values())),
                months.get(cm, 0),
                sorted({e["decision"] for e in g if e["decision"]}),
                max(months),
                k,
            )
        )
    recs.sort(key=lambda r: (r[0], -r[4], r[1]))
    return recs, open_plans(live, inst, (cm, prev))


def _at(conn: sqlite3.Connection, cut: str, user: str) -> tuple[Ledger, list[Row], Analysis]:
    led = build(conn, cut)
    led["user"] = user
    rows = jd.resolve(conn, cut, None)
    return led, rows, analyse(conn, rows, led)


def top_unknown(
    rows: Sequence[Row], limit: int = 5
) -> list[tuple[str, list[Row], str | tuple[str, int | None]]]:
    """The decision keys labelled unknown that hold the most value -> [(masked name, rows, how to
    answer)]: a decision key to pass to --key when the report may show the name, else (month,
    decision id) to find the row in a trace."""
    by: dict[str, list[tuple[int, Row]]] = {}
    seen: dict[str, int] = {}
    for e in rows:
        if e["label"] == "unknown":
            # its place in the trace of that month, which is cut short
            seen[e["month"]] = seen.get(e["month"], 0) + 1
            by.setdefault(e["dkey"], []).append((seen[e["month"]], e))
    out: list[tuple[str, list[Row], str | tuple[str, int | None]]] = []
    for k in sorted(by, key=lambda k: (-sum(e["cents"] for _, e in by[k]), k))[:limit]:
        g = by[k]
        masked = [
            e["name"]
            for _, e in g
            if "withheld" in e["name"] or "Holder" in e["name"] or e["name"].startswith("Person ")
        ]
        hidden = masked or [e["name"] for _, e in g if not pv.unknown_words(pv.tokens(e["name"]))]
        if hidden or k.startswith(("label:", "row:")):
            _, e = min(g, key=lambda x: (x[0], x[1]["month"]))
            out.append(
                ((hidden or [g[0][1]["name"]])[0], [e for _, e in g], (e["month"], e["decision"]))
            )
        else:
            out.append((g[0][1]["name"], [e for _, e in g], k))
    return out


class Report:
    def __init__(self, n: int, cut: str, flag: str = "") -> None:
        self.n, self.cut, self.traces, self.flag = n, cut, 0, flag
        self.blocks: list[tuple[str, list[Block], Notes]] = []
        self.uncertain: str  # compute() sets it
        self.found: Notes = []  # what stands out: a sentence and its trace
        self.asked: Notes = []  # the open questions: each one and how to answer it

    def cmd(self, *a: str, flag: bool = True) -> str:
        return "`python3 -m cashflow --user %d %s%s`" % (
            self.n,
            " ".join(a),
            self.flag if flag else "",
        )

    def t(self, notes: Notes, text: str) -> str:
        self.traces += 1
        notes.append(("T%d" % self.traces, text))
        return "T%d" % self.traces


def _cat_totals(an: Analysis) -> dict[tuple[str, str], Decimal]:
    return {(c["direction"], c["label"]): Decimal(c["total"]) for c in an["categories"]}


def _holds_later(
    check_root: str, kind: str, params: str, later: int = 3
) -> tuple[str, str, int, int] | None:
    """The same correction in the corrections-check store: (given at, cut `later` cuts on, rows hit
    then, rows hit later), or None if that store or cut is not there."""
    p = os.path.join(check_root, "store.sqlite")
    if not os.path.exists(p):
        return None
    c = sqlite3.connect(p)
    try:
        row = c.execute(
            "SELECT id, cut FROM corrections WHERE kind=? AND params=?", (kind, params)
        ).fetchone()
        if not row:
            return None
        cid, given = row
        cuts = sorted(
            d[4:]
            for d in os.listdir(check_root)
            if d.startswith("cut-") and os.path.exists(os.path.join(check_root, d, "analysis.json"))
        )
        if given not in cuts or cuts.index(given) + later >= len(cuts):
            return None

        def hit(k: str) -> int:
            with open(os.path.join(check_root, "cut-" + k, "analysis.json"), encoding="utf-8") as f:
                an = json.load(f)
            if not any(x["id"] == cid for x in an["corrections"]):
                return 0
            if kind == "cancel":
                return sum(1 for r in an["rows"] if r["cancelled_by"] == cid)
            if kind == "spread":
                return sum(1 for r in an["rows"] if r["spread_by"] == cid)
            if kind == "track":
                return sum(t["rows"] for t in an["themes"] if t["correction"] == cid)
            if kind == "view":
                return sum(len(v["rows"]) for v in an.get("views", ()) if v["correction"] == cid)
            ids = {
                i
                for (i,) in c.execute(
                    "SELECT id FROM decisions WHERE correction=? AND cut<=?", (cid, k)
                )
            }
            return sum(1 for r in an["rows"] if r["decision"] in ids)

        end = cuts[cuts.index(given) + later]
        return given, end, hit(given), hit(end)
    finally:
        c.close()


def _rows(n: int) -> str:
    return "%d row%s" % (n, "" if n == 1 else "s")


def _what(
    c: CorrectionRef, p: dec.Params, an: Analysis, rows: Sequence[Row], decided: Collection[int]
) -> tuple[str, Sequence[Row | AnalysisRow | None]]:
    if c["kind"] == "reclassify":
        return "relabel as %s" % p["label"], [e for e in rows if e["decision"] in decided]
    if c["kind"] == "distinct":
        return "not the payment corrected before", [
            e for e in rows if jd.party_key(e["dkey"]) == p["party"]
        ]
    if c["kind"] == "theme_part":
        return ("in the theme of #%d" if p["yes"] else "not in the theme of #%d") % p["of"], [
            e for e in rows if jd.is_one(e, p["rows"])
        ]
    if c["kind"] == "spread":
        return "spread over %d months" % p["months"], [
            r for r in an["rows"] if r["spread_by"] == c["id"]
        ]
    if c["kind"] == "cancel":
        return "two opposite transactions cancel out", [
            r for r in an["rows"] if r["cancelled_by"] == c["id"]
        ]
    if c["kind"] == "view":
        keys = set([v for v in an["views"] if v["correction"] == c["id"]][0]["rows"])
        return "view: %s" % p["title"], [r for r in an["rows"] if r["row"] in keys]
    th = [t for t in an["themes"] if t["correction"] == c["id"]][0]
    apart = th.get("not_confirmed")
    more = (
        "; R$%s in %s left out until answered" % (apart["total"], _rows(apart["rows"]))
        if apart
        else ""
    )
    return "track theme %s%s" % (th["theme"], more), [None] * th["rows"]


def compute(
    conn: sqlite3.Connection, user: str, n: int, cut: str, out_root: str
) -> tuple[Report, dict[str, Section]]:
    """-> (report skeleton, {section: (title, facts, fallback, tier)}). Plain code only. Numbers
    come from a copy of the store without the demonstration corrections; the appendix shows those
    one by one."""
    demo = demo_ids(conn)
    base = without(conn, demo)
    prev_cut = base.execute("SELECT MAX(cut) FROM sync_log WHERE cut<?", (cut,)).fetchone()[0]
    p_an = _at(base, prev_cut, user)[2] if prev_cut else None
    led, rows, an = _at(base, cut, user)  # built last, so the copy's derived ledger is this cut's
    R = Report(n, cut, " --no-demo" if demo else "")
    S: dict[str, Section] = {}
    facts: Facts
    notes: Notes
    trows: list[list[object]]
    blocks: list[Block]
    conf = dict(base.execute("SELECT id, confidence FROM decisions"))
    live = [e for e in rows if e["key"] not in {r["row"] for r in an["rows"] if r["cancelled_by"]}]
    internal = set(jd.INTERNAL)
    cm = cut[:7]
    total_v = sum(e["cents"] for e in rows) or 1
    guess_v = sum(e["cents"] for e in rows if "likely" in e)
    # a likely own move is in no total here, but it is not known to be one either
    ext_v = (sum(e["cents"] for e in rows if e["label"] not in internal or "likely" in e)) or 1
    unk_v = sum(e["cents"] for e in rows if e["label"] == "unknown")
    ppl_v = sum(e["cents"] for e in rows if e["label"] == "transfer_person")
    ext = {
        "unknown": pct(unk_v / ext_v),
        "people": pct(ppl_v / ext_v),
        "guessed": pct(guess_v / ext_v),
        "both": pct((unk_v + ppl_v + guess_v) / ext_v),
    }

    # headline
    by = {m: {"in": 0, "out": 0, "xin": 0, "xout": 0} for m in an["months"]}
    big: dict[str, tuple[int, str]] = {}
    for c in an["categories"]:
        for m, v in c["months"].items():
            c_ = int(Decimal(v) * 100)
            by[m][c["direction"]] += c_
            if not c["internal_move"]:
                by[m]["x" + c["direction"]] += c_
            big[m] = min(big.get(m, (1, "")), (-c_, c["label"]))
    notes, trows = [], []
    for m in an["months"]:
        b = by[m]
        trows.append(
            [
                m,
                brl(b["in"]),
                brl(b["out"]),
                brl(b["in"] - b["out"]),
                brl(b["xin"]),
                brl(b["xout"]),
                brl(b["xin"] - b["xout"]),
                R.t(
                    notes,
                    "%s: every category's total for %s, added up; the largest that month, %s: %s"
                    % (
                        m,
                        m,
                        big[m][1],
                        R.cmd("--cut", cut, "--trace --label", big[m][1], "--month", m),
                    ),
                ),
            ]
        )
    tot = {k: sum(b[k] for b in by.values()) for k in ("in", "out", "xin", "xout")}
    trows.append(
        [
            "Total",
            brl(tot["in"]),
            brl(tot["out"]),
            brl(tot["in"] - tot["out"]),
            brl(tot["xin"]),
            brl(tot["xout"]),
            brl(tot["xin"] - tot["xout"]),
            "",
        ]
    )
    neg = [m for m in an["months"] if by[m]["xin"] < by[m]["xout"]]
    facts = {
        "first_month": an["months"][0] if an["months"] else None,
        "last_month": cm,
        "months_covered": len(an["months"]),
        "inflow_all": brl(tot["in"]),
        "outflow_all": brl(tot["out"]),
        "net_all": brl(tot["in"] - tot["out"]),
        "inflow_excluding_internal_moves": brl(tot["xin"]),
        "outflow_excluding_internal_moves": brl(tot["xout"]),
        "net_excluding_internal_moves": brl(tot["xin"] - tot["xout"]),
        "months_with_negative_net_excluding_internal_moves": len(neg),
    }
    S["headline"] = (
        "Headline cashflow",
        facts,
        "Over %d months, money in excluding internal moves was R$%s and money "
        "out R$%s, a net of R$%s."
        % (
            cast("int", facts["months_covered"]),
            facts["inflow_excluding_internal_moves"],
            facts["outflow_excluding_internal_moves"],
            facts["net_excluding_internal_moves"],
        ),
        "haiku",
    )
    R.blocks.append(
        (
            "headline",
            [
                (
                    "p",
                    "Amounts in BRL, after the person's own corrections (demonstration corrections "
                    "are left out; see the appendix). Internal moves (own transfers, investment "
                    "moves, card bills with no matching bill, currency exchange) are money moving "
                    "between the holder's own pockets; the right-hand columns leave them out. "
                    "Transfers to and from people stay in those columns: they have their own "
                    "section below.",
                ),
                (
                    "table",
                    [
                        "Month",
                        "Inflow",
                        "Outflow",
                        "Net",
                        "Inflow excl. internal",
                        "Outflow excl. internal",
                        "Net excl. internal",
                        "Trace",
                    ],
                    trows,
                ),
            ],
            notes,
        )
    )

    # outflow and inflow by category (transfers with people have their own section)
    def by_cat(direction: str) -> list[Category]:
        return sorted(
            (
                c
                for c in an["categories"]
                if c["direction"] == direction
                and not c["internal_move"]
                and c["label"] not in ("transfer_person", jd.NOT_CONFIRMED)
            ),
            key=lambda c: (-Decimal(c["total"]), c["label"]),
        )

    spend = by_cat("out")
    st = sum(Decimal(c["total"]) for c in spend) or Decimal(1)
    notes, trows = [], []
    for c in spend:
        trows.append(
            [
                c["label"],
                c["total"],
                pct(Decimal(c["total"]) / st),
                c["months"].get(cm, "0.00"),
                R.t(notes, R.cmd("--cut", cut, "--trace --label", c["label"])),
            ]
        )
    facts = {
        "outflow_categories": len(spend),
        "outflow_by_category_total": brl(int(st * 100)) if spend else "0.00",
        "largest_outflow_categories": [
            {
                "label": c["label"],
                "total": c["total"],
                "share_of_outflow_by_category_pct": pct(Decimal(c["total"]) / st),
            }
            for c in spend[:5]
        ],
    }
    S["outflow"] = (
        "Outflow by category",
        facts,
        "Money out across %d categories, leaving out internal moves and "
        "transfers to people, totals R$%s; the table ranks them."
        % (len(spend), facts["outflow_by_category_total"]),
        "haiku",
    )
    R.blocks.append(
        (
            "outflow",
            [
                (
                    "p",
                    "Money out by category, leaving out internal moves and transfers to people "
                    "(see their own section).",
                ),
                (
                    "table",
                    ["Category", "Total", "Share of outflow by category %", "In %s" % cm, "Trace"],
                    trows,
                ),
            ],
            notes,
        )
    )
    inc = by_cat("in")
    it = sum(Decimal(c["total"]) for c in inc) or Decimal(1)
    notes, trows = [], []
    for c in inc:
        trows.append(
            [
                c["label"],
                c["total"],
                pct(Decimal(c["total"]) / it),
                c["months"].get(cm, "0.00"),
                R.t(notes, R.cmd("--cut", cut, "--trace --label", c["label"])),
            ]
        )
    S["inflow"] = (
        "Inflow by category",
        {},
        "Money in across %d categories, leaving out internal moves and transfers "
        "from people, totals R$%s%s."
        % (
            len(inc),
            brl(int(it * 100)) if inc else "0.00",
            "; the largest is %s at R$%s" % (inc[0]["label"], inc[0]["total"]) if inc else "",
        ),
        None,
    )
    R.blocks.append(
        (
            "inflow",
            [
                (
                    "p",
                    "Money in by category, leaving out internal moves and transfers from people "
                    "(see their own section).",
                ),
                (
                    "table",
                    ["Category", "Total", "Share of inflow by category %", "In %s" % cm, "Trace"],
                    trows,
                ),
            ],
            notes,
        )
    )

    # recurring commitments
    recs, plans = commitments(base, live, cm)
    last6 = [_add_months(cm, -i) for i in range(5, -1, -1)]
    loans = [r[4] for r in recs if r[0] == "loan or financing"]
    fixed = [r[4] for r in recs if r[0] != "loan or financing"]
    notes = []
    rec_rows = [
        [
            kind,
            name,
            label,
            "%d of 6" % nm,
            brl(med),
            brl(now),
            R.t(
                notes,
                "decision %s; %s"
                % (
                    ", ".join("#%d" % i for i in ids) or "none",
                    R.cmd("--cut", cut, "--trace --label", label, "--month", last),
                ),
            ),
        ]
        for kind, name, label, nm, med, now, ids, last, _ in recs
    ]
    plan_rows = []
    for i, tot_n, e in sorted(plans, key=lambda p: (-(p[1] - p[0]) * p[2]["cents"], p[2]["key"]))[
        :15
    ]:
        plan_rows.append(
            [
                "card instalment",
                e["name"],
                e["label"],
                "%d of %d" % (i, tot_n),
                brl(e["cents"]),
                brl((tot_n - i) * e["cents"]),
                R.t(
                    notes,
                    "decision #%s; %s"
                    % (
                        e["decision"],
                        R.cmd("--cut", cut, "--trace --label", e["label"], "--month", e["month"]),
                    ),
                ),
            ]
        )
    due = sum(e["cents"] for _, _, e in plans)
    facts = {
        "loan_or_financing_payees": len(loans),
        "loan_or_financing_typical_monthly": brl(sum(loans)),
        "fixed_debit_or_subscription_payees": len(fixed),
        "fixed_debits_or_subscriptions_monthly_total": brl(sum(fixed)),
        "open_card_instalment_plans": len(plans),
        "card_instalments_due_monthly": brl(due),
        "card_instalments_still_to_pay": brl(sum((t - i) * e["cents"] for i, t, e in plans)),
        "recurring_commitments_monthly_total": brl(sum(loans) + sum(fixed) + due),
    }
    S["recurring"] = (
        "Recurring commitments",
        facts,
        "Recurring commitments come to about R$%s a month: R$%s in loans "
        "or financing, R$%s in fixed debits or subscriptions and R$%s in card instalments."
        % (
            facts["recurring_commitments_monthly_total"],
            facts["loan_or_financing_typical_monthly"],
            facts["fixed_debits_or_subscriptions_monthly_total"],
            facts["card_instalments_due_monthly"],
        ),
        "haiku",
    )
    R.blocks.append(
        (
            "recurring",
            [
                (
                    "p",
                    "Detected from the decision keys: a payee paid in at least 3 of the last 6 "
                    "months (%s to %s), still paid in the last two, with month totals within 20%% "
                    "of each other (loans: any amount). Card instalments come from the instalment "
                    "fields of the card rows (instalment n of total, amount above zero) with "
                    "instalments still to come; the 15 largest by amount still to pay are shown, "
                    "of %d open plan%s."
                    % (last6[0], cm, len(plans), "" if len(plans) == 1 else "s"),
                ),
                (
                    "table",
                    [
                        "Kind",
                        "Payee",
                        "Label",
                        "Months paid",
                        "Typical month",
                        "In %s" % cm,
                        "Trace",
                    ],
                    rec_rows,
                ),
                (
                    "table",
                    ["Kind", "Merchant", "Label", "Instalment", "Monthly", "Still to pay", "Trace"],
                    plan_rows,
                ),
            ],
            notes,
        )
    )

    # transfers to and from people
    people: dict[str, dict[str, Any]] = {}  # sums in, out and rows; sets of months and dec
    for e in live:
        if e["label"] == "transfer_person":
            p = people.setdefault(
                e["name"], {"in": 0, "out": 0, "rows": 0, "months": set(), "dec": set()}
            )
            p[e["direction"]] += e["cents"]
            p["rows"] += 1
            p["months"].add(e["month"])
            p["dec"].add(e["decision"])
    notes, trows = [], []
    order = sorted(people, key=lambda k: (-(people[k]["in"] + people[k]["out"]), k))
    for name in order[:15]:
        p = people[name]
        trows.append(
            [
                name,
                brl(p["in"]),
                brl(p["out"]),
                brl(p["in"] - p["out"]),
                p["rows"],
                len(p["months"]),
                R.t(
                    notes,
                    "decision %s; %s"
                    % (
                        ", ".join("#%d" % i for i in sorted(x for x in p["dec"] if x)),
                        R.cmd("--cut", cut, "--trace --label transfer_person"),
                    ),
                ),
            ]
        )
    p_in, p_out = sum(p["in"] for p in people.values()), sum(p["out"] for p in people.values())
    trows.append(
        [
            "All %d people" % len(people),
            brl(p_in),
            brl(p_out),
            brl(p_in - p_out),
            sum(p["rows"] for p in people.values()),
            len({m for p in people.values() for m in p["months"]}),
            "",
        ]
    )
    facts = {
        "people_with_transfers": len(people),
        "person_transfer_rows": sum(p["rows"] for p in people.values()),
        "received_from_people": brl(p_in),
        "sent_to_people": brl(p_out),
        "net_received_from_people": brl(p_in - p_out),
        "person_transfers_share_of_all_value_pct": pct((p_in + p_out) / total_v),
    }
    S["people"] = (
        "Transfers to people (purpose not stated)",
        facts,
        "R$%s went to and R$%s came from %d people; the data does not say what for."
        % (facts["sent_to_people"], facts["received_from_people"], len(people)),
        "haiku",
    )
    R.blocks.append(
        (
            "people",
            [
                (
                    "p",
                    "Purpose not stated: the bank data names the person but not why money moved, "
                    "so these transfers are not counted as spending or income, and not called "
                    "rent, loans or family support unless the person says so. Net is received "
                    "minus sent. Largest %d of %d people shown; the last row covers all of them."
                    % (min(15, len(people)), len(people)),
                ),
                (
                    "table",
                    ["Person", "Received from", "Sent to", "Net", "Rows", "Months", "Trace"],
                    trows,
                ),
            ],
            notes,
        )
    )

    guesses = unsure.section(rows, R, cut)
    if guesses:
        S["unsure"] = guesses[0]
        R.blocks.append(guesses[1])

    with texts.use("en"):
        waiting = leftout.sentences(base, cut)
        if waiting:
            S["pending"] = (leftout.title(), {}, " ".join(waiting), None)

    # unknown share
    notes = []
    u, un = an["unknown"], an["unknown_never_asked"]
    kinds: dict[str, list[int]] = {}
    for e in rows:
        if e["label"] == "unknown":
            k = kinds.setdefault(e["kind"], [0, 0])
            k[0] += 1
            k[1] += e["cents"]
    trows = [
        [
            k,
            v[0],
            brl(v[1]),
            pct(v[1] / total_v),
            R.t(notes, R.cmd("--cut", cut, "--trace --label unknown")),
        ]
        for k, v in sorted(kinds.items())
    ]
    trows.append(["all", u["rows"], u["value"], pct(u["value_share"]), ""])
    facts = {
        "rows_labelled_unknown": u["rows"],
        "value_labelled_unknown": u["value"],
        "rows_labelled_unknown_pct": pct(u["rows_share"]),
        "value_labelled_unknown_pct": pct(u["value_share"]),
        "rows_with_no_stored_decision": un["rows"],
    }
    S["unknown"] = (
        "What we could not label",
        facts,
        "%s transactions worth R$%s (%s%% of all money moved) are labelled unknown."
        % (u["rows"], u["value"], facts["value_labelled_unknown_pct"]),
        "haiku",
    )
    arows, left = [], unk_v
    for name, g, how in top_unknown(rows):
        value = sum(e["cents"] for e in g)
        left -= value
        if isinstance(how, str):
            note = R.cmd(
                "--cut", cut, "--correct reclassify --key '%s' --label LABEL" % how, flag=False
            )
        else:
            note = (
                "the name is not shown here. Find the rows marked decision %s in %s, which runs "
                "on your machine. "
                "Then pass their decision key, or the ledger key if the trace says so: %s"
                % (
                    how[1],
                    R.cmd("--cut", cut, "--trace --label unknown --month", how[0]),
                    R.cmd(
                        "--cut",
                        cut,
                        "--correct reclassify --key 'DECISION KEY' --label LABEL",
                        flag=False,
                    ),
                )
            )
        arows.append(
            [
                name,
                g[0]["direction"],
                len(g),
                brl(value),
                pct(value / (unk_v or 1)),
                pct(left / total_v),
                R.t(notes, note),
            ]
        )
    R.blocks.append(
        (
            "unknown",
            [
                (
                    "p",
                    "Unknown is a deliberate label: when the evidence does not say what money was "
                    "for, the row stays unknown rather than guessed (R3). A counterparty whose "
                    "name is withheld from the model for privacy is judged from its type, MCC and "
                    "amount pattern only, and often stays unknown.",
                ),
                ("table", ["Source", "Rows", "Value", "Share of value %", "Trace"], trows),
                (
                    "p",
                    "Leaving out internal moves, unknown is %s%% of the money, transfers to or "
                    "from people with no stated purpose are %s%%, and likely categories that "
                    "nobody confirmed are %s%%: together, %s%% is not explained."
                    % (ext["unknown"], ext["people"], ext["guessed"], ext["both"]),
                ),
            ]
            + (
                [
                    (
                        "p",
                        "Answers that would explain the most: the payees or patterns labelled "
                        "unknown that hold the most money. For a payee, one answer, given once, "
                        "covers all its rows and later ones. LABEL is a category name or a new "
                        "one, such as rent; run the cut again to apply it.",
                    ),
                    (
                        "table",
                        [
                            "Who",
                            "Direction",
                            "Rows",
                            "Value",
                            "Share of unknown value %",
                            "Unknown left once this and the rows above are answered, "
                            "% of all money",
                            "Command",
                        ],
                        arows,
                    ),
                ]
                if arows
                else []
            )
            + unsure.review_blocks(base, rows, R, cut, notes),
            notes,
        )
    )

    # what changed since the last cut
    notes, blocks = [], []
    if p_an:
        common = [m for m in an["months"] if m <= prev_cut[:7]]
        cat_now = {(c["direction"], c["label"]): c for c in an["categories"]}
        cat_old = {(c["direction"], c["label"]): c for c in p_an["categories"]}
        diffs = []
        for cat in sorted(set(cat_now) | set(cat_old)):
            before = (
                sum((Decimal(cat_old[cat]["months"].get(m, "0")) for m in common), Decimal(0))
                if cat in cat_old
                else Decimal(0)
            )
            now = (
                sum((Decimal(cat_now[cat]["months"].get(m, "0")) for m in common), Decimal(0))
                if cat in cat_now
                else Decimal(0)
            )
            if before != now:
                diffs.append((cat, before, now))
        diffs.sort(key=lambda d: (-abs(d[2] - d[1]), d[0]))
        fl = metrics.flips(p_an, an)
        new_rows = len({r["row"] for r in an["rows"]} - {r["row"] for r in p_an["rows"]})
        new_keys = len({r["key"] for r in an["rows"]} - {r["key"] for r in p_an["rows"]})
        rest = led["restated_closed_months"]
        facts = {
            "previous_cut": prev_cut,
            "rows_new_since_previous_cut": new_rows,
            "decision_keys_new_since_previous_cut": new_keys,
            "rows_compared_with_previous_cut": fl["compared"],
            "label_flips_without_new_evidence": len(fl["flips"]),
            "rows_relabelled_by_a_correction": fl["changed_by_correction"],
            "rows_relabelled_with_a_new_row_on_the_same_key": len(
                fl["changed_with_new_rows_on_key"]
            ),
            "closed_months_restated": len(rest),
            "categories_whose_totals_for_earlier_months_changed": len(diffs),
            "newest_month_inflow_all": brl(
                sum(
                    int(Decimal(c["months"].get(cm, "0")) * 100)
                    for c in an["categories"]
                    if c["direction"] == "in"
                )
            ),
            "newest_month_outflow_all": brl(
                sum(
                    int(Decimal(c["months"].get(cm, "0")) * 100)
                    for c in an["categories"]
                    if c["direction"] == "out"
                )
            ),
        }
        blocks.append(
            (
                "table",
                ["What", "Count"],
                [
                    ["new rows since %s" % prev_cut, new_rows],
                    ["new decision keys", new_keys],
                    ["rows compared with the previous cut", fl["compared"]],
                    ["label changed with no new evidence (flip)", len(fl["flips"])],
                    ["label changed by a correction from the person", fl["changed_by_correction"]],
                    [
                        "label changed with a new row on the same key",
                        len(fl["changed_with_new_rows_on_key"]),
                    ],
                ],
            )
        )
        blocks.append(
            (
                "p",
                "Restatements: closed months whose ledger totals moved since the previous cut "
                "(rows seen late, or rows that turned out to be mirrors of a bill payment). "
                "Disclosed, never silent. These are ledger totals, before corrections; the "
                "headline table is after the person's corrections, so the two differ only where a "
                "correction moves money (a spread or a cancel).",
            )
        )
        blocks.append(
            (
                "table",
                [
                    "Month",
                    "Inflow before",
                    "Inflow now",
                    "Outflow before",
                    "Outflow now",
                    "Why (rows)",
                    "Trace",
                ],
                [
                    [
                        r["month"],
                        r["inflow_before"],
                        r["inflow_after"],
                        r["outflow_before"],
                        r["outflow_after"],
                        "; ".join("%s: %d" % kv for kv in sorted(r["causes"].items())),
                        R.t(
                            notes,
                            "outputs/u%d/cut-%s/ledger.json#restated_closed_months" % (n, cut),
                        ),
                    ]
                    for r in rest
                ]
                or [["none", "", "", "", "", "", ""]],
            )
        )
        blocks.append(
            (
                "p",
                "Category totals over the months both cuts cover (to %s) that changed, largest "
                "first. Restatements and corrections both show up here and are not told apart."
                % prev_cut[:7],
            )
        )
        blocks.append(
            (
                "table",
                ["Direction", "Category", "At %s" % prev_cut, "Now", "Trace"],
                [
                    [
                        d,
                        label,
                        brl(int(a * 100)),
                        brl(int(b * 100)),
                        R.t(
                            notes,
                            "%s vs %s"
                            % (
                                R.cmd("--cut", prev_cut, "--trace --label", label),
                                R.cmd("--cut", cut, "--trace --label", label),
                            ),
                        ),
                    ]
                    for (d, label), a, b in diffs[:12]
                ]
                or [["none", "", "", "", ""]],
            )
        )
        fb = "Since %s, %d rows arrived and %d settled labels changed without new evidence." % (
            prev_cut,
            new_rows,
            len(fl["flips"]),
        )
    else:
        facts, fb = (
            {"previous_cut": None},
            "This is the first cut in the store, so nothing is compared.",
        )
        blocks.append(("p", fb))
    S["changes"] = ("What changed since the last cut", facts, fb, "haiku")
    R.blocks.append(("changes", blocks, notes))

    # corrections from the person (demonstrations are in the appendix)
    notes, trows = [], []
    user_dec: dict[int, set[int]] = {}
    for i, by_cor in base.execute(
        "SELECT id, correction FROM decisions WHERE correction IS NOT NULL AND cut<=?", (cut,)
    ):
        user_dec.setdefault(by_cor, set()).add(i)
    params = {c["id"]: c["params"] for c in dec.corrections(base, cut)}
    for cor in an["corrections"]:
        what, hit = _what(cor, params[cor["id"]], an, rows, user_dec.get(cor["id"], ()))
        val = brl(sum(x["cents"] for x in hit if x)) if cor["kind"] != "track" else ""
        trows.append(
            [
                "#%d" % cor["id"],
                cor["kind"],
                what,
                cor["cut"],
                len(hit),
                val,
                R.t(
                    notes,
                    "correction #%d; decisions %s"
                    % (
                        cor["id"],
                        ", ".join("#%d" % i for i in sorted(user_dec.get(cor["id"], ())))
                        or "none (acts on the view)",
                    ),
                ),
            ]
        )
    facts = {
        "corrections_from_the_person": len(an["corrections"]),
        "correction_kinds": sorted({c["kind"] for c in an["corrections"]}),
        "cancelled_inflow": an["cancelled"]["in"],
        "cancelled_outflow": an["cancelled"]["out"],
        "outflow_spread_into_later_months": an["spread_into_later_months"]["out"],
    }
    S["corrections"] = (
        "Corrections from the person",
        facts,
        "%d corrections from the person are in force; each "
        "holds at every later cut without being restated." % len(an["corrections"])
        if an["corrections"]
        else "The person has given no correction, so none is in force.",
        "haiku",
    )
    R.blocks.append(
        (
            "corrections",
            [
                (
                    "p",
                    "Typed corrections, stored once and honoured by every later cut. "
                    "Demonstration corrections chosen by a "
                    "script are not here and not in any number above: see the appendix.",
                ),
                (
                    "table",
                    ["#", "Kind", "What", "Given at cut", "Rows now", "Value", "Trace"],
                    trows,
                )
                if trows
                else ("p", "No corrections."),
            ],
            notes,
        )
    )

    # views the person asked for (code only; the section exists only when a view does)
    if an.get("views"):
        notes, blocks = (
            [],
            [
                (
                    "p",
                    "Each view is a stored filter, grouping and measure, recomputed at every cut. "
                    "It changes no total. Cancelled rows are out, a spread row counts in its "
                    "months, and internal moves are out unless the view names a category, payee or "
                    "word. The person's own words stay in the local store.",
                )
            ],
        )
        for shown in an["views"]:
            share = "share_of" in shown
            head = [
                shown["group_by"],
                "%s, %s%s"
                % (
                    {"in": "inflow", "out": "outflow"}[shown["direction"]],
                    shown["measure"],
                    "" if shown["measure"] == "count" else " (BRL)",
                ),
                "Rows",
            ]
            head += (
                [
                    "%% of %s excluding internal moves"
                    % {"in": "income", "out": "spending"}[shown["share_of"]]
                ]
                if share
                else []
            )
            vrows = [
                [g["group"], _blank(g["value"]), g["rows"]]
                + ([_blank(g["share"])] if share else [])
                for g in shown["groups"]
            ]
            vrows.append(
                ["total", _blank(shown["total"]), len(shown["rows"])]
                + ([_blank(shown["total_share"])] if share else [])
            )
            aside = shown["internal_moves_left_out"]
            blocks += [
                (
                    "p",
                    "%s (correction #%d, since cut %s). Trace: %s.%s"
                    % (
                        shown["title"],
                        shown["correction"],
                        shown["since_cut"],
                        R.t(notes, R.cmd("--cut", cut, "--trace --view %d" % shown["correction"])),
                        " Left out as internal moves: %s, R$%s."
                        % (_rows(aside["rows"]), aside["value"])
                        if aside["rows"]
                        else "",
                    ),
                ),
                ("table", head, vrows),
            ]
        S["views"] = (
            "Views the person asked for",
            {},
            "%d %s in force, recomputed by code at this cut."
            % (len(an["views"]), "view is" if len(an["views"]) == 1 else "views are"),
            None,
        )
        R.blocks.append(("views", blocks, notes))

    # how sure are we (code only)
    notes = []
    low = [e for e in rows if e["decision"] and conf.get(e["decision"]) == "low"]
    model = [e for e in rows if e["source"] not in ("rule", "user", "none")]
    cold_p = os.path.join(out_root, "cold-check", "cut-%s" % cut, "result.json")
    cold = None
    if os.path.exists(cold_p):
        with open(cold_p, encoding="utf-8") as f:
            cold = json.load(f)
    sure = {
        "unknown": pct(u["value_share"]),
        "low": pct(sum(e["cents"] for e in low) / total_v),
        "model": pct(sum(e["cents"] for e in model) / total_v),
    }
    why = cold_gap(cold, cold_p, {e["key"]: e["month"] for e in rows}) if cold else ""
    trows = [
        [
            "unknown, share of value %",
            sure["unknown"],
            R.t(notes, R.cmd("--cut", cut, "--trace --label unknown")),
        ],
        ["unknown, share of money excluding internal moves %", ext["unknown"], ""],
        [
            "to or from people with no stated purpose, share of money excluding internal moves %",
            ext["people"],
            "",
        ],
        [
            "not explained (the two above together), share of money excluding internal moves %",
            ext["both"],
            "",
        ],
        [
            "low-confidence decisions, share of value %",
            sure["low"],
            R.t(
                notes,
                "decisions with confidence low (first 30): %s"
                % (
                    ", ".join(
                        "#%d" % i
                        for i in sorted({e["decision"] for e in low if e["decision"]})[:30]
                    )
                    or "none"
                ),
            ),
        ],
        [
            "decided by a model, share of value %",
            sure["model"],
            R.t(notes, "outputs/u%d/cut-%s/analysis.json#rows (source = model id)" % (n, cut)),
        ],
        [
            "two cold runs, each from an empty store, against each other: "
            "rows labelled differently",
            "%s of %s" % (cold["rows_differing"], cold["rows"]) if cold else "not measured",
            R.t(notes, "outputs/u%d/cold-check/cut-%s/result.json" % (n, cut)),
        ],
        [
            "two cold runs against each other: share of value labelled differently %",
            pct(cold["value_share_differing"]) if cold else "not measured",
            "",
        ],
    ]
    vs = cold_vs_report(cold_p, cut, rows) if cold else []
    for n_, d, b_, dv, bv in vs:
        trows.append(
            [
                "cold run %d against this report's labels, rows both have: rows labelled "
                "differently" % n_,
                "%d of %d (%s%% of their value)" % (d, b_, pct(dv / (bv or 1))),
                R.t(
                    notes,
                    "outputs/u%d/cold-check/cut-%s/run-%d/cut-%s/analysis.json#rows"
                    % (n, cut, n_, cut),
                ),
            ]
        )
    cold_txt = (
        "two runs from an empty store labelled %s of %s rows (%s%% of value) differently from "
        "each other%s%s"
        % (
            cold["rows_differing"],
            cold["rows"],
            pct(cold["value_share_differing"]),
            ", and differently from this report on %s of the value both cover"
            % " and ".join("%s%%" % pct(dv / (bv or 1)) for _, _, _, dv, bv in vs)
            if vs
            else "",
            " (%s)" % why if why else "",
        )
        if cold
        else "the cold re-run has not been measured for this cut"
    )
    not_explained = (
        "leaving out internal moves, %s%% of the money is not explained: %s%% is labelled unknown"
        ", %s%% moved to or from people with no stated purpose and %s%% has a likely category that "
        "nobody confirmed" % (ext["both"], ext["unknown"], ext["people"], ext["guessed"])
    )
    uncertain = (
        "How sure: %s. Counting every move, %s%% of value is labelled unknown, %s%% rests on "
        "low-confidence decisions, and %s."
        % (not_explained, sure["unknown"], sure["low"], cold_txt)
    )
    S["sure"] = (
        "How sure are we",
        {},
        "%s%% of value is labelled unknown, %s%% rests on low-confidence decisions and "
        "%s%% was decided by a model; %s. %s."
        % (
            sure["unknown"],
            sure["low"],
            sure["model"],
            cold_txt,
            not_explained[0].upper() + not_explained[1:],
        ),
        None,
    )
    R.blocks.append(
        (
            "sure",
            [
                (
                    "p",
                    "Warm re-runs replay stored decisions, so a settled label does not move unless "
                    "new data or a correction says so. The cold check runs the cut twice, each "
                    "time from an empty store with the model asked again, and compares the two "
                    "runs with each other. It shows how much the stored decisions protect. Each "
                    "run is also compared with the labels of this report."
                    + ("" if cold else " The cold check has not been run for this cut.")
                    + (
                        " The cold check does not cover exactly the rows of this report: %s. It is "
                        "one sample, so it is indicative only." % why
                        if why
                        else ""
                    ),
                ),
                ("table", ["Measure", "Value", "Trace"], trows),
            ],
            notes,
        )
    )

    s = S
    facts = {
        "months_covered": s["headline"][1]["months_covered"],
        "last_month": cm,
        "inflow_excluding_internal_moves": s["headline"][1]["inflow_excluding_internal_moves"],
        "outflow_excluding_internal_moves": s["headline"][1]["outflow_excluding_internal_moves"],
        "net_excluding_internal_moves": s["headline"][1]["net_excluding_internal_moves"],
        "largest_outflow_categories": cast(
            "list[dict[str, str]]", s["outflow"][1]["largest_outflow_categories"]
        )[:3],
        "recurring_commitments_monthly_total": s["recurring"][1][
            "recurring_commitments_monthly_total"
        ],
        "sent_to_people": s["people"][1]["sent_to_people"],
        "received_from_people": s["people"][1]["received_from_people"],
    }
    S["summary"] = (
        "Summary",
        facts,
        "Over %d months to %s, money out excluding internal moves was R$%s, of which R$%s went to "
        "people with no stated purpose; R$%s a month is committed to recurring payments."
        % (
            cast("int", facts["months_covered"]),
            cm,
            facts["outflow_excluding_internal_moves"],
            facts["sent_to_people"],
            facts["recurring_commitments_monthly_total"],
        ),
        "sonnet",
    )
    R.uncertain = uncertain
    R.found, R.asked = highlights.lines(base, rows, R)

    # appendix: each demonstration correction alone, against the numbers above
    notes, trows, holds = [], [], []
    base_tot = _cat_totals(an)
    check_root = os.path.join(
        os.path.dirname(os.path.abspath(out_root)),
        "corrections-check",
        os.path.basename(os.path.abspath(out_root)),
    )
    raw_params = dict(conn.execute("SELECT id, params FROM corrections"))
    for cid in demo:
        one = without(conn, [d for d in demo if d != cid])
        _, rows_c, an_c = _at(one, cut, user)
        cor = [x for x in an_c["corrections"] if x["id"] == cid][0]
        decided = {i for (i,) in one.execute("SELECT id FROM decisions WHERE correction=?", (cid,))}
        what, hit = _what(
            cor,
            dict((x["id"], x["params"]) for x in dec.corrections(one, cut))[cid],
            an_c,
            rows_c,
            decided,
        )
        moved = [
            (k, base_tot.get(k, Decimal(0)), v)
            for k, v in _cat_totals(an_c).items()
            if v != base_tot.get(k, Decimal(0))
        ]
        moved += [(k, v, Decimal(0)) for k, v in base_tot.items() if k not in _cat_totals(an_c)]
        moved.sort(key=lambda x: (x[0][0], x[0][1]))
        if cor["kind"] == "track":
            th = [t for t in an_c["themes"] if t["correction"] == cid][0]
            moved_txt = [("theme %s (tracked, no total moves)" % th["theme"], "", th["total"])]
        else:
            moved_txt = [
                ("%s %s" % k, brl(int(a * 100)), brl(int(b * 100))) for k, a, b in moved
            ] or [("no category total moves", "", "")]
        tid = R.t(
            notes,
            "correction #%d (demonstration); in the main store, where all demonstrations apply: %s"
            % (
                cid,
                R.cmd(
                    "--cut",
                    cut,
                    "--trace --label",
                    moved[0][0][1] if moved else "unknown",
                    flag=False,
                ),
            ),
        )
        for j, (total, was, then) in enumerate(moved_txt):
            trows.append(
                [
                    "#%d" % cid if j == 0 else "",
                    cor["kind"] if j == 0 else "",
                    what if j == 0 else "",
                    len(hit) if j == 0 else "",
                    total,
                    was,
                    then,
                    tid if j == 0 else "",
                ]
            )
        h = _holds_later(check_root, cor["kind"], raw_params[cid])
        holds.append(
            "#%d: %s"
            % (
                cid,
                "in the corrections check the same correction, given at %s on %s, still "
                "holds at %s, 3 cuts later, on %s." % (h[0], _rows(h[2]), h[1], _rows(h[3]))
                if h and h[3] > 0 and h[3] >= h[2]
                else (
                    "in the corrections check it does not hold 3 cuts later."
                    if h
                    else "not checked 3 cuts later (no corrections-check store)."
                ),
            )
        )
        one.close()
    S["demo"] = (
        "Example corrections (demonstration, chosen by a script, not by the person)",
        {},
        (
            "%d %s chosen by a script from the data to show how corrections work. The person did "
            "not give %s, and no number above includes %s. Each row shows the totals one "
            "correction moves, applied alone to the numbers above."
            % (
                (len(demo), "correction was", "it", "it")
                if len(demo) == 1
                else (len(demo), "corrections were", "them", "them")
            )
        )
        if demo
        else "No demonstration correction is in the store.",
        None,
    )
    R.blocks.append(
        (
            "demo",
            [
                (
                    "table",
                    ["#", "Kind", "What", "Rows", "Total moved", "Without it", "With it", "Trace"],
                    trows,
                )
            ]
            + ([("p", "Still holding later: " + " ".join(holds))] if holds else []),
            notes,
        )
    )
    base.close()
    return R, S


ORDER = (
    "summary",
    "headline",
    "outflow",
    "inflow",
    "recurring",
    "people",
    "unsure",
    "pending",
    "unknown",
    "changes",
    "corrections",
    "views",
    "sure",
    "demo",
)


def _blank(x: object) -> object:
    return "-" if x is None else x


def _md_cell(x: object) -> str:
    return str(x).replace("|", "\\|")


def readable(x: object) -> str:
    """The same text with its amounts in groups of three and the minus before the currency."""
    return re.sub(
        r"(?<![\w.,$-])(R\$)?(-?)(\d+)\.(\d\d)(?![\d%]|\.\d)",
        lambda m: "%s%s%s" % (m[2], m[1] or "", amount(int(m[3] + m[4]))),
        str(x),
    )


def render(
    R: Report, S: Mapping[str, Section], paras: Mapping[str, Paragraph], user: str, cut: str
) -> tuple[str, str]:
    """The analysis for a person: what stands out, the open questions, the sections with their
    tables. How to trace each figure, and how each paragraph was written, is the appendix."""
    intro = (
        "Every number is computed by code from the ledger and the decision log. Amounts are in "
        "BRL. The marks in brackets and the trace column (N1, Q1, T1) point to the appendix, which "
        "says how to check each figure. People appear as Person A, B..; the account holder as "
        "Holder."
    )
    md = ["# Cashflow analysis: %s, cut %s" % (user, cut), "", intro, ""]
    html = [
        "<!DOCTYPE html>",
        '<html lang="en"><head><meta charset="utf-8"><title>Cashflow analysis %s, cut %s</title>'
        "<style>body{font-family:system-ui,sans-serif;margin:2rem;color:#222;"
        "max-width:64rem}table{border-collapse:"
        "collapse;margin:0.5rem 0 1rem}th,td{border:1px solid #ccc;padding:0.2rem "
        "0.5rem}th{background:#f3f3f3;"
        "text-align:left}.muted{color:#666;font-size:0.85rem}"
        ".prose{background:#f8f8f4;padding:0.5rem 0.8rem}"
        "</style></head><body>" % (escape(user), escape(cut)),
        "<h1>Cashflow analysis: %s, cut %s</h1>" % (escape(user), escape(cut)),
        "<p>%s</p>" % escape(intro),
    ]
    end: list[tuple[str, str, Notes]] = []  # title, how the paragraph was written, traces

    def top(title: str, letter: str, said: Notes) -> None:
        if not said:
            return
        ids = ["%s%d" % (letter, i + 1) for i in range(len(said))]
        md.extend(["## " + title, ""])
        html.append("<h2>%s</h2><ul>" % escape(title))
        for i, (text, _) in zip(ids, said):
            md.append("- %s [%s]" % (text, i))
            line = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", escape(text))
            html.append('<li>%s <a href="#%s">[%s]</a></li>' % (line, i, i))
        md.append("")
        html.append("</ul>")
        end.append((title, "Written by code.", [(i, how) for i, (_, how) in zip(ids, said)]))

    top("What stands out", "N", R.found)
    top("Open questions", "Q", R.asked)
    blocks = dict((k, (b, n)) for k, b, n in R.blocks)
    for sec in [s for s in ORDER if s in S]:
        title = S[sec][0]
        text, source, key = paras[sec]
        if sec == "summary":
            text = text + " " + R.uncertain
        text = readable(text)
        # the key prefix in groups of 4 (a run of 11 hex digits would look like a CPF to a scanner)
        how = "Paragraph: %s%s." % (
            source,
            ", cache %s" % ":".join(key[i : i + 4] for i in (0, 4, 8)) if key else "",
        )
        if sec == "summary":
            how += ' The part from "How sure" on is written by code.'
        md += ["## " + title, "", text, ""]
        html += ["<h2>%s</h2>" % escape(title), '<p class="prose">%s</p>' % escape(text)]
        b, notes = blocks.get(sec, ([], []))
        end.append((title, how, notes))
        for blk in b:
            if blk[0] == "p":
                md += [readable(blk[1]), ""]
                html.append("<p>%s</p>" % escape(readable(blk[1])))
            elif blk[2]:
                md += [
                    "| " + " | ".join(_md_cell(h) for h in blk[1]) + " |",
                    "|" + "---|" * len(blk[1]),
                ]
                cells = [[readable(x) for x in r] for r in blk[2]]
                md += ["| " + " | ".join(_md_cell(x) for x in r) + " |" for r in cells] + [""]
                html.append(
                    "<table><tr>%s</tr>" % "".join("<th>%s</th>" % escape(str(h)) for h in blk[1])
                )
                html += [
                    "<tr>%s</tr>"
                    % "".join(
                        "<td>%s</td>"
                        % ('<a href="#%s">%s</a>' % (x, x) if re.match(r"^T\d+$", x) else escape(x))
                        for x in r
                    )
                    for r in cells
                ]
                html.append("</table>")
    about = (
        "Generated by `cashflow/analyse/report.py`. Paragraphs are written by a model from that "
        "section's numbers only, and checked: every number, with its sign, is one of the "
        "section's numbers. The check validates digits, not meaning. The first two sections, "
        "zero values, the uncertainty sentence and some other sections are written by code."
    )
    md += ["## Appendix: how to check each figure", "", about, ""]
    html += ["<h2>Appendix: how to check each figure</h2>", "<p>%s</p>" % escape(about)]
    for title, how, notes in end:
        md += ["### " + title, "", "_%s_" % how, ""]
        html += [
            "<h3>%s</h3>" % escape(title),
            '<p class="muted">%s</p>' % escape(how),
        ]
        if notes:
            md += ["- %s: %s" % (i, t) for i, t in notes] + [""]
            html.append(
                '<ul class="muted">%s</ul>'
                % "".join('<li id="%s">%s: %s</li>' % (i, i, escape(t)) for i, t in notes)
            )
    html += ["</body></html>", ""]
    return "\n".join(md), "\n".join(html)


def write(
    conn: sqlite3.Connection, user: str, n: int, cut: str, out_root: str, client: Client | None
) -> str:
    """Compute, write the prose (cached), render. -> summary line with calls and cost of this
    run."""
    dec.init(conn)
    if cut not in {r[0] for r in conn.execute("SELECT DISTINCT cut FROM sync_log")}:
        raise SystemExit("run cut %s first" % cut)
    before = client.snapshot() if client else None
    R, S = compute(conn, user, n, cut, out_root)
    paras = {
        sec: prose(conn, client, S[sec][0], S[sec][3], S[sec][1], S[sec][2])
        for sec in ORDER
        if sec in S
    }
    md, html = render(R, S, paras, user, cut)
    d = os.path.join(out_root, "report")
    os.makedirs(d, exist_ok=True)
    out = {}
    for name, body in (("analysis.md", md), ("analysis.html", html)):
        b = body.encode("utf-8")
        with open(os.path.join(d, name), "wb") as f:
            f.write(b)
        out[name] = hashlib.sha256(b).hexdigest()
    calls, cost = 0, 0.0
    if client and before:
        now = client.snapshot()
        calls = sum(now["calls"].values()) - sum(before["calls"].values())
        cost = now["cost_usd"] - before["cost_usd"]
    rec = {
        "user": user,
        "cut": cut,
        "calls": calls,
        "cost_usd": round(cost, 6),
        "paragraphs": {sec: paras[sec][1] for sec in paras},
        "sha256": out,
    }
    with open(os.path.join(d, "runs.jsonl"), "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, sort_keys=True) + "\n")
    return "report %s cut %s: %d model calls, US$%.4f; analysis.md sha256 %s" % (
        user,
        cut,
        calls,
        cost,
        out["analysis.md"][:16],
    )
