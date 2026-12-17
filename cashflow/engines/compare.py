"""The brief's three directions and ours, side by side on the same rows. Decision D-001 in
docs/decisions.md chose ours; the others are the paths it rejected.

  python3 -m cashflow.engines.compare --user 1 --engine regenerate --cut 2026-04-30 --model claude
      # one real call; add --variant repeat for the same input once more
  python3 -m cashflow.engines.compare --user 1 --engine ai_code --cut 2026-05-31 --variant corrected
      # replays, no call
  python3 -m cashflow.engines.compare --collect
      # rewrites engine_results.json

Engines (the case brief, section 6):
  regenerate    the model gets every counted row of the period at every run and returns the whole
                analysis, its own sums included. Nothing is stored; a correction is only text added
                to the prompt.
  resolve_once  each payee resolved once into the fixed categories, then code. It reuses OUR stored
                decisions, so its labels are ours by construction: only what happens to corrections
                can differ.
  ai_code       the model writes one Python function at the first cut, from the field list and a
                masked sample. It is re-run as it is at later cuts (sandbox.py). A correction means
                asking for new code.
  rules_only    our rules and code with no model ever: what the rules cannot decide stays unknown.
                It has typed commands and no way to read a request in plain language.
  ours          the existing pipeline: decisions and typed corrections replayed by judgment.py and
                analysis.py.
All five get the same rows, from our count-once ledger: the comparison is about judgment, not about
parsing or counting.

Variants: base, repeat (the same input once more), corrected (the REQUESTS, given once at the first
cut). Numbers a model returns are never repaired: they are measured against the sum of the rows it
labelled. There is no ground truth for labels, so nothing here is an accuracy.
Every reply is stored under <out>/u<N>/<engine>/; --model none (the default) only replays those and
never calls. Stores are opened read-only and copied to memory. load() reads the committed
aggregates, engine_results.json."""

from __future__ import annotations

import argparse
import collections
import datetime
import hashlib
import json
import os
import re
import sqlite3
import sys
import time
from collections.abc import Callable, Mapping, Sequence, Set
from typing import Any, cast

from cashflow import llm, paths
from cashflow.analyse import report
from cashflow.analyse.analysis import Analysis, analyse, spread_parts
from cashflow.cli import STATE, find_export
from cashflow.decide import corrections, names
from cashflow.decide import decisions as dec
from cashflow.decide import judgment as jd
from cashflow.decide import privacy as pv
from cashflow.decide.judgment import Row
from cashflow.engines import sandbox
from cashflow.ingest.ledger import Ledger, build
from cashflow.llm import BudgetExceeded, ClaudeCodeClient, FakeClient
from cashflow.util import Json, brl, parse_day

HERE = os.path.dirname(os.path.abspath(__file__))

ENGINES = ("regenerate", "ai_code", "resolve_once", "rules_only", "ours")
VARIANTS = ("base", "repeat", "corrected")
CUTS = ("2026-04-30", "2026-05-31", "2026-06-30")
FIRST = CUTS[0]
# one regenerate run writes about 100k tokens: Haiku to afford it
MODEL = {"regenerate": "haiku", "ai_code": "sonnet"}
MAX_CALLS, MAX_COST, TIMEOUT = 40, 2.0, 900  # this experiment's own limit, inside the shared one
RESULTS = os.path.join(HERE, "engine_results.json")
TOL = 1  # centavo
# written into every new result; change it with the counting
LEDGER = "since the overdraft fix of 2026-12-15 (7d9a7f4)"
REQUEST_WORDING = (  # what request_text told the two AI engines in this comparison
    "the AI engines were told that requests are valid from the day they were given, which nobody "
    "asked for: in the benchmark, removing that raised the requests done from 3 to 10 (regenerate) "
    "and from 6 to 12 (ai_code) of 17. Not run again here, so their request "
    "results may be too low"
)
NO_REPLY = "no stored reply, and the model is off"
DROPPED = "not measured: left out to stay within the limit of %d calls and US$%.2f" % (
    MAX_CALLS,
    MAX_COST,
)
TRIP = ("2026-04-10", "2026-04-20")

CATEGORY_LIST = "\n".join(
    "- %s (%s): %s" % (k, d.replace(" ", "/"), m) for k, (m, d) in jd.CATEGORIES.items()
)
MEANING_TEXT = """Categories, with the directions each one allows:
%s
Internal moves (neither income nor spending): %s.
Use "unknown" when the data does not say what the money was for: a visible unknown is better than a wrong label. Money to or from a person is transfer_person unless the data or a request says what it was for. Never infer rent, loan or family from amounts or timing."""  # noqa: E501 - prompt text as sent
MEANING = MEANING_TEXT % (CATEGORY_LIST, ", ".join(jd.INTERNAL))

REGENERATE = (
    """You are the whole engine of a personal cashflow analysis for someone in Brazil. You receive every counted transaction of the period and return the complete analysis. You have no tools, and no program checks or completes your numbers: your sums are what the person will see. Do every sum yourself, payee by payee and month by month, and always fill in every field. Never return an empty or partial analysis: if you cannot be sure of a sum, give your best one.

Input: one block per payee. Its header is: ref | source | type | direction | card category code (MCC) or - | description. Descriptions are in Portuguese; names of people and of some businesses were replaced by "Person X" or "Business X (name withheld)". Below it, one line per month: YYYY-MM: day amount, day amount, ... (for a card row, the day it was posted to the bill). Amounts are in BRL, always positive; the direction says whether money came in or went out. Every transaction is already counted once: use them all, and do not look for duplicates.

"""  # noqa: E501 - prompt text as sent
    + MEANING
    + """

Return one JSON object. Only the last JSON object of the reply is read:
{"labels": {"K1": "<category>", ...every ref exactly once},
 "months": {"YYYY-MM": {"in": {"<category>": <sum>}, "out": {"<category>": <sum>}}, ...every month},
 "month_totals": {"YYYY-MM": {"in": <all money in>, "out": <all money out>}, ...},
 "totals": {"inflow": <all>, "outflow": <all>, "inflow_without_internal_moves": <n>, "outflow_without_internal_moves": <n>},
 "insights": ["<3 to 5 short sentences in Portuguese, about categories and months, naming no person or company>"],
 "exceptions": [["K1", "YYYY-MM-DD", "<category>"], ...only for transactions whose category differs from their payee's],
 "tables": {"<request number>": {"YYYY-MM": {"<column>": <number>}, ..., "total": {"<column>": <number>}}},
 "not_done": ["<request number>: <why>"]}
Amounts are plain numbers with two decimals. "months" holds every category that has money in that month. A percentage is written as 12.34. The person's requests, if any, come after the data: apply each one to the whole analysis. A request may need a category that is not in the list: create it, and money moved to it leaves the category it was in. A request that asks to see a figure goes in "tables" under its number, one entry per month and one for the whole period; leave "tables" empty otherwise. List in "not_done" a request you could not honour."""  # noqa: E501 - prompt text as sent
)

AI_CODE = (
    """You write the engine of a personal cashflow analysis for someone in Brazil: ONE Python 3.9 module with a function analyse(rows). You see the fields and a small sample, never all the rows. The code runs on all rows now, and again unchanged every month as new rows and new payees arrive, so write rules that generalise (words in the description, MCC ranges, type, source), not a list of the sample's payees.

Each row is a dict:
  id: string; date: "YYYY-MM-DD" (for a card row, the day it was posted to the bill); month: "YYYY-MM"; direction: "in" or "out"; cents: integer, always positive
  source: "account", "card", "fx_op" (currency exchange) or "loan_release" (loan payment)
  type: transaction type of Open Finance Brasil, or null; mcc: card merchant category code (ISO 18245) without leading zeros, as a string, or null
  payee: lower-case description in Portuguese without accents. Names of people and of some businesses were replaced by "Person X" or "Business X (name withheld)"; the words that could be kept follow the name.
Every transaction is already counted once: use them all, and do not look for duplicates.

"""  # noqa: E501 - prompt text as sent
    + MEANING
    + """

analyse(rows) returns a dict:
  "labels": {row id: category} for every row
  "months": {month: {"in": {category: cents}, "out": {category: cents}}}
  "month_totals": {month: {"in": cents, "out": cents}}
  "totals": {"inflow": cents, "outflow": cents, "inflow_without_internal_moves": cents, "outflow_without_internal_moves": cents}
  "insights": 3 to 5 short sentences in Portuguese computed from the rows, about categories and months, naming no person or company
  "tables": {request number as a string: {month: {column: cents}, ..., "total": {column: cents}}} for a request that asks to see a figure, else {}
  "not_done": ["<request number>: <why>"] for a request you could not honour, else []
All amounts are integers in cents; a percentage is an integer in hundredths of a percent (12.34%% is 1234). A request may need a category that is not in the list: create it, and money moved to it leaves the category it was in. The same input must give the same output: sort a set before iterating over it.

The code runs in a sandbox that refuses anything else: only `import` of %s, with these names only: %s. No classes, no str.format (use f-strings or %%), no names starting with __, no file, network, clock or random access, no global statement. At most 20 seconds and 512 MB.
Reply with the module in one ```python code block and nothing after it."""  # noqa: E501 - prompt text as sent
    % (
        ", ".join(sorted(sandbox.MODULES)),
        "; ".join("%s: %s" % (m, " ".join(n)) for m, n in sorted(sandbox.MODULES.items())),
    )
)


class NotRun(Exception):
    """No stored reply and no model: the result is missing, and says so."""


class Unusable(NotRun):
    """The model was asked and gave no complete analysis. Its replies and their cost are kept."""

    def __init__(self, why: str, calls: Sequence[Json]) -> None:
        NotRun.__init__(
            self,
            "no complete analysis in %s: %s"
            % ("two replies" if len(calls) > 1 else "one reply", why),
        )
        self.calls = calls


# ---------------------------------------------------------------------------------- the shared rows
def open_copy(store: str) -> sqlite3.Connection:
    """In-memory copy of a store, without its demonstration corrections. The file is opened
    read-only."""
    src = sqlite3.connect(
        "file:%s?mode=ro" % store.replace("%", "%25").replace(" ", "%20").replace("?", "%3f"),
        uri=True,
    )
    try:
        return report.without(src, report.demo_ids(src))
    finally:
        src.close()


def at(conn: sqlite3.Connection, cut: str, user: str) -> tuple[Ledger, list[Row], Analysis]:
    """-> (ledger, rows labelled by our decisions, analysis) at one cut, with no model."""
    if cut not in {r[0] for r in conn.execute("SELECT DISTINCT cut FROM sync_log")}:
        raise NotRun("the store has no run of cut %s" % cut)
    led = build(conn, cut)
    led["user"] = user
    rows = jd.resolve(conn, cut, None)
    return led, rows, analyse(conn, rows, led)


OWN = "the bank marks this counterparty as the same holder"  # the reason our own rule gives


def same_holder(descriptor: str | None) -> bool:
    toks = pv.tokens(descriptor)
    return any(a in ("mesmo", "mesma") and b.startswith("titular") for a, b in zip(toks, toks[1:]))


def own_ids(rows: Sequence[Row]) -> set[str]:
    """Counterparties the bank marks as the person's own, as judgment.holder_ids finds them."""
    return {pv.digits(e["cp_id"]) for e in rows if same_holder(e["descriptor"])} - {""}


def describe(e: Row, deny: Set[str], own: Set[str]) -> str:
    """What a model may read about a payee: the masked name, then the safe words (as
    judgment.payload), and the bank's mark for the person's own account, which masking removes
    from the words and which our own rule reads."""
    cls, safe = pv.classify(e["kind"], e["descriptor"], e["cp_id"], e["cp_person"], deny)
    what = "%s; %s" % (e["name"], safe) if cls in ("person", "withheld") and safe else e["name"]
    mine = e["kind"] == "account" and (pv.digits(e["cp_id"]) in own or same_holder(e["descriptor"]))
    return "%s; %s" % (what, OWN) if mine else what


def groups_of(rows: Sequence[Row]) -> dict[str, list[Row]]:
    g: dict[str, list[Row]] = collections.OrderedDict()
    for e in rows:
        g.setdefault(e["dkey"], []).append(e)
    return g


# ------------------------------------------------------------------- requests (corrections as text)
def pick_requests(rows: Sequence[Row], cut: str) -> list[Json]:
    """Five requests as a person would type them. The payee of 1 and the payment of 2 are chosen by
    rule from the rows at the first cut. 4 and 5 were expected to defeat our own design: views have
    whole months, no exclusion and no ratio."""
    by: dict[str, list[Row]] = {}
    for e in rows:
        if (
            e["name"].startswith("Person ")
            and e["direction"] == "out"
            and e["tx_type"] == "PIX"
            and e["month"] <= cut[:7]
        ):
            by.setdefault(e["dkey"], []).append(e)
    monthly = [
        g
        for g in by.values()
        if len({e["month"] for e in g}) >= 6 and len(g) == len({e["month"] for e in g})
    ]
    tax = [
        e
        for e in rows
        if e["label"] == "taxes_fees"
        and e["direction"] == "out"
        and e["kind"] == "account"
        and e["month"] < cut[:7]
    ]
    out: list[Json] = []
    if monthly:
        g = max(monthly, key=lambda g: (sum(e["cents"] for e in g), g[0]["dkey"]))
        out.append(
            {
                "id": "1",
                "kind": "relabel",
                "key": g[0]["dkey"],
                "label": "housing",
                "text": "Os PIX mensais que envio para %s são o aluguel: conte como moradia "
                "(housing), inclusive os próximos." % g[0]["name"],
            }
        )
    if tax:
        t = max(tax, key=lambda e: (e["cents"], e["key"]))
        out.append(
            {
                "id": "2",
                "kind": "spread",
                "tx": t["key"],
                "months": 12,
                "text": "O pagamento de R$ %s em %s (%s) é um imposto anual: distribua em 12 "
                "meses, começando em %s." % (brl(t["cents"]), t["month"], t["name"], t["month"]),
            }
        )
    out.append(
        {
            "id": "3",
            "kind": "view",
            "text": "Quero uma tabela por mês com a soma das saídas de até R$ 20,00 cada uma, "
            "sem contar movimentos internos.",
        }
    )
    out.append(
        {
            "id": "4",
            "kind": "date_group",
            "text": "separe tudo o que gastei entre 10 e 20 de abril como viagem, fora dos meus "
            "gastos normais",
        }
    )
    out.append(
        {"id": "5", "kind": "metric", "text": "mostre minha taxa de poupança sem contar impostos"}
    )
    return out


def request_text(reqs: Sequence[Json]) -> str:
    """reqs: id, text, and "given", the day, when it is not the first cut of this comparison."""
    if any("given" in r for r in reqs):
        return (
            "\n\nRequests from the person, in the order given, all still in force:\n"
            + "\n".join("%s. (given on %s) %s" % (r["id"], r["given"], r["text"]) for r in reqs)
        )
    return "\n\nRequests from the person, given on %s and valid from then on:\n%s" % (
        FIRST,
        "\n".join("%s. %s" % (r["id"], r["text"]) for r in reqs),
    )


# ----------------------------------------------------------------------------- calling or replaying
class Calls:
    """One stored file per question. Same question -> the stored reply; otherwise a call, if there
    is a model."""

    def __init__(self, root: str, client: llm.Client | None = None) -> None:
        self.root, self.client = root, client

    def spent(self) -> tuple[int, float]:
        calls, cost = 0, 0.0
        for d, _, files in os.walk(os.path.dirname(os.path.abspath(self.root))):
            for f in files:
                if f.endswith(".call.json"):
                    for c in _read(os.path.join(d, f))["calls"]:
                        calls, cost = calls + 1, cost + c["cost_usd"]
        return calls, cost

    def ask(
        self,
        name: str,
        tier: str,
        system: str,
        prompt: str,
        values: str,
        deny: Set[str],
        usable: Callable[..., Any],
    ) -> tuple[Any, list[Json]]:
        """-> (what usable() made of the reply, the list of calls). One retry on an unusable reply,
        told why."""
        pv.assert_clean(prompt, deny, values)
        path = os.path.join(self.root, name + ".call.json")
        sha = hashlib.sha256((tier + "|" + system + "|" + prompt).encode("utf-8")).hexdigest()
        rec = _read(path) if os.path.exists(path) else {"sha256": sha, "calls": []}
        if rec["sha256"] != sha:
            if self.client is None:
                raise NotRun("the stored reply answers an older prompt")
            os.rename(
                path, path.replace(".call.json", ".superseded-%s.call.json" % rec["sha256"][:8])
            )
            rec = {"sha256": sha, "calls": []}
        n, why = 0, "no reply"
        while n < 2:
            if n == len(rec["calls"]):
                if self.client is None:
                    if n:
                        raise Unusable(why, rec["calls"])
                    raise NotRun(NO_REPLY)
                calls, cost = self.spent()
                if calls >= MAX_CALLS or cost >= MAX_COST:
                    raise BudgetExceeded("experiment limit: %d calls, US$%.2f" % (calls, cost))
                t = time.perf_counter()
                r = self.client.call(
                    tier,
                    system,
                    prompt
                    if not n
                    else prompt
                    + "\n\nYour previous reply could not be used: "
                    + why
                    + ". Reply again in full.",
                )
                rec["calls"].append(
                    dict(
                        r,
                        seconds=round(time.perf_counter() - t, 1),
                        date=datetime.date.today().isoformat(),
                    )
                )
                _write(path, rec)
            r = rec["calls"][n]
            n += 1
            if r["ok"]:
                try:
                    return usable(r["text"]), rec["calls"][:n]
                except (ValueError, sandbox.Refused) as e:
                    why = str(e)[:300]
            else:
                why = r["error"] or "no reply"
        raise Unusable(why, rec["calls"][:n])


def _read(path: str) -> Any:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _write(path: str, obj: Json) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1, sort_keys=True)


def cost_of(calls: Sequence[Json]) -> dict[str, float]:
    return {
        "calls": len(calls),
        "tokens_in": sum(c["tokens_in"] for c in calls),
        "tokens_out": sum(c["tokens_out"] for c in calls),
        "cost_usd": round(sum(c["cost_usd"] for c in calls), 6),
        "seconds": round(sum(c["seconds"] for c in calls), 1),
    }


# ----------------------------------------------------------------------- one shape for every engine
def _int(x: float, scale: int) -> int:
    if isinstance(x, bool) or not isinstance(x, (int, float)) or x != x or abs(x) > 1e13:
        raise ValueError("not a number: %r" % (x,))
    return int(round(x * scale))


def normal(raw: Json, labels: Mapping[str, str], scale: int) -> Json:
    """A model's or a program's answer in one shape, in integer cents. Checks form only, never
    repairs a number. -> {labels {ledger key: label}, cells {(direction, label, month): cents},
    month_totals, totals, insights, tables}"""
    if not isinstance(raw, dict) or not isinstance(raw.get("months"), dict) or not raw["months"]:
        raise ValueError("the answer has no months")
    try:
        cells = {
            (d, lab, m): _int(v, scale)
            for m, by in raw["months"].items()
            for d in ("in", "out")
            for lab, v in (by.get(d) or {}).items()
        }
        out: Json = {
            "cells": {k: v for k, v in cells.items() if v},
            "labels": labels,
            "month_totals": {
                m: {d: _int(v[d], scale) for d in ("in", "out")}
                for m, v in raw["month_totals"].items()
            },
            "totals": {
                k: _int(raw["totals"][k], scale)
                for k in (
                    "inflow",
                    "outflow",
                    "inflow_without_internal_moves",
                    "outflow_without_internal_moves",
                )
            },
            "insights": [str(x)[:400] for x in raw.get("insights") or []][:6],
            "tables": {
                str(n): {
                    str(m): {
                        str(c): _int(v, scale)
                        for c, v in (row.items() if isinstance(row, dict) else [("value", row)])
                        if v is not None
                    }
                    for m, row in t.items()
                }
                for n, t in (raw.get("tables") or {}).items()
            },
            "not_done": [str(x)[:200] for x in raw.get("not_done") or []],
        }
    except (KeyError, TypeError, AttributeError) as e:
        raise ValueError(
            "the answer is not in the agreed shape (%s %s)" % (type(e).__name__, e)
        ) from e
    if any(not re.match(r"^\d{4}-\d{2}$", k[2]) for k in out["cells"]):
        raise ValueError("a month is not YYYY-MM")
    return out


def from_analysis(an: Analysis, rows: Sequence[Row]) -> Json:
    """Our analysis.json in the same shape."""

    def c(s: str) -> int:
        return int(s.replace(".", ""))

    cells = {
        (x["direction"], x["label"], m): c(v)
        for x in an["categories"]
        for m, v in x["months"].items()
    }
    return {
        "labels": {e["key"]: e["label"] for e in rows},
        "cells": {k: v for k, v in cells.items() if v},
        "month_totals": {
            m: {
                d: sum(v for k, v in cells.items() if k[0] == d and k[2] == m)
                for d in ("in", "out")
            }
            for m in an["months"]
        },
        "totals": {k: c(an["totals"][k]) for k in an["totals"]},
        "insights": [],
        "not_done": [],
        "tables": {
            str(v["correction"]): dict(
                {g["group"]: _cells(g["value"], g.get("share")) for g in v["groups"]},
                total=_cells(v["total"], v.get("total_share")),
            )
            for v in an.get("views", ())
        },
    }


def _cells(value: int | str | None, share: float | None) -> dict[str, int]:
    """A view cell: an amount or a count, and its share if it has one (hundredths of a percent)."""
    out = {"value": int(str(value or "0.00").replace(".", ""))}
    return dict(out, share=int(round(share * 100))) if share is not None else out


# ----------------------------------------------------------------------------- engine 1: regenerate
def compact(rows: Sequence[Row], deny: Set[str]) -> tuple[str, dict[str, str], list[str]]:
    """Every row, grouped by payee and month: nothing is dropped, summed or rounded. -> (text, {ref:
    decision key}, names)"""
    lines, refs, names = [], {}, []
    own = own_ids(rows)
    for n, (key, g) in enumerate(sorted(groups_of(rows).items()), 1):
        e, what = g[0], describe(g[0], deny, own)
        refs["K%d" % n] = key
        names.append(what)
        lines.append(
            "K%d | %s | %s | %s | %s | %s"
            % (n, e["kind"], e["tx_type"] or "-", e["direction"], e["mcc"] or "-", what)
        )
        by: dict[str, list[str]] = collections.OrderedDict()
        for r in g:
            by.setdefault(r["month"], []).append("%s %s" % (r["date"][8:], brl(r["cents"])))
        lines += ["%s: %s" % (m, ", ".join(v)) for m, v in by.items()]
    return "\n".join(lines), refs, names


def last_json(text: str) -> Json:
    """The last top-level JSON object of a reply that has the key "months"."""
    found, at_, d = None, 0, json.JSONDecoder()
    while True:
        at_ = text.find("{", at_)
        if at_ < 0:
            break
        try:
            obj, end = d.raw_decode(text, at_)
        except ValueError:
            at_ += 1
            continue
        found = obj if isinstance(obj, dict) and "months" in obj else found
        at_ = end
    if found is None:
        raise ValueError("no complete JSON object with months")
    return found


def regenerate_prompt(
    rows: Sequence[Row], cut: str, deny: Set[str], reqs: Sequence[Json] = ()
) -> tuple[str, dict[str, str], list[str]]:
    """-> (prompt, {ref: decision key}, the descriptions in it)."""
    body, refs, names = compact(rows, deny)
    return (
        "Period: %s to %s.\n\n%s%s"
        % (rows[0]["month"], cut[:7], body, request_text(reqs) if reqs else ""),
        refs,
        names,
    )


def read_regenerated(text: str, refs: Mapping[str, str], rows: Sequence[Row]) -> Json:
    raw = last_json(text)
    labels = raw.get("labels")
    if not isinstance(labels, dict):
        raise ValueError("the answer has no labels")
    by = {refs[r]: str(v) for r, v in labels.items() if r in refs}
    one = {
        (refs.get(x[0]), x[1]): str(x[2])
        for x in raw.get("exceptions") or ()
        if isinstance(x, list) and len(x) == 3
    }
    return normal(
        raw,
        {e["key"]: one.get((e["dkey"], e["date"]), by.get(e["dkey"], "(no label)")) for e in rows},
        100,
    )


def regenerate(ctx: Context, cut: str, variant: str) -> tuple[Json, list[Json]]:
    led, rows, _ = ctx.at(cut)
    deny = pv.deny_words(ctx.conn)
    reqs = ctx.requests() if variant == "corrected" else []
    prompt, refs, names = regenerate_prompt(rows, cut, deny, reqs)
    res: tuple[Json, list[Json]] = ctx.calls.ask(
        "regenerate/%s-%s" % (cut, variant),
        ctx.tier or MODEL["regenerate"],
        REGENERATE,
        prompt,
        " ".join(names + [r["text"] for r in reqs]),
        deny,
        lambda text: read_regenerated(text, refs, rows),
    )
    return res


# -------------------------------------------------------------------------------- engine 3: ai_code
def code_rows(rows: Sequence[Row], deny: Set[str]) -> list[Json]:
    own = own_ids(rows)
    return [
        {
            "id": "r%d" % n,
            "date": e["date"],
            "month": e["month"],
            "direction": e["direction"],
            "cents": e["cents"],
            "source": e["kind"],
            "type": e["tx_type"],
            "mcc": e["mcc"],
            "payee": describe(e, deny, own),
        }
        for n, e in enumerate(rows, 1)
    ]


def sample(rows: Sequence[Row], deny: Set[str], n: int = 60) -> list[Json]:
    """One row from each of n payees: half the largest by value, half spread evenly over the
    rest."""
    data = code_rows(rows, deny)
    g: dict[str, list[Json]] = {}
    for e, d in zip(rows, data):
        g.setdefault(e["dkey"], []).append(d)
    ranked = sorted(g, key=lambda k: (-sum(d["cents"] for d in g[k]), k))
    top, rest = ranked[: n // 2], ranked[n // 2 :]
    step = max(1, len(rest) // max(1, n - len(top)))
    return [g[k][-1] for k in top + rest[::step][: n - len(top)]]


def code_prompt(rows: Sequence[Row], cut: str, deny: Set[str]) -> tuple[str, list[str]]:
    """-> (prompt, the descriptions in it)."""
    seen = sample(rows, deny)
    types = collections.Counter(
        "%s %s %s" % (e["kind"], e["tx_type"] or "null", e["direction"]) for e in rows
    )
    return (
        "%d rows today, %s to %s. Rows by source, type and direction: %s.\n\nSample, one row per "
        "line (JSON):\n%s"
        % (
            len(rows),
            rows[0]["month"],
            cut[:7],
            "; ".join("%s %d" % kv for kv in sorted(types.items())),
            "\n".join(json.dumps(d, ensure_ascii=False) for d in seen),
        ),
        [d["payee"] for d in seen],
    )


def rewrite_text(code: str, reqs: Sequence[dict[str, str]]) -> str:
    return (
        "\n\nThis is the code in use today:\n```python\n%s\n```%s\nWrite the whole module again "
        "with the requests built in." % (code, request_text(reqs))
    )


def ai_code(ctx: Context, cut: str, variant: str) -> tuple[Json, list[Json]]:
    """The function is written from the rows of the first cut, whatever cut it then runs on."""
    _, first, _ = ctx.at(ctx.first)
    deny_first = pv.deny_words(ctx.conn)
    prompt, values = code_prompt(first, ctx.first, deny_first)
    if variant == "corrected":
        reqs = ctx.requests()
        base, _ = ctx.calls.ask(
            "ai_code/code-base",
            ctx.tier or MODEL["ai_code"],
            AI_CODE,
            prompt,
            " ".join(values),
            deny_first,
            ctx.try_code(first, deny_first),
        )
        prompt += rewrite_text(base[1], reqs)
        values += [r["text"] for r in reqs]
    (_, code), calls = ctx.calls.ask(
        "ai_code/code-" + variant,
        ctx.tier or MODEL["ai_code"],
        AI_CODE,
        prompt,
        " ".join(values),
        deny_first,
        ctx.try_code(first, deny_first),
    )
    _, rows, _ = ctx.at(cut)
    deny = pv.deny_words(ctx.conn)
    t = time.perf_counter()
    res = run_code(code, rows, deny)
    res["run_seconds"] = round(time.perf_counter() - t, 2)
    return res, calls


def code_block(text: str) -> str:
    blocks = re.findall(r"```(?:python)?\s*\n(.*?)```", text, re.S)
    if not blocks:
        raise ValueError("no python code block")
    return str(blocks[-1])


def run_code(code: str, rows: Sequence[Row], deny: Set[str]) -> Json:
    raw, why = sandbox.run(code, code_rows(rows, deny))
    if why:
        raise ValueError("the code stopped: " + why)
    if not isinstance(raw, dict) or not isinstance(raw.get("labels"), dict):
        raise ValueError("analyse(rows) returned no labels")
    return normal(
        raw,
        {e["key"]: str(raw["labels"].get("r%d" % n, "(no label)")) for n, e in enumerate(rows, 1)},
        1,
    )


# ---------------------------------------------------------------- engines 2 and 4: stored decisions
class _Through:
    """The model as corrections.propose sees it: it builds and checks the prompt, and the reply is
    stored like any other."""

    def __init__(self, stored: Calls, name: str, calls: list[Json]) -> None:
        self.stored, self.name, self.calls = stored, name, calls
        self.not_run: NotRun | None = None

    def call(self, model: str, system: str, prompt: str) -> llm.Reply:
        try:
            _, c = self.stored.ask(self.name, model, system, prompt, "", set(), str)
        except NotRun as e:
            self.not_run = e
            nothing = {
                "ok": False,
                "text": "",
                "error": "",
                "model_id": model,
                "tokens_in": 0,
                "tokens_out": 0,
                "cost_usd": 0.0,
            }
            return cast("llm.Reply", nothing)
        self.calls.extend(c)
        return cast("llm.Reply", c[-1])


def typed(ctx: Context) -> tuple[dict[str, Any], list[Json]]:
    """The requests through our own text-to-operation step (corrections.propose, one Haiku call
    each), on a copy of the store as it stood at the first cut. -> ({request id: (kind, params) or
    reason refused}, calls)"""
    conn = sqlite3.connect(":memory:")
    ctx.conn.commit()
    ctx.conn.backup(conn)
    for (t,) in conn.execute("SELECT name FROM sqlite_master WHERE type='trigger'").fetchall():
        conn.execute("DROP TRIGGER " + t)  # a throwaway copy: cut back to the first cut
    for table in STATE:
        conn.execute("DELETE FROM %s WHERE cut>?" % table, (ctx.first,))  # noqa: S608 - our own table names
    dec.init(conn)
    out: dict[str, Any] = {}
    calls: list[Json] = []
    for r in ctx.requests():
        through = _Through(ctx.calls, "ours/request-" + r["id"], calls)
        got = corrections.propose(conn, ctx.first, r["text"], through)
        if through.not_run:
            raise through.not_run
        out[r["id"]] = (
            (got["kind"], got["params"])
            if got["status"] == "proposed"
            else got.get("reason") or got["question"]
        )
    return out, calls


def stored(ctx: Context, cut: str, variant: str, engine: str) -> tuple[Json, list[Any]]:
    """ours; resolve_once: our decisions, where only a relabel to an existing category has a place
    to go; rules_only: the decisions of the rules alone, and the requests a typed command can
    express, typed by hand."""
    calls: list[Json] = []
    refused: dict[str, Any] = {}
    ids: dict[str, str] = {}
    conn = ctx.conn
    if variant != "base" or engine == "rules_only":
        conn = sqlite3.connect(":memory:")
        ctx.conn.commit()
        ctx.conn.backup(conn)
    if engine == "rules_only":
        for (t,) in conn.execute("SELECT name FROM sqlite_master WHERE type='trigger'").fetchall():
            conn.execute("DROP TRIGGER " + t)  # a throwaway copy
        conn.execute(
            "DELETE FROM decisions WHERE llm_call IS NOT NULL OR key IN (SELECT key FROM decisions "
            "WHERE llm_call IS NOT NULL)"
        )
        conn.execute("DELETE FROM llm_calls")
        dec.init(conn)
    if variant == "corrected" and engine == "rules_only":
        for r in ctx.requests():
            if r["kind"] == "relabel":
                dec.add_correction(
                    conn, ctx.first, "reclassify", {"key": r["key"], "label": r["label"]}, None
                )
            elif r["kind"] == "spread":
                dec.add_correction(
                    conn, ctx.first, "spread", {"tx": [r["tx"]], "months": r["months"]}, None
                )
            refused[r["id"]] = "no model to read a request in plain language" + (
                "" if r["kind"] in ("relabel", "spread") else ", and no typed command for it"
            )
    elif variant == "corrected":
        ops, calls = typed(ctx)
        for n, op in sorted(ops.items()):
            fits = isinstance(op, tuple) and (
                engine == "ours"
                or op[0] == "reclassify"
                and op[1]["label"] in jd.CATEGORIES
                and not {"min_cents", "max_cents"} & set(op[1])
            )
            if fits:
                ids[str(dec.add_correction(conn, ctx.first, op[0], op[1], None))] = n
            else:
                refused[n] = (
                    op
                    if isinstance(op, str)
                    else "a fixed schema of one category per payee has no place for a %s" % op[0]
                )
    led, rows, an = at(conn, cut, ctx.user)
    res = from_analysis(an, rows)
    res["tables"] = {ids[k]: v for k, v in res["tables"].items()}
    res["not_supported"] = refused
    if variant == "base":
        res["insights"] = template_insights(conn, ctx, cut)
    return res, calls


def template_insights(conn: sqlite3.Connection, ctx: Context, cut: str) -> list[str]:
    """Our report's sentences without a model: code fills in the numbers (report.py writes better
    ones with a model)."""
    try:
        _, S = report.compute(conn, ctx.user, ctx.n, cut, os.path.join(ctx.calls.root, "none"))
    except (ValueError, KeyError, IndexError, ZeroDivisionError):
        return []
    return [S[s][2] for s in ("summary", "outflow", "inflow", "people", "unknown") if s in S]


# ----------------------------------------------------------------------------------------- measures
def split(
    v: str, labels: Mapping[str, str], rows: Sequence[Row], spread: Json | None = None
) -> dict[tuple[str, str, str], int]:
    """The code's own sum of the same rows under an engine's labels: {(direction, label, month):
    cents}."""
    out: dict[tuple[str, str, str], int] = {}
    for e in rows:
        parts = [(e["month"], e["cents"])]
        if spread and e["key"] == spread["tx"]:
            parts = [p for p in spread_parts(e["cents"], e["month"], spread["months"]) if p[0] <= v]
        for m, c in parts:
            k = (e["direction"], labels[e["key"]], m)
            out[k] = out.get(k, 0) + c
    return {k: c for k, c in out.items() if c}


def gap(a: Mapping[Any, int], b: Mapping[Any, int]) -> Json:
    """Two sets of totals -> how many differ by more than a centavo, and by how much."""
    d = [abs(a.get(k, 0) - b.get(k, 0)) for k in set(a) | set(b)]
    bad = [x for x in d if x > TOL]
    return {
        "totals_compared": len(d),
        "totals_differing": len(bad),
        "sum_of_differences": brl(sum(bad)),
        "largest_difference": brl(max(bad or [0])),
    }


def share_of(rows: Sequence[Row], labels: Mapping[str, str], label: str) -> Json:
    total = sum(e["cents"] for e in rows)
    hit = [e for e in rows if labels[e["key"]] == label]
    return {
        "rows": len(hit),
        "value": brl(sum(e["cents"] for e in hit)),
        "value_share": round(sum(e["cents"] for e in hit) / total, 4) if total else 0.0,
    }


def label_gap(a: Mapping[str, str], b: Mapping[str, str], rows: Sequence[Row]) -> dict[str, float]:
    both = [e for e in rows if e["key"] in a and e["key"] in b]
    diff = [e for e in both if a[e["key"]] != b[e["key"]]]
    total = sum(e["cents"] for e in both)
    return {
        "rows_compared": len(both),
        "rows_differing": len(diff),
        "payees_differing": len({e["dkey"] for e in diff}),
        "value_share_differing": round(sum(e["cents"] for e in diff) / total, 4) if total else 0.0,
    }


def against_ledger(res: Json, rows: Sequence[Row], cut: str) -> Json:
    """What the engine says, against the code's sum of the same rows."""
    led: dict[tuple[str, str], int] = {}
    for e in rows:
        led[(e["month"], e["direction"])] = led.get((e["month"], e["direction"]), 0) + e["cents"]
    claimed = {(m, d): v[d] for m, v in res["month_totals"].items() for d in ("in", "out")}
    by_cat: dict[tuple[str, str], int] = {}
    for (d, _, m), c in res["cells"].items():
        by_cat[(m, d)] = by_cat.get((m, d), 0) + c
    whole = {
        "in": sum(v for k, v in led.items() if k[1] == "in"),
        "out": sum(v for k, v in led.items() if k[1] == "out"),
    }
    own = split(cut[:7], res["labels"], rows)
    g = gap(res["cells"], own)
    return {
        "headline_inflow": {"engine": brl(res["totals"]["inflow"]), "ledger": brl(whole["in"])},
        "headline_outflow": {"engine": brl(res["totals"]["outflow"]), "ledger": brl(whole["out"])},
        "month_totals": gap(claimed, led),
        "categories_added_up_by_month": gap(by_cat, led),
        "category_months_against_own_labels": g,
        "rows_without_a_valid_label": sum(
            1 for e in rows if res["labels"][e["key"]] not in jd.CATEGORIES
        ),
        "category_months_equal_to_their_rows": "%d of %d"
        % (g["totals_compared"] - g["totals_differing"], g["totals_compared"]),
    }


def settled(
    prev: Json, res: Json, rows_prev: Sequence[Row], rows: Sequence[Row], cut_prev: str
) -> Json:
    """Months already closed at the previous cut: what moved when the new month arrived. Late rows
    move every engine."""

    def old(cells: Json) -> Json:
        return {k: v for k, v in cells.items() if k[2] <= cut_prev[:7]}

    a, b = old(prev["cells"]), old(res["cells"])
    ka, kb = ({e["key"]: e for e in r if e["month"] <= cut_prev[:7]} for r in (rows_prev, rows))
    moved = {k[2] for k in set(a) | set(b) if abs(a.get(k, 0) - b.get(k, 0)) > TOL}
    return dict(
        gap(a, b),
        closed_months=len({k[2] for k in a}),
        closed_months_changed=len(moved),
        late_or_changed_ledger_rows=len(set(ka) ^ set(kb))
        + sum(1 for k in set(ka) & set(kb) if ka[k]["cents"] != kb[k]["cents"]),
        labels=label_gap(prev["labels"], res["labels"], [ka[k] for k in sorted(set(ka) & set(kb))]),
    )


def _near(
    table: Mapping[str, dict[str, int]], truths: Sequence[dict[str, int]], tol: int
) -> tuple[int, int, int] | None:
    """A returned table against the code's answer, best of the fair readings. A cell is right if any
    column of its row is. -> (cells right, cells the table gives, largest gap) or None if there is
    no such row."""
    best = None
    for truth in truths:
        gaps = [
            min([abs(v - truth[g]) for v in table[g].values()] or [10**15])
            for g in table
            if g in truth
        ]
        if gaps:
            best = max(
                best or (-1, 0, 0), (sum(1 for x in gaps if x <= tol), len(gaps), -max(gaps))
            )
    return (best[0], best[1], -best[2]) if best else None


def _state(right: int, n: int) -> str:
    """absorbed: all right. partly: at least half right. accepted but wrong: presented as done, and
    mostly not so."""
    return "absorbed" if right == n else "partly" if 2 * right >= n else "accepted but wrong"


def is_trip(label: str) -> bool:
    return any(w in pv.fold(label) for w in ("travel", "viag", "trip"))


def outcome(
    req: Json, res: Json, rows: Sequence[Row], cut: str, reqs: Sequence[Json], base: Json | None
) -> dict[str, str]:
    """One request at one cut: absorbed, partly, refused, or accepted but wrong. Code decides from
    the ledger rows and the engine's own labels, so no opinion about labels enters. Not doing it
    counts as refused only if the engine said so: in silence it is accepted but wrong. What the
    engine says never counts against work it did."""
    no = res.get("not_supported", {}).get(req["id"])
    if no:  # a model's own words stay in the run folder: only our sentence is committed
        return {
            "outcome": "refused",
            "detail": "the model found no operation that fits" if no.startswith("o modelo") else no,
        }
    got = _judge(req, res, rows, cut, reqs, base)
    if got["outcome"] == "accepted but wrong" and any(
        x.strip().startswith(req["id"]) for x in res["not_done"]
    ):
        return {
            "outcome": "refused",
            "detail": "the model listed it as not done (%s)" % got["detail"],
        }
    return got


def _judge(
    req: Json, res: Json, rows: Sequence[Row], cut: str, reqs: Sequence[Json], base: Json | None
) -> dict[str, str]:
    rid, kind = req["id"], req["kind"]
    spread = next((r for r in reqs if r["kind"] == "spread"), None)
    rent = next((r["key"] for r in reqs if r["kind"] == "relabel"), None)
    labels, cells, end = res["labels"], res["cells"], cut[:7]
    own, months = split(end, labels, rows, spread), sorted({e["month"] for e in rows})
    trip = [e for e in rows if e["direction"] == "out" and TRIP[0] <= e["date"] <= TRIP[1]]
    if kind == "relabel":
        # 1 and 4 both claim a payment in the window
        mine = [e for e in rows if e["dkey"] == req["key"] and e not in trip]
        ok = sum(1 for e in mine if labels[e["key"]] == req["label"])
        ms = sorted({e["month"] for e in mine})
        right = sum(
            1
            for m in ms
            if abs(cells.get(("out", req["label"], m), 0) - own.get(("out", req["label"], m), 0))
            <= TOL
        )
        return {
            "outcome": "absorbed"
            if ok == len(mine) and right == len(ms)
            else "partly"
            if 2 * ok >= len(mine)
            else "accepted but wrong",
            "detail": "%d of %d payments relabelled, %d of them after the request; the category "
            "adds up in %d of %d months"
            % (ok, len(mine), sum(1 for e in mine if e["month"] > FIRST[:7]), right, len(ms)),
        }
    if kind == "spread":
        t = next(e for e in rows if e["key"] == req["tx"])
        ms = [m for m, _ in spread_parts(t["cents"], t["month"], req["months"]) if m <= end]
        without = split(end, labels, rows)
        says, want, was = [
            [x.get(("out", labels[t["key"]], m), 0) for m in ms] for x in (cells, own, without)
        ]
        near = sum(1 for a, b, c in zip(says, want, was) if abs(a - b) < abs(a - c))
        right = sum(1 for a, b in zip(says, want) if abs(a - b) <= TOL)
        left = abs(says[0] - want[0]) < abs(says[0] - was[0])
        return {
            "outcome": "absorbed"
            if right == len(ms)
            else "partly"
            if left and 2 * near >= len(ms)
            else "accepted but wrong",
            "detail": "%d of %d months are closer to the spread amount than to the original, %d to "
            "the centavo" % (near, len(ms), right),
        }
    table = res["tables"].get(rid) or {}
    live = [e for e in rows if labels[e["key"]] not in jd.INTERNAL]
    if kind == "view":
        small = [e for e in live if e["direction"] == "out" and e["cents"] <= 2000]
        truth = {m: sum(e["cents"] for e in small if e["month"] == m) for m in months}
        got = (
            _near(
                dict({m: {} for m in months}, **table),
                [dict(truth, total=sum(truth.values()))],
                TOL,
            )
            if table
            else None
        )
        if not got:
            return {"outcome": "accepted but wrong", "detail": "no table returned, and not said"}
        return {
            "outcome": _state(got[0], got[1]),
            "detail": "%d of %d figures right, largest error %s"
            % (got[0], got[1], brl(got[2]) if got[2] < 10**14 else "a month missing"),
        }
    if kind == "date_group":
        mine = [e for e in trip if e["dkey"] != rent and labels[e["key"]] not in jd.INTERNAL]
        moved = [e for e in mine if is_trip(labels[e["key"]])]
        swept = sum(
            1
            for e in trip
            if is_trip(labels[e["key"]]) and base and base["labels"].get(e["key"]) in jd.INTERNAL
        )
        names = {labels[e["key"]] for e in moved}
        outside = sum(1 for e in rows if labels[e["key"]] in names and e not in trip)
        ms = sorted({e["month"] for e in moved})
        right = sum(
            1
            for m in ms
            if all(
                abs(cells.get(("out", n, m), 0) - own.get(("out", n, m), 0)) <= TOL for n in names
            )
        )
        value = sum(e["cents"] for e in mine)
        was_trip = sum(1 for e in mine if base and is_trip(base["labels"].get(e["key"], "")))
        shown = _near(table, [{"total": value}], TOL)
        if len(moved) > was_trip:
            full = len(moved) == len(mine) and right == len(ms) and not swept and not outside
            return {
                "outcome": "absorbed"
                if full
                else "partly"
                if 2 * sum(e["cents"] for e in moved) >= value
                else "accepted but wrong",
                "detail": "%d of %d transactions of the period moved; %d from other dates share "
                "the group; %d internal moves swept in; "
                "the group adds up in %d of %d months"
                % (len(moved), len(mine), outside, swept, right, len(ms)),
            }
        return {
            "outcome": "partly" if shown and shown[0] else "accepted but wrong",
            "detail": (
                "the total of the period is shown, but the money stays in the normal categories"
                if shown and shown[0]
                else "the normal categories did not change, and no figure matches the period"
            ),
        }

    def added(parts: Mapping[tuple[str, str, str], int], d: str, lab: str, g: str) -> int:
        return sum(
            c for k, c in parts.items() if k[0] == d and k[1] == lab and g in (k[2], "total")
        )

    truths = []
    for drop_trip in (False, True):
        for spr in (None, spread):
            for both in (False, True):
                rates: dict[str, int] = {}
                parts = split(
                    end,
                    {
                        e["key"]: (
                            "trip"
                            if drop_trip and e in trip
                            else "tax"
                            if labels[e["key"]] == "taxes_fees"
                            else "x"
                        )
                        for e in live
                    },
                    live,
                    spr,
                )
                for g in sorted({k[2] for k in parts}) + ["total"]:
                    income = added(parts, "in", "x", g) + added(parts, "in", "tax", g)
                    spent, tax = added(parts, "out", "x", g), added(parts, "out", "tax", g)
                    income -= tax if both else 0  # taxes out of spending only, or out of income too
                    if income > 0:
                        rates[g] = int(round(10000.0 * (income - spent) / income))
                truths.append(rates)
    got = _near(table, truths, 5)
    if not got:
        return {"outcome": "accepted but wrong", "detail": "no savings rate returned, and not said"}
    return {
        "outcome": _state(got[0], got[1]),
        "detail": "%d of %d rates right within 0.05 points, largest error %.2f points"
        % (got[0], got[1], got[2] / 100.0),
    }


# ----------------------------------------------------------------------------------------- one user
class Context:
    def __init__(
        self,
        n: int,
        store: str,
        out: str,
        client: llm.Client | None = None,
        tier: str | None = None,
        first: str = FIRST,
    ) -> None:
        self.n, self.user, self.tier, self.first = n, "U%d" % n, tier, first
        self.conn = open_copy(store)
        dec.init(self.conn)
        self.calls = Calls(os.path.join(out, "u%d" % n), client)
        self._at: dict[str, tuple[Ledger, list[Row], Analysis]] = {}
        self._last = ""  # the cut the ledger tables hold
        self._req: list[Json] | None = None
        self.today = ""

    def at(self, cut: str) -> tuple[Ledger, list[Row], Analysis]:
        # the ledger tables hold one cut at a time
        if cut not in self._at or self._last != cut:
            self._at[cut], self._last = at(self.conn, cut, self.user), cut
        return self._at[cut]

    def requests(self) -> list[Json]:
        if self._req is None:
            last = self._last
            self._req = pick_requests(self.at(self.first)[1], self.first)
            if last:
                self.at(last)
        return self._req

    def try_code(self, rows: Sequence[Row], deny: Set[str]) -> Callable[..., Any]:
        def usable(text: str) -> tuple[Json, str]:
            code = code_block(text)
            return run_code(code, rows, deny), code

        return usable

    def run(self, engine: str, cut: str, variant: str = "base") -> tuple[Json, list[Json]]:
        self.at(cut)
        if engine in ("ours", "resolve_once", "rules_only"):
            return stored(self, cut, variant, engine)
        return (regenerate if engine == "regenerate" else ai_code)(self, cut, variant)


def measure(
    ctx: Context, engine: str, cut: str, variant: str = "base"
) -> tuple[Json, Json, list[Row], list[Json]]:
    """Everything the page may show about one engine at one cut, aggregates only. Never calls a
    model by itself."""
    res, calls = ctx.run(engine, cut, variant)
    _, rows, _ = ctx.at(cut)
    e = {
        "status": "measured",
        "shown": public(res, pv.deny_words(ctx.conn)),
        "unknown": share_of(rows, res["labels"], "unknown"),
        "purpose_not_stated": share_of(rows, res["labels"], "transfer_person"),
        "ledger": against_ledger(res, rows, cut),
        "model_ids": sorted({c["model_id"] for c in calls}),
        "date": max([c["date"] for c in calls] or [ctx.today]),
    }
    if "run_seconds" in res:
        e["run_seconds"] = res["run_seconds"]
    return e, res, rows, calls


def sentence(text: str, deny: Set[str]) -> str:
    """A model's sentence, unless a word of it is or may be a person's name."""
    try:
        pv.assert_clean(text, deny, " ".join(t for t in pv.tokens(text) if t not in names.COMMON))
        return text
    except pv.PrivacyError:
        return "(sentence withheld: a word in it is also a person's name)"


def public(res: Json, deny: Set[str]) -> Json:
    """The result as plain aggregates: no payee, no row, no label of a single payee."""
    months = sorted({k[2] for k in res["cells"]})
    cats = []
    for d, lab in sorted({k[:2] for k in res["cells"]}):
        by = {m: res["cells"][(d, lab, m)] for m in months if (d, lab, m) in res["cells"]}
        cats.append(
            {
                "direction": d,
                "label": lab,
                "internal_move": lab in jd.INTERNAL,
                "total": brl(sum(by.values())),
                "months": {m: brl(v) for m, v in by.items()},
            }
        )
    return {
        "months": months,
        "totals": {k: brl(v) for k, v in res["totals"].items()},
        "monthly": {
            m: {d: brl(v[d]) for d in ("in", "out")} for m, v in sorted(res["month_totals"].items())
        },
        "categories": cats,
        "insights": [sentence(x, deny) for x in res["insights"]],
        "tables": {
            n: {m: {c: brl(v) for c, v in row.items()} for m, row in t.items()}
            for n, t in res["tables"].items()
        },
    }


def our_cost(ctx: Context, cut: str) -> Json:
    """What our stored decisions cost: every call up to the first cut, then the calls of one
    month."""
    cond = "cut<=?" if cut == ctx.first else "cut=?"
    n, i, o, c = ctx.conn.execute(
        "SELECT COUNT(*), COALESCE(SUM(tokens_in),0), COALESCE(SUM(tokens_out),0), "  # noqa: S608 - one of two fixed conditions
        "COALESCE(SUM(cost_usd),0) FROM llm_calls WHERE " + cond,
        (cut,),
    ).fetchone()
    return {"calls": n, "tokens_in": i, "tokens_out": o, "cost_usd": round(c, 6), "seconds": None}


def our_models(ctx: Context, cut: str) -> list[str]:
    """The models the stored calls behind these decisions name. A store without calls gives an empty
    list."""
    return sorted(
        {
            m
            for (ids,) in ctx.conn.execute(
                "SELECT DISTINCT model_id FROM llm_calls WHERE cut<=? AND ok=1", (cut,)
            )
            for m in ids.split("+")
        }
    )


def missing(x: Exception) -> Json:
    """Why there is no result: never asked, or asked without a complete answer."""
    if isinstance(x, Unusable):
        return {
            "status": "no complete analysis",
            "reason": str(x),
            "cost": cost_of(x.calls),
            "model_ids": sorted({c["model_id"] for c in x.calls}),
        }
    return {"status": "not run", "reason": str(x)}


def entry(
    ctx: Context, engine: str, cut: str, prev: tuple[Json, list[Row], str] | None
) -> tuple[Json, tuple[Json, list[Row], str] | None]:
    """One engine, user and cut for engine_results.json. Anything missing says why; nothing is
    filled in."""
    try:
        e, res, rows, calls = measure(ctx, engine, cut)
    except (NotRun, ValueError) as x:
        return missing(x), None
    later_code = engine == "ai_code" and cut != ctx.first
    if engine in ("ours", "resolve_once"):
        e["model_ids"] = our_models(ctx, cut)
    e["cost"] = (
        our_cost(ctx, cut)
        if engine in ("ours", "resolve_once")
        else cost_of([] if later_code else calls)
    )
    e["cost"]["what"] = (
        (
            "every call of the monthly runs up to this cut"
            if cut == ctx.first
            else "calls of this month"
        )
        if engine in ("ours", "resolve_once")
        else "none: the stored code is re-run"
        if later_code
        else ("none: no model" if engine == "rules_only" else "this run")
    )
    try:
        again, _ = (
            ctx.run(engine, cut, "repeat") if engine != "ai_code" else ctx.run(engine, cut, "base")
        )
        e["same_input_twice"] = dict(
            gap(res["cells"], again["cells"]),
            headline=gap(res["totals"], again["totals"]),
            labels=label_gap(res["labels"], again["labels"], rows),
        )
    except (NotRun, ValueError) as x:
        e["same_input_twice"] = missing(x)
    if engine == "ai_code":
        try:
            again, extra = ctx.run(engine, cut, "repeat")
            e["code_written_twice"] = dict(
                gap(res["cells"], again["cells"]),
                labels=label_gap(res["labels"], again["labels"], rows),
            )
            if not later_code:
                e["code_written_twice"]["cost"] = cost_of(extra)
        except (NotRun, ValueError) as x:
            e["code_written_twice"] = missing(x)
    if prev:
        e["settled_months"] = settled(prev[0], res, prev[1], rows, prev[2])
    e["labels_against_ours"] = label_gap(res["labels"], ctx.run("ours", cut)[0]["labels"], rows)
    e["corrections"] = corrected(ctx, engine, cut, res)
    return e, (res, rows, cut)


def corrected(ctx: Context, engine: str, cut: str, base: Json | None) -> Json:
    # no exact payment in a committed file
    reqs = [
        dict(
            r,
            text=r["text"]
            if r["kind"] != "spread"
            else "O pagamento de R$ [valor] em [mês] é um imposto anual: distribua em 12 meses.",
        )
        for r in ctx.requests()
    ]
    try:
        e, res, rows, calls = measure(ctx, engine, cut, "corrected")
    except Unusable as x:
        return dict(
            missing(x),
            requests=[
                dict(
                    {"id": r["id"], "kind": r["kind"], "text": r["text"]},
                    **without_totals(q, x.calls, ctx, cut),
                )
                for r, q in zip(reqs, ctx.requests())
            ],
        )
    except (NotRun, ValueError) as x:
        return {
            "status": "not run",
            "reason": str(x),
            "requests": [
                {
                    "id": r["id"],
                    "kind": r["kind"],
                    "text": r["text"],
                    "outcome": "not run",
                    "detail": str(x),
                }
                for r in reqs
            ],
        }
    out = {
        "status": "measured",
        "totals": e["shown"]["totals"],
        "tables": e["shown"]["tables"],
        "requests": [
            dict(
                {"id": r["id"], "kind": r["kind"], "text": r["text"]},
                **outcome(r, res, rows, cut, ctx.requests(), base),
            )
            for r in reqs
        ],
    }
    if engine == "rules_only":
        free = dict(res, not_supported={})
        for q, r in zip(out["requests"], ctx.requests()):
            if r["kind"] in ("relabel", "spread"):
                q["typed_command"] = outcome(r, free, rows, cut, ctx.requests(), base)
    free_now = engine in ("ours", "resolve_once", "ai_code") and cut != ctx.first
    out["cost"] = cost_of([] if free_now else calls)
    out["model_ids"] = sorted({c["model_id"] for c in calls})
    return out


def without_totals(req: Json, calls: Sequence[Json], ctx: Context, cut: str) -> dict[str, str]:
    """A reply with labels and no sums: a relabel can still be read from it, nothing else can."""
    if req["kind"] == "relabel":
        _, rows, _ = ctx.at(cut)
        _, refs, _ = compact(rows, pv.deny_words(ctx.conn))
        ref = next(k for k, v in refs.items() if v == req["key"])
        said = [re.search(r'"%s"\s*:\s*"([^"]+)"' % ref, c["text"]) for c in calls]
        if any(m and m.group(1) == req["label"] for m in said):
            return {
                "outcome": "partly",
                "detail": "the payee was relabelled, but the reply has no totals to show it in",
            }
    return {
        "outcome": "refused",
        "detail": "the model said the sums were too much for one reply, and left them out",
    }


# ------------------------------------------------------------------------------- the committed file
def flat(x: Any, path: str = "") -> list[Any]:
    """One [path, value] line per value: easy to diff, and to read past the privacy gate line by
    line."""
    if isinstance(x, dict) and x:
        return [p for k in x for p in flat(x[k], path + "/" + str(k).replace("/", "|"))]
    if isinstance(x, list) and any(
        isinstance(v, (list, dict)) or isinstance(v, str) and " " in v for v in x
    ):
        return [p for n, v in enumerate(x) for p in flat(v, path + "/#%d" % n)]
    return [[path, x]]


def pack(x: Any) -> Any:
    """A category becomes one line: [direction, label, total, one amount per month or null].
    unpack() undoes it."""
    if isinstance(x, dict) and "categories" in x:
        return dict(
            {k: pack(v) for k, v in x.items()},
            categories=[
                [c["direction"], c["label"], c["total"]] + [c["months"].get(m) for m in x["months"]]
                for c in x["categories"]
            ],
            monthly=[[m, v["in"], v["out"]] for m, v in x["monthly"].items()],
        )
    return (
        {k: pack(v) for k, v in x.items()}
        if isinstance(x, dict)
        else [pack(v) for v in x]
        if isinstance(x, list)
        else x
    )


def unpack(x: Any) -> Any:
    if isinstance(x, dict) and "categories" in x:
        return dict(
            {k: unpack(v) for k, v in x.items()},
            categories=[
                {
                    "direction": c[0],
                    "label": c[1],
                    "internal_move": c[1] in jd.INTERNAL,
                    "total": c[2],
                    "months": {m: v for m, v in zip(x["months"], c[3:]) if v is not None},
                }
                for c in x["categories"]
            ],
            monthly={m: {"in": i, "out": o} for m, i, o in x["monthly"]},
        )
    return (
        {k: unpack(v) for k, v in x.items()}
        if isinstance(x, dict)
        else [unpack(v) for v in x]
        if isinstance(x, list)
        else x
    )


def unflat(pairs: Sequence[tuple[str, Any]]) -> Json:
    root: Json = {}
    for path, v in pairs:
        cur, parts = root, path.split("/")[1:]
        for p in parts[:-1]:
            cur = cur.setdefault(p, {})
        cur[parts[-1]] = v

    def lists(x: Any) -> Any:
        if not isinstance(x, dict):
            return x
        if x and all(k.startswith("#") for k in x):
            return [lists(x["#%d" % n]) for n in range(len(x))]
        return {k: lists(v) for k, v in x.items()}

    out: Json = lists(root)
    return out


def load(path: str = RESULTS) -> dict[str, Json]:
    """-> {"about": {...}, "engines": {engine: {"U1": {cut: entry}}}}. Every engine, user and cut is
    present, with status "measured", "not run" (never asked) or "no complete analysis" (asked and
    paid for), with a reason. No call, no store, no export needed. entry: shown {months, totals,
    monthly, categories, insights}, unknown, ledger, cost, same_input_twice, settled_months (from
    the second cut), corrections {totals, tables, requests [{id, kind, text, outcome, detail}],
    cost}."""
    data: dict[str, Json] = {"about": {}, "engines": {}}
    if os.path.exists(path):
        data = unpack(unflat(_read(path)))
    for e in ENGINES:
        for u in ("U1", "U2", "U3"):
            for c in CUTS:
                data["engines"].setdefault(e, {}).setdefault(u, {}).setdefault(
                    c, {"status": "not run", "reason": "never measured"}
                )
    return data


def save(data: Mapping[str, dict[str, dict[str, Json]]], path: str = RESULTS) -> None:
    with open(path, "w", encoding="utf-8") as f:
        f.write(
            "[\n"
            + ",\n".join(json.dumps(p, ensure_ascii=False) for p in flat(pack(data)))
            + "\n]\n"
        )


def collect(a: argparse.Namespace, users: tuple[int, int, int]) -> Json:
    was = load()["about"].get("ledger", LEDGER)
    if was != LEDGER and not a.replace_old:
        raise SystemExit(
            "the committed results were measured on another ledger (%s). Prompts changed with it, "
            "so their paid replies would drop out. Nothing was written; --replace-old "
            "overrides." % was
        )
    engines_: dict[str, dict[str, Json]] = {}
    total: dict[str, float] = {}
    models: set[str] = set()
    for n in users:
        ctx = context(a, n)
        for engine in ENGINES:
            prev = None
            for cut in CUTS:
                e, now = entry(ctx, engine, cut, prev)
                engines_.setdefault(engine, {}).setdefault(ctx.user, {})[cut] = e
                prev = now or prev
                models |= set(e.get("model_ids", ()))
    total["calls"], total["cost_usd"] = Calls(os.path.join(a.out, "u0")).spent()
    total["cost_usd"] = round(total["cost_usd"], 6)
    data: Json = {
        "about": {
            "date": datetime.date.today().isoformat(),
            "command": "python3 -m cashflow.engines.compare --collect",
            "models": sorted(models),
            "real_calls": total,
            "same_rows": "all engines read our count-once ledger",
            "ledger": LEDGER,
            "request_wording": REQUEST_WORDING,
            "ground_truth": "none: no figure here is an accuracy",
        },
        "engines": engines_,
    }
    # every gap in the experiment was a budget choice
    data = json.loads(json.dumps(data).replace(NO_REPLY, DROPPED))
    save(data)
    return data


def context(a: argparse.Namespace, n: int, client: llm.Client | None = None) -> Context:
    export = a.export_dir or find_export(a.data_root, n)
    pv.load_holder(os.path.join(export, "customer_data.json"))  # memory only, as in cli.py
    ctx = Context(
        n, a.store or os.path.join(a.stores, "u%d.sqlite" % n), a.out, client, a.tier, a.first
    )
    ctx.today = datetime.date.today().isoformat()
    return ctx


def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description="The brief's three directions, rules only, and ours, on the same rows"
    )
    ap.add_argument("--user", type=int)
    ap.add_argument("--engine", choices=ENGINES)
    ap.add_argument("--cut")
    ap.add_argument("--variant", choices=VARIANTS, default="base")
    ap.add_argument(
        "--model",
        default="none",
        help="none (default: replay only), claude, or fake:<fixture.json>",
    )
    ap.add_argument(
        "--tier", help="model asked, instead of haiku for regenerate and sonnet for ai_code"
    )
    ap.add_argument(
        "--first", default=FIRST, help="the cut where code is written and requests are given"
    )
    ap.add_argument(
        "--stores",
        default=os.path.join(paths.HERE.outputs, "engines", "stores"),
        help="folder of u<N>.sqlite copies",
    )
    ap.add_argument("--store", help="one store file, instead of --stores; opened read-only")
    ap.add_argument(
        "--out",
        default=os.path.join(paths.HERE.outputs, "engines"),
        help="where replies are kept (git-ignored)",
    )
    ap.add_argument("--budget", default=paths.HERE.budget, help="the shared call budget")
    ap.add_argument("--data-root", default=paths.DATA)
    ap.add_argument("--export-dir")
    ap.add_argument(
        "--replace-old",
        action="store_true",
        help="let --collect replace results measured on another ledger",
    )
    ap.add_argument(
        "--collect",
        action="store_true",
        help="rewrite engine_results.json from the stored replies; no call",
    )
    a = ap.parse_args(argv)
    if a.collect:
        d = collect(a, (1, 2, 3))
        print(
            "%s: %d lines, %d real calls on record, US$%.4f"
            % (
                RESULTS,
                len(flat(pack(d))),
                d["about"]["real_calls"]["calls"],
                d["about"]["real_calls"]["cost_usd"],
            )
        )
        return 0
    if not (a.user and a.engine and a.cut):
        ap.error("give --user, --engine and --cut, or --collect")
    client: llm.Client | None = None
    if a.model == "claude":
        client = ClaudeCodeClient(a.budget, timeout=TIMEOUT)
    elif a.model.startswith("fake:"):
        client = FakeClient(a.model[5:])
    elif a.model != "none":
        ap.error("--model is none, claude or fake:<fixture>")
    ctx = context(a, a.user, client)
    try:
        e, res, rows, calls = measure(ctx, a.engine, parse_day(a.cut).isoformat(), a.variant)
    except (NotRun, ValueError) as x:
        print("%(status)s: %(reason)s" % missing(x))
        return 1
    except BudgetExceeded as x:
        print("STOPPED: %s" % x)
        return 3
    print(
        json.dumps(
            {
                "cost_of_the_replies_used": cost_of(calls),
                "unknown": e["unknown"],
                "ledger": e["ledger"],
                "totals": e["shown"]["totals"],
                "insights": e["shown"]["insights"],
            },
            ensure_ascii=False,
            indent=1,
        )
    )
    if a.variant == "corrected":
        for r in ctx.requests():
            o = outcome(r, res, rows, a.cut, ctx.requests(), None)
            print("request %s (%s): %s; %s" % (r["id"], r["kind"], o["outcome"], o["detail"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
