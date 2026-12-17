"""Page data for the web UI (ui.py): one user at one cut, as plain dicts. No HTTP here and no model
call anywhere.

Every total starts from analyse()'s rows (ledger + decision log) and is checked against analyse()'s
own totals; what is paid regularly comes from report.commitments; the questions group by payee what
the report asks by decision key. Amounts are integer cents. Text for the reader comes from texts/,
in the language of the moment (texts.use): a View holds codes, never sentences. People are the
store's pseudonyms; decision keys, ledger keys (they hold bank ids) and raw descriptors stay on the
server: the page gets opaque refs.

As of a cut: a view is computed from an in-memory copy of the store holding only what existed at
that cut. An answer given while looking at April is a correction given at the April cut: it covers
the payee's older and later rows, in every cut from April on, and is not there when the reader goes
back to March."""

from __future__ import annotations

import json
import re
import sqlite3
from collections.abc import Callable, Iterable, Iterator, Mapping, Sequence, Set
from decimal import Decimal
from typing import Any, cast

from cashflow import llm
from cashflow.analyse import leftout, oneoff, report, unsure
from cashflow.analyse.analysis import View as CountedView
from cashflow.analyse.analysis import (
    _add_months,
    counted_in,
    placed,
    raw_id,
    spread_starts,
    view_period,
)
from cashflow.analyse.analysis import view as run_view
from cashflow.chat import conversation, reuse
from cashflow.decide import corrections, names, reworded, stretched
from cashflow.decide import decisions as dec
from cashflow.decide import judgment as jd
from cashflow.decide import privacy as pv
from cashflow.decide.judgment import Row
from cashflow.ingest.ledger import build
from cashflow.util import Json
from cashflow.web import far, texts
from cashflow.web.texts import say

# words of the bank's names for kinds of shop that pv's list lacks; added there, keys would change
KINDS = {
    "streaming",
    "utilidades",
}
# category -> its name in Portuguese
LABELS = {k[4:]: s for k, s in texts.TEXTS["pt"].items() if k.startswith("cat.")}
OPEN = jd.OPEN
ACCENTS = {
    "comercio": "comércio",
    "servicos": "serviços",
    "servico": "serviço",
    "eletronicos": "eletrônicos",
    "saude": "saúde",
    "farmacia": "farmácia",
    "credito": "crédito",
    "debito": "débito",
    "cartao": "cartão",
    "imobiliario": "imobiliário",
    "transferencia": "transferência",
    "automatico": "automático",
    "educacao": "educação",
    "construcao": "construção",
    "aplicacao": "aplicação",
    "vestuario": "vestuário",
    "agua": "água",
    "gas": "gás",
    "codigo": "código",
    "holder": "titular",
}
REASONS = {  # the rules' reasons, as stored (English) -> the sentence that shows them
    "exchange operation": "why.exchange",
    "loan payment listed by the lender": "why.loan",
    "credit on the card that is not a bill payment": "why.card_credit",
    "card fee or tax by type or descriptor": "why.card_fee",
    "foreign rows whose BRL value is the size of the IOF tax": "why.iof",
    "generic label and no MCC: nothing identifies the merchant": "why.generic",
    "bank marks this counterparty as the same holder": "why.holder",
    "new evidence: bank marks this counterparty as the same holder": "why.holder_new",
    "bank charge by type or descriptor": "why.charge",
    "descriptor says insurance": "why.insurance",
    "descriptor says refund or cashback": "why.refund",
    "descriptor says yield": "why.yield",
    "descriptor says investment or brokerage": "why.investment",
    "transfer with a person; purpose not stated": "why.person",
    "card payment with no matching bill payment": "why.card_payment",
    "generic descriptor and no counterparty id": "why.no_payee",
}
# the bank's types we have a name for
TYPES = {k[5:] for k in texts.TEXTS["pt"] if k.startswith("type.") and k[5:].isupper()}
CAUSES = {
    "row seen later": "cause.late",
    "became mirror_bill_payment": "cause.bill",
    "became mirror_card_payment": "cause.credit",
}
PREFIX = re.compile(
    r"^(pagamento de boleto( outros bancos)?|pagamento de pix qr code|pix "
    r"(enviado|recebido)|transferencia (enviada|recebida)|ted (enviada|recebida)) (?=\S)",
    re.I,
)
# months in the averages; least share of an average month's spending
WINDOW, ONE_OFF = oneoff.WINDOW, oneoff.ONE_OFF


class Refused(Exception):
    """An answer that was not stored; the message is for the person."""


# ------------------------------------------------------------------------------------- text helpers
def brl_pt(c: int) -> str:
    return texts.money(texts.now(), c)


def pct_pt(x: Decimal | float) -> str:
    return texts.pct(texts.now(), x)


def month_pt(m: str) -> str:
    return texts.month_long(texts.now(), m)


def cap(s: str) -> str:
    return s[:1].upper() + s[1:]


def plural(n: int, one: str, many: str) -> str:
    return "%d %s" % (n, one if n == 1 else many)


def ref(key: str) -> str:
    """Opaque id for the page: letters only, so it can never look like a document number."""
    return "".join(chr(97 + int(c, 16)) for c in pv.short_hash("ui|" + key))


def name_pt(name: str, dkey: str = "") -> str:
    """A payee as the page shows it. The bank's own words stay as they are in both languages."""
    if name.startswith("Person "):
        return say("name.person", id=name[7:])
    if name.endswith("(name withheld)"):
        return say("name.business", id=name.split()[1])
    known = {
        "Currency exchange": "name.exchange",
        "Loan payment": "name.loan",
        "no description": "name.none",
    }.get(name)
    if known:
        s = say(known)
    else:
        rest = PREFIX.sub("", name)
        # the type column already says PIX or boleto
        name = rest if any(t not in pv.VOCAB for t in pv.tokens(rest)) else name
        s = " ".join(ACCENTS.get(w.lower(), w) for w in name.split())
        s = s[:1].upper() + s[1:]
    if dkey.startswith("label:"):  # a kind of card purchase, not one payee
        mcc = dkey.split("|")[1]
        s = say("name.shops", name=s) if mcc == "-" else say("name.shops_mcc", name=s, mcc=mcc)
    return s


def masked(name: str) -> bool:
    return name.startswith("Person ") or name.endswith("(name withheld)")


def scrub(text: str | None) -> str:
    """The person's own words, or a stored reason, as the page may show them: no document number, no
    holder name."""
    t = pv.CPF_LIKE.sub(say("name.number"), pv.mask_holder(text or "") or "").replace(
        "Holder", say("name.holder")
    )
    t = re.sub(
        r"\bBusiness ([A-Z]{1,3})\b( \(name withheld\))?",
        lambda m: say("name.business", id=m.group(1)),
        t,
    )
    return re.sub(r"\bPerson ([A-Z]{1,3})\b", lambda m: say("name.person", id=m.group(1)), t)


def slug(text: str) -> str:
    return "_".join(pv.tokens(text))


# ------------------------------------------------------------------------------------------ one cut
def cuts_of(conn: sqlite3.Connection) -> list[str]:
    return [r[0] for r in conn.execute("SELECT DISTINCT cut FROM sync_log ORDER BY cut")]


def sentence(reason: str) -> str:
    """A reason as a sentence of the page: a capital first and one full stop at the end."""
    t = scrub(reason)
    return cap(t) + ("" if t.endswith((".", "?", "!")) else ".")


def as_of(conn: sqlite3.Connection, cut: str) -> sqlite3.Connection:
    """In-memory copy holding only what existed at the cut. The store itself is not touched."""
    # the server answers each request on its own thread
    mem = sqlite3.connect(":memory:", check_same_thread=False)
    conn.backup(mem)
    for (t,) in mem.execute(
        "SELECT name FROM sqlite_master WHERE type='trigger' AND name LIKE '%no_delete'"
    ).fetchall():
        mem.execute("DROP TRIGGER %s" % t)
    for t in ("raw_responses", "sync_log", "llm_calls", "decisions", "corrections"):
        mem.execute("DELETE FROM %s WHERE cut>?" % t, (cut,))  # noqa: S608 - our own table names
    mem.commit()
    return mem


# what makes a row the same in two stores; a main store not yet migrated lacks the later columns of
# llm_calls
# a proposal's status moves
OWN = {
    "llm_calls": "id, cut, tier, model_id, fields_sent, items, prompt, reply, ok, error, "
    "tokens_in, tokens_out, cost_usd",
    "corrections": "*",
    "correction_proposals": "id, cut, text, proposal, llm_call",
    "chat_messages": "*",
}


def asked_of(args: Json) -> tuple[list[Json], bool]:
    """The filters behind an answer, and whether only its one-off payments were counted."""
    return [args["view"]] + ([args["also"]] if args.get("also") else []), bool(
        args.get("only_one_offs")
    )


def table(conn: sqlite3.Connection, t: str, cols: str = "*") -> list[tuple[Any, ...]]:
    ok = conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (t,)).fetchone()
    if not ok:
        return []
    return conn.execute("SELECT %s FROM %s ORDER BY id" % (cols, t)).fetchall()  # noqa: S608 - our own table names


def own_ids(
    ui: sqlite3.Connection, *others: sqlite3.Connection, tables: tuple[str, ...] = tuple(OWN)
) -> dict[str, list[int]]:
    """{table: ids} of the rows the person added in the UI's copy: those the other stores do not
    hold as they are."""
    out = {}
    for t in tables:
        base = set().union(*[table(o, t, OWN[t]) for o in others])
        out[t] = [r[0] for r in table(ui, t, OWN[t]) if r not in base]
    return out


def append(
    ui: sqlite3.Connection,
    new: sqlite3.Connection,
    own: Mapping[str, list[int]],
    kept: Mapping[int, list[str]] | None = None,
) -> None:
    """Append the person's own rows to another store, in order and with their months. They keep
    their numbers unless the other store already used them; then every mention of a number moves
    with it. kept: see keep_rows."""
    corrections._proposals(new)
    conversation.init(new)
    reuse.carry(ui, new)
    kept = kept or {}
    moved: dict[str, dict[int, int]] = {}
    for t in OWN:
        step = max(0, _last(new, t) + 1 - own[t][0]) if own[t] else 0
        moved[t] = {i: i + step for i in own[t]}
        for r in table(ui, t):
            if r[0] not in moved[t]:
                continue
            old, row = r[0], [moved[t][r[0]]] + list(r[1:])
            # params and args may name earlier corrections
            at = {"corrections": 3, "correction_proposals": 4}.get(t)
            p = json.loads(row[at]) if at and row[at] else {}
            if at and p.get("over"):
                p["over"] = sorted(moved["corrections"].get(i, i) for i in p["over"])
                row[at] = json.dumps(p, sort_keys=True)
            if at and t == "corrections" and row[2] == "theme_part":  # it names its theme
                p["of"] = moved["corrections"].get(p["of"], p["of"])
                row[at] = json.dumps(p, sort_keys=True)
            if at and t == "corrections" and old in kept:
                row[at] = json.dumps(dict(p, rows=kept[old]), sort_keys=True)
            if t == "correction_proposals":
                row[-1] = moved["llm_calls"].get(row[-1], row[-1])
            if t == "chat_messages":
                row[-2:] = [moved["correction_proposals"].get(i, i) for i in row[-2:]]
            marks = ",".join("?" * len(row))
            new.execute("INSERT INTO %s VALUES (%s)" % (t, marks), row)  # noqa: S608 - our own table names


def keep_rows(ui: sqlite3.Connection, ids: Sequence[int]) -> dict[int, list[str]]:
    """Corrections stored before they kept the rows they covered: {id: those rows}, as this copy
    shows them at their month, read before decisions made since then come in."""
    out = {}
    for c in dec.corrections(ui, "9999"):
        if (
            c["id"] in ids
            and c["kind"] == "reclassify"
            and jd.scoped(c["params"])
            and "rows" not in c["params"]
        ):
            ws = as_of(ui, c["cut"])
            try:
                _, rows, _ = report._at(ws, c["cut"], "")
                out[c["id"]] = sorted(k for k, i in decided(ws, rows).items() if i == c["id"])
            finally:
                ws.close()
    return out


def bring(ui: sqlite3.Connection, new: sqlite3.Connection) -> str | None:
    """new: a fresh in-memory copy of the main store. -> None if it has nothing the UI's store
    lacks; "new" after the person's own rows were appended to it; or the key of the text to show
    when the main store was rebuilt and this would be a guess."""
    rows = table
    taken = {
        t: (set(rows(ui, t, cols)), set(rows(new, t, cols)))
        for t, cols in (
            ("raw_responses", "id, cut, sha256"),
            ("pseudonyms", "*"),
            ("decisions", "*"),
        )
    }
    base = {t: set(rows(new, t, cols)) for t, cols in OWN.items()}
    own = own_ids(ui, new)
    if not all(a <= b for a, b in taken.values()):
        if own["corrections"]:
            return "rebuilt.data"
        # nothing of the person's to lose; a proposal made on the old data can no longer be
        # confirmed
        redo = True
    elif all(a == b for a, b in taken.values()) and all(
        base[t] <= set(rows(ui, t, cols)) for t, cols in OWN.items()
    ):
        return None
    else:
        redo = False
    append(ui, new, own, keep_rows(ui, own["corrections"]))
    if redo:
        new.execute("UPDATE correction_proposals SET status='discarded' WHERE status='proposed'")
    new.commit()
    return "new"


class View:
    """One user at one cut: ledger, analysis, and every row placed in its month(s). late_names:
    {decision key: name} at the newest cut; a name masked there is masked here too, even if this cut
    did not yet know it was a person."""

    def __init__(
        self,
        store: sqlite3.Connection,
        user: str,
        cut: str,
        late_names: Mapping[str, str] | None = None,
    ) -> None:
        self.user, self.cut, self.cm = user, cut, cut[:7]
        self.cuts = cuts_of(store)
        self.conn = as_of(store, cut)
        self.led, self.rows, self.an = report._at(self.conn, cut, user)
        for e in self.rows:
            late = (late_names or {}).get(e["dkey"], "")
            if masked(late) and not masked(e["name"]):
                e["name"] = late
        for e in self.rows:
            e["party"] = jd.party_key(e["dkey"])
        self.deny = pv.deny_words(self.conn)
        self.later = store.execute(
            "SELECT COUNT(*) FROM corrections WHERE cut>?", (cut,)
        ).fetchone()[0]
        self.cors = dec.corrections(self.conn, cut)
        # what the person typed; a request sent as text is shown as it was sent, with its names
        # already replaced
        corrections._proposals(self.conn)
        self.asked = {
            i: asked_of(json.loads(a))
            for i, a in self.conn.execute(  # {number of a question: the filters of its answer}
                "SELECT id, args FROM correction_proposals WHERE status='question'"
            )
        }
        sent = {
            (t, c): json.loads(a or "{}").get("shown") or (json.loads(p)["request"] if p else t)
            for t, c, a, p in self.conn.execute(
                "SELECT p.text, p.cut, p.args, l.prompt FROM correction_proposals p LEFT JOIN "
                "llm_calls l ON l.id=p.llm_call"
            )
        }
        self._typed = {
            i: sent.get((t, c), t)
            for i, t, c in self.conn.execute("SELECT id, text, cut FROM corrections")
        }
        self.themes = far.themes(self)
        self.by_ref = {ref(e["key"]): e for e in self.rows}
        by, waits = decided(self.conn, self.rows), {e["key"] for e in self.rows if "beyond" in e}
        # {ledger key: the correction that settles it}
        self.by = {k: i for k, i in by.items() if k not in waits}
        gone = {r["row"] for r in self.an["rows"] if r["cancelled_by"]}
        self.gone = {k: 1 for k in gone}
        self.spreads = spreads = [c for c in self.cors if c["kind"] == "spread"]
        self.live = [e for e in self.rows if e["key"] not in gone]
        # (row, month, cents) as analyse() counts them; only money that is not a move between own
        # accounts
        self.parts = [
            (e, m, c)
            for e in self.live
            if e["label"] not in jd.INTERNAL
            for m, c in placed(e, spreads)[0]
            if m <= self.cm
        ]
        self._months()
        self._buckets()
        for d, name in (("in", "inflow"), ("out", "outflow")):
            want = int(Decimal(self.an["totals"][name + "_without_internal_moves"]) * 100)
            if sum(c for e, _, c in self.parts if e["direction"] == d) != want:
                raise AssertionError("page totals do not reconcile with the analysis")

    @property
    def texts(self) -> dict[int, str]:
        """{number of a correction: what the person typed}, with every name masked."""
        return {i: scrub(t) for i, t in self._typed.items()}

    @property
    def partial(self) -> dict[str, str]:
        """{month with missing days: which are missing}"""
        return {
            m: say(k, day=texts.day_month(texts.now(), d)) for m, (k, d) in self._partial.items()
        }

    def _months(self) -> None:
        self.months, self._partial, self.complete, self.window, self.last_day = oneoff.calendar(
            self.rows, self.cut
        )
        self.ref_month = self.complete[-1] if self.complete else self.months[-1]
        self.earlier = [m for m in self.complete if m < self.ref_month]

    def _buckets(self) -> None:
        """fixed, one-off or variable for every outflow row (the rules are shown on the page, see
        RULES)."""
        self.recs, self.plans, self.inst, self.threshold, self.bucket = oneoff.split(
            self.conn, self.live, self.parts, self.window, self.cm
        )
        self.once = {k for k, b in self.bucket.items() if b == "one"}

    def view(self, p: Json) -> CountedView:
        """A stored or proposed view, by analysis.view, over this cut's rows (names as this page
        masks them)."""
        return run_view(
            p, self.rows, self.gone, self.spreads, self.cut, self.an["months"], self.once
        )

    def _custom(self, s: str) -> tuple[str, set[str], Json] | None:
        """The rows of "view:<id>" or "theme:<id>" -> (title, {ledger key}, the filter), or None."""
        kind, _, n = s.partition(":")
        if kind == "asked" and n.isdigit() and int(n) in self.asked:
            views, one = self.asked[int(n)]
            p, keys = views[0], set().union(*(self.view(q)["rows"] for q in views))
            return (
                say("scope.asked"),
                {k for k in keys if not one or self.bucket.get(k) == "one"},
                p,
            )
        c = next(
            (
                c
                for c in self.cors
                if str(c["id"]) == n and c["kind"] == {"view": "view", "theme": "track"}.get(kind)
            ),
            None,
        )
        if not c:
            return None
        p = c["params"]
        if kind == "view":
            return p["title"], set(self.view(p)["rows"]), p
        return theme_pt(p["theme"]), self.themes[c["id"]][0], {}

    def parts_of(self, s: str) -> list[tuple[Row, str, int]]:
        """(row, month, cents) behind a scope. Views and themes may hold moves between own accounts;
        nothing else does. A theme counts each row in the month it was booked, as analyse() does;
        everything else follows the spreads."""
        mine = self._custom(s)
        # a question can be about a move between own accounts, which is in no total
        if s.startswith("ask:"):
            pick = self.scope(s)[2]
            return [
                (e, m, c)
                for e in self.live
                if pick(e)
                for m, c in counted_in({}, e, self.spreads)
                if m <= self.cm
            ]
        if not mine:
            pick = self.scope(s)[2]
            return [x for x in self.parts if pick(x[0])]
        _, keys, p = mine
        lo, hi = p.get("from", ""), p.get("to", "9999")
        if "weekdays" in p:
            lo = max(lo, self.months[0])
        spreads = () if s.startswith("theme:") else self.spreads
        return [
            (e, m, c)
            for e in self.live
            if e["key"] in keys
            for m, c in counted_in(p, e, spreads)
            if m <= self.cm and lo <= m <= hi
        ]

    # ------------------------------------------------------------- scopes: which rows a figure adds
    def scope(self, s: str) -> tuple[str, dict[str, int], Callable[..., Any]]:
        """-> (title, sign by direction, does the row belong). Raises KeyError on anything not
        known."""
        one = {"in": 1, "out": 1}
        fixed = {
            "in": (say("scope.in"), one, lambda e: e["direction"] == "in"),
            "out": (say("scope.out"), one, lambda e: e["direction"] == "out"),
            "net": (say("scope.net"), {"in": 1, "out": -1}, lambda e: True),
            "fix": (say("scope.fix"), one, lambda e: self.bucket.get(e["key"]) == "fix"),
            "var": (say("scope.var"), one, lambda e: self.bucket.get(e["key"]) == "var"),
            "one": (say("scope.one"), one, lambda e: self.bucket.get(e["key"]) == "one"),
            "open": (say("scope.open"), one, lambda e: e["label"] in OPEN),
            "open_in": (
                say("scope.open_in"),
                one,
                lambda e: e["label"] in OPEN and e["direction"] == "in",
            ),
            "open_out": (
                say("scope.open_out"),
                one,
                lambda e: e["label"] in OPEN and e["direction"] == "out",
            ),
        }
        if s in fixed:
            return fixed[s]
        if s == "plans":
            keys = {p[2]["key"] for p in self.plans}
            return say("scope.plans"), one, lambda e: e["key"] in keys
        mine = self._custom(s)
        if mine:
            # income and spending: a difference
            two = s.startswith("asked:") and len(self.asked[int(s[6:])][0]) > 1
            return mine[0], fixed["net"][1] if two else one, lambda e: e["key"] in mine[1]
        kind, _, rest = s.partition(":")
        if kind == "label":
            d, _, lab = rest.partition(":")
            if d in one and any(e["label"] == lab and e["direction"] == d for e in self.rows):
                return self.label(lab), one, lambda e: e["label"] == lab and e["direction"] == d
        waits = far.groups(self).get(rest) if kind == "ask" else None
        if waits:
            keys = {e["key"] for e in waits[1]}
            return (
                name_pt(shown_name(waits[1]), waits[1][0]["dkey"]),
                one,
                lambda e: e["key"] in keys,
            )
        # a payee by one means of payment; the rows of a question; of an answer
        if kind in (
            "key",
            "ask",
            "answer",
        ):
            g = [
                e
                for e in self.rows
                if (
                    ref(e["dkey"]) == rest
                    if kind == "key"
                    else str(self.by.get(e["key"])) == rest
                    if kind == "answer"
                    else e["label"] in OPEN and "beyond" not in e and ref(e["party"]) == rest
                )
            ]
            if g:
                keys = {e["key"] for e in g}
                return name_pt(shown_name(g), g[0]["dkey"]), one, lambda e: e["key"] in keys
        raise KeyError(s)

    def series(self, s: str) -> dict[str, int]:
        sign = self.scope(s)[1]
        out = dict.fromkeys(self.months, 0)
        for e, m, c in self.parts_of(s):
            out[m] += sign[e["direction"]] * c
        return out

    @staticmethod
    def avg(series: Mapping[str, int], months: Sequence[str]) -> int:
        return int(round(Decimal(sum(series[m] for m in months)) / len(months))) if months else 0

    def label(self, lab: str) -> str:
        if lab in LABELS:
            return say("cat." + lab)
        for c in self.cors:  # a category the person created keeps the words they typed
            if (
                c["kind"] == "reclassify"
                and c["params"]["label"] == lab
                and self.texts.get(c["id"])
            ):
                t = self.texts[c["id"]]
                if slug(t) == lab:
                    return t[:1].upper() + t[1:]
        return theme_pt(lab)


def theme_pt(s: str) -> str:
    s = " ".join(ACCENTS.get(w, w) for w in s.split("_"))
    return s[:1].upper() + s[1:]


def who(source: str) -> str:
    return {"rule": "rule", "user": "you", "none": "none"}.get(source, "model")


def type_name(t: str | None) -> str:
    """A transaction type of the bank, or its own code in words if it is not one we know."""
    return say("type." + t) if t in TYPES else (t or "").replace("_", " ").capitalize()


def row_json(v: View, e: Row, cents: int) -> Json:
    n = v.inst.get(e["key"])
    kind = say("type.CARTAO") if e["kind"] == "card" else type_name(e["tx_type"])
    return {
        "ref": ref(e["key"]),
        "date": e["date"],
        "name": name_pt(e["name"]),
        "dir": e["direction"],
        "cents": cents,
        "row_cents": e["cents"],
        "type": say("type.part", type=kind, i=n[0], n=n[1]) if n else kind,
        "label": say("label.likely", label=v.label(e["likely"]))
        if "likely" in e
        else v.label(e["label"]),
        "by": who(e["source"]),
        "bought": e["day"] if e["day"] != e["date"] else None,
    }


# --------------------------------------------------------------------------------- detail and trace
def detail(v: View, s: str, month: str | None = None) -> Json:
    """The figure behind a scope: its months, average, and the rows of one month. KeyError if the
    scope is unknown."""
    title, sign, pick = v.scope(s)
    if month not in v.months:
        month = v.ref_month
    ser = v.series(s)
    hit = [(e, c) for e, m, c in v.parts_of(s) if m == month]
    dirs = {e["direction"] for e in v.live if pick(e)}
    base = "in" if dirs == {"in"} else "out" if dirs == {"out"} else None
    total = v.series(base)[month] if base else 0
    prev = _add_months(month, -1)
    other = None
    if s.startswith("label:"):
        _, d, lab = s.split(":")
        o = "label:%s:%s" % ("in" if d == "out" else "out", lab)
        try:
            v.scope(o)
            other = o
        except KeyError:
            pass
    avg = v.avg(ser, v.window)
    return {
        "scope": s,
        "title": title,
        "month": month,
        "months": [{"m": m, "cents": ser[m], "partial": v.partial.get(m)} for m in v.months],
        "avg": avg,
        "avg_months": len(v.window),
        "cents": ser[month],
        "base": base,
        "other": other,
        "share": ser[month] / total if base and total > 0 else None,
        "vs_avg": ser[month] - avg if len(v.window) > 1 else None,
        "vs_prev": ser[month] - ser[prev] if prev in ser else None,
        "prev_cents": ser.get(prev),
        "prev_partial": prev in v.partial,
        "rows": [
            dict(row_json(v, e, c), cents=sign[e["direction"]] * c)
            for e, c in sorted(hit, key=lambda x: (-x[1], x[0]["date"], x[0]["key"]))
        ],
    }


def _reason(stored: str) -> str:
    """A rule's reason, stored in English -> as shown."""
    mcc, typ = re.match(r"^MCC (\d{3,4})$", stored), re.match(r"^transaction type (\w+)$", stored)
    return (
        say("why.mcc", code=mcc.group(1))
        if mcc
        else say("why.type", type=type_name(typ.group(1)))
        if typ
        else say(REASONS[stored])
        if stored in REASONS
        else stored
    )


def trace(v: View, r: str) -> Json:
    """One row: the decisions behind its label and the bank response it came from."""
    e = v.by_ref[r]
    steps = []
    for k in (e["dkey"], "tx:" + e["key"]):
        for d in dec.chain(v.conn, k):
            t = {
                "by": who(d["source"]),
                "label": v.label(d["label"]),
                "cut": d["cut"],
                "confidence": say("level." + d["confidence"]),
                "id": d["id"],
            }
            if d["source"] == "user":
                t.update(
                    text=v.texts.get(d["correction"] or 0) or "",
                    cut=[c["cut"] for c in v.cors if c["id"] == d["correction"]][0],
                )
            elif d["source"] == "rule":
                t["why"] = _reason(d["reason"])
            else:
                t.update(
                    why=scrub(d["reason"]),
                    lang=texts.language_of(d["reason"]),
                    model=d["source"],
                    call=d["llm_call"],
                )
            steps.append(t)
    rid = raw_id(v.conn, e, v.cut)
    raw = v.conn.execute(
        "SELECT endpoint, cut, sha256 FROM raw_responses WHERE id=?", (rid,)
    ).fetchone()
    return dict(
        row_json(v, e, e["cents"]),
        decisions=steps,
        raw={
            "id": rid,
            "endpoint": raw[0],
            "cut": raw[1],
            "sha": " ".join(raw[2][i : i + 4] for i in range(0, 16, 4)),
        }
        if raw
        else None,
    )


# ---------------------------------------------------------------------------------------- the views
def unexplained(v: View) -> Json:
    """As in the report: every counted row, internal moves left out, over the whole period."""
    ext = sum(e["cents"] for e in v.rows if e["label"] not in jd.INTERNAL)
    # a likely move too, which is in no total of the page
    guess = sum(e["cents"] for e in v.rows if "likely" in e)
    ext += sum(e["cents"] for e in v.rows if e["label"] == jd.MOVE_NOT_CONFIRMED)
    unk, ppl = (
        sum(e["cents"] for e in v.rows if e["label"] == k) for k in ("unknown", "transfer_person")
    )
    inn, out, oin, oout = (v.series(k)[v.ref_month] for k in ("in", "out", "open_in", "open_out"))
    return {
        "unknown": unk / (ext or 1),
        "people": ppl / (ext or 1),
        "guessed": guess / (ext or 1),
        "both": (unk + ppl + guess) / (ext or 1),
        "cents": unk + ppl + guess,
        "total": ext,
        "month": (oin + oout) / ((inn + out) or 1),
        "month_in": oin,
        "month_out": oout,
    }


def cards(v: View) -> list[Json]:
    inn, out, net = v.series("in"), v.series("out"), v.series("net")
    rate = {m: net[m] / inn[m] if inn[m] > 0 else None for m in v.months}
    r, prev = v.ref_month, v.earlier
    si, so = sum(inn[m] for m in prev), sum(out[m] for m in prev)
    avg_rate = (si - so) / si if si > 0 else None

    def card(title: str, s: str, ser: Mapping[str, int]) -> Json:
        return {
            "title": title,
            "scope": s,
            "value": ser[r],
            "avg": v.avg(ser, prev) if prev else None,
            "delta": ser[r] - v.avg(ser, prev) if prev else None,
            "series": [ser[m] for m in v.months],
        }

    now = rate[r]
    return [
        card(say("scope.in"), "in", inn),
        card(say("scope.out"), "out", out),
        card(say("scope.net"), "net", net),
        {
            "title": say("scope.rate"),
            "scope": "net",
            "rate": True,
            "value": rate[r],
            "avg": avg_rate,
            "delta": now - avg_rate if now is not None and avg_rate is not None else None,
            "series": [rate[m] for m in v.months],
        },
    ]


def lead(v: View) -> str:
    inn, out = v.series("in"), v.series("out")
    r, net = v.ref_month, inn[v.ref_month] - out[v.ref_month]
    t = say(
        "lead.%s%s" % ("left" if net >= 0 else "short", "" if r in v.complete else "_so_far"),
        month=month_pt(r),
        inn=brl_pt(inn[r]),
        out=brl_pt(out[r]),
        net=brl_pt(abs(net)),
    )
    if v.earlier:
        t += " " + texts.many(
            "lead.before",
            len(v.earlier),
            inn=brl_pt(v.avg(inn, v.earlier)),
            out=brl_pt(v.avg(out, v.earlier)),
        )
    return t + " " + say("lead.apart")


def monthly(v: View) -> Json:
    ser = {k: v.series(k) for k in ("in", "out", "fix", "var", "one")}
    return {
        "months": [
            dict({k: s[m] for k, s in ser.items()}, m=m, partial=v.partial.get(m)) for m in v.months
        ],
        "avg_in": v.avg(ser["in"], v.complete) if v.complete else None,
        "avg_out": v.avg(ser["out"], v.complete) if v.complete else None,
        "n_avg": len(v.complete),
        "threshold": v.threshold,
    }


def one_payee(name: str, k: str) -> bool:
    """The key stands for one payee: it has a bank id, or its name is more than a kind of shop
    ("Software e eletrônicos")."""
    return (
        k.startswith("id:") or masked(name) or bool(set(pv.unknown_words(pv.tokens(name))) - KINDS)
    )


def subscriptions(v: View) -> Json:
    """The report's fixed debits, of one payee each: the same amount every month. Several shops
    under one name are none."""
    items = [
        {
            "name": name_pt(name, k),
            "label": v.label(lab),
            "cents": med,
            "months": n,
            "scope": "key:" + ref(k),
        }
        for kind, name, lab, n, med, _, _, _, k in v.recs
        if kind != "loan or financing" and lab != "transfer_person" and one_payee(name, k)
    ]
    items.sort(key=lambda i: (-i["cents"], i["name"]))
    return {"items": items, "total": sum(i["cents"] for i in items)}


def recurring(v: View) -> Json:
    """Average outflow per month and category over the last complete months (at most 12)."""
    by: dict[str, int] = {}
    for e, m, c in v.parts:
        if e["direction"] == "out" and m in v.window:
            by[e["label"]] = by.get(e["label"], 0) + c
    n = len(v.window)
    items = [
        {
            "name": v.label(k),
            "scope": "label:out:" + k,
            "cents": int(round(Decimal(c) / n)),
            "open": k in OPEN,
        }
        for k, c in sorted(by.items(), key=lambda x: (-x[1], x[0]))
        if c
    ]
    return {
        "items": items,
        "total": v.avg(v.series("out"), v.window),
        "n": n,
        "one": v.avg(v.series("one"), v.window),
        "from": v.window[0],
        "to": v.window[-1],
    }


def shown_name(g: Sequence[Row]) -> str:
    """The name of one payee's rows: masked if any of them is."""
    return next((e["name"] for e in g if masked(e["name"])), g[0]["name"])


def asks(v: View) -> list[list[tuple[str, list[Row]]]]:
    """Open rows, one group per payee and direction whatever the payment type -> (groups without a
    category, groups with a person whose purpose is not stated, groups whose category is a guess),
    largest first. An answer covers these rows, and later ones that are open."""
    by: dict[str, list[Row]] = {}
    for e in v.rows:
        if e["label"] in OPEN and "same_as" not in e and "beyond" not in e:
            by.setdefault(e["party"], []).append(e)
    out: tuple[list[tuple[int, str, list[Row]]], ...] = ([], [], [])
    for k, g in by.items():
        val = [
            sum(e["cents"] for e in g if e["label"] in labs)
            for labs in (OPEN[:1], OPEN[1:2], OPEN[2:])
        ]
        out[2 if val[2] > max(val[:2]) else 1 if val[1] >= val[0] else 0].append((-sum(val), k, g))
    return [[(k, g) for _, k, g in sorted(x, key=lambda x: x[:2])] for x in out]


def settled(v: View, g: Sequence[Row]) -> str:
    """What the payees of these rows have besides: rows with a category that an answer here leaves
    alone."""
    keys, parties = (
        {e["key"] for e in g},
        {e["party"] for e in g if not e["dkey"].startswith(("label:", "row:"))},
    )
    by: dict[str, list[Row]] = {}
    for e in v.rows:
        if e["party"] in parties and e["key"] not in keys and e["label"] not in OPEN:
            by.setdefault(e["label"], []).append(e)
    return (
        texts.many(
            "ask.settled",
            sum(len(g) for g in by.values()),
            labels=texts.join(
                [v.label(k) for k in sorted(by, key=lambda k: (-len(by[k]), k))], "word.and"
            ),
        )
        if by
        else ""
    )


def same_as(v: View) -> dict[str, tuple[jd.Asked, list[Row]]]:
    """{ref: (what is asked, the rows)} of payments that may be ones corrected before, in new
    words."""
    out: dict[str, tuple[jd.Asked, list[Row]]] = {}
    for e in v.rows:
        if "same_as" in e:
            out.setdefault(ref("same|" + e["party"]), (e["same_as"], []))[1].append(e)
    return out


def asked_again(v: View) -> Iterator[Any]:
    """Those payments as open questions with two answers."""
    for r, (ask, g) in same_as(v).items():
        old = [e for e in v.rows if e["party"] == ask["old"]]
        e, was = g[0], old[-1]
        yield {
            "ref": r,
            "same": True,
            "title": say("ask.same.title"),
            "dir": e["direction"],
            "cents": sum(x["cents"] for x in g),
            "rows": len(g),
            "why": say(
                "ask.same.why",
                name=name_pt(shown_name(g), e["dkey"]),
                value=brl_pt(e["cents"]),
                day=texts.day(texts.now(), e["date"]),
                old=name_pt(shown_name(old), was["dkey"]),
                before=brl_pt(was["cents"]),
                old_day=texts.day(texts.now(), was["date"]),
                label=v.label(ask["label"]),
            ),
            "facts": texts.many("word.rows", len(g)),
            "generic": False,
            "person": False,
            "settled": "",
            "scope": "ask:" + ref(e["party"]),
        }


def likely_label(g: Sequence[Row]) -> str:
    """The category the model gave to most of the money of these rows."""
    by = unsure.money_by_label([e for e in g if "likely" in e])
    return min(by, key=lambda k: (-by[k], k))


def both_ways(v: View, party: str) -> str:
    """What the same bank id does in the other direction, as a sentence, or nothing. Found by code,
    from the id."""
    g = [e for e in unsure.other_rows(v.rows, party)]
    if not g:
        return ""
    by = unsure.money_by_label(g)
    return say(
        "ask.also." + g[0]["direction"],
        value=brl_pt(sum(by.values())),
        labels=texts.join(
            [v.label(k) for k in sorted(by, key=lambda k: (-by[k], k))][:3], "word.and"
        ),
    )


def guesses(v: View, groups: Sequence[tuple[str, list[Row]]]) -> Iterator[Any]:
    """The large guesses as questions, the likely category first. All of them: the line keeps them
    few."""
    total = unexplained(v)["total"] or 1
    for k, g in groups:
        cents, name = sum(e["cents"] for e in g), name_pt(shown_name(g), g[0]["dkey"])
        lab, also = v.label(likely_label(g)), both_ways(v, k)
        yield {
            "ref": ref(k),
            "title": say(
                "ask.title.in" if g[0]["direction"] == "in" else "ask.title.out",
                total=brl_pt(cents),
                name=name,
            ),
            "why": " ".join(
                x for x in (also, say("ask.why.guess", label=lab, share=pct_pt(cents / total))) if x
            ),
            "dir": g[0]["direction"],
            "facts": say(
                "ask.facts",
                types=texts.join(
                    sorted({row_json(v, x, 0)["type"].split(" ·")[0] for x in g}), "word.and"
                ),
                rows=texts.many("word.rows", len(g)),
                months=texts.many("word.months", len({x["month"] for x in g})),
            ),
            "cents": cents,
            "rows": len(g),
            "generic": g[0]["dkey"].startswith(("label:", "row:")),
            "person": False,
            "settled": settled(v, g),
            "scope": "ask:" + ref(k),
            "likely": lab,
        }


def reviews(v: View) -> Iterator[Any]:
    """Labels given on little that now cover a lot (unsure.outgrown), as questions: the label stays
    until one is answered."""
    found = unsure.outgrown(v.conn, v.rows, v.cut)
    for k in sorted(found, key=lambda k: (-sum(e["cents"] for e in v.rows if e["dkey"] == k), k)):
        g = [e for e in v.rows if e["dkey"] == k]
        e, cents = g[0], sum(e["cents"] for e in g)
        given = dec.active(v.conn, k, v.cut)
        since = month_pt(given["cut"][:7]) if given else ""
        yield {
            "ref": ref("review:" + k),
            "review": True,
            "dir": e["direction"],
            "cents": cents,
            "rows": len(g),
            "generic": False,
            "person": False,
            "title": say(
                "ask.review.title",
                name=name_pt(shown_name(g), k),
                label=v.label(e["label"]),
                total=brl_pt(cents),
            ),
            "settled": "",
            "why": " ".join(
                [say("ask.review." + x, month=since) for x in found[k]] + [say("ask.review.keeps")]
            ),
            "facts": texts.many("word.rows", len(g)),
            "scope": "key:" + ref(k),
            "likely": v.label(e["label"]),
        }


def questions(v: View) -> Json:
    """Open questions (the large guesses, the unknowns worth most, then the largest transfers with a
    person) and the answers in force."""
    unk_v = sum(e["cents"] for e in v.rows if e["label"] == "unknown") or 1
    ppl_v = sum(e["cents"] for e in v.rows if e["label"] == "transfer_person") or 1
    unk, ppl, guessed = asks(v)
    out = (
        list(asked_again(v)) + list(far.questions(v)) + list(guesses(v, guessed)) + list(reviews(v))
    )
    for k, g, person in [x + (False,) for x in unk[:5]] + [x + (True,) for x in ppl[:5]]:
        e, shown, total = g[0], shown_name(g), sum(x["cents"] for x in g)
        generic = e["dkey"].startswith(("label:", "row:"))
        share = sum(x["cents"] for x in g if x["label"] == OPEN[person]) / (
            ppl_v if person else unk_v
        )
        types = sorted({row_json(v, x, 0)["type"].split(" ·")[0] for x in g})
        months = len({x["month"] for x in g})
        name = name_pt(shown, e["dkey"])
        vague = not masked(shown) and all(t in pv.VOCAB for t in pv.tokens(shown))
        kind = (
            "in_vague"
            if vague
            else "in"
            if e["direction"] == "in"
            else "out"
            if e["kind"] != "card"
            else "card"
        )
        why = say(
            "ask.why.%s"
            % (
                "person" if person else "masked" if masked(shown) else "vague" if vague else "known"
            ),
            share=pct_pt(share),
        )
        out.append(
            {
                "ref": ref(k),
                "title": say("ask.title." + kind, total=brl_pt(total), name=name),
                "why": why,
                "dir": e["direction"],
                "facts": say(
                    "ask.facts",
                    types=texts.join(types, "word.and"),
                    rows=texts.many("word.rows", len(g)),
                    months=texts.many("word.months", months),
                ),
                "cents": total,
                "rows": len(g),
                "generic": generic,
                "person": person,
                "settled": settled(v, g),
                "scope": "ask:" + ref(k),
            }
        )
    answered = []
    for c in reversed(v.cors):
        if c["kind"] != "reclassify":
            continue
        # the rows it decides now, not all it could
        mine = [e for e in v.rows if v.by.get(e["key"]) == c["id"]]
        if mine:
            e, p = mine[0], c["params"]
            answered.append(
                {
                    "id": c["id"],
                    "ref": ref("answer:%d" % c["id"]),
                    "name": name_pt(shown_name(mine), e["dkey"]),
                    "dir": e["direction"],
                    "label": v.label(c["params"]["label"]),
                    "text": v.texts.get(c["id"]) or "",
                    "cut": c["cut"],
                    "rows": len(mine),
                    "cents": sum(x["cents"] for x in mine),
                    "scope": "answer:%d" % c["id"],
                    "settled": settled(v, mine),
                    "only_rows": "tx" in p,
                    "limits": limits(v, p, mine),
                    "internal": c["params"]["label"] in jd.INTERNAL,
                }
            )
    return {
        "open": out,
        "answered": answered,
        "later": v.later,
        "options": {
            d: sorted(
                [
                    v.label(k)
                    for k, (_, ok) in jd.CATEGORIES.items()
                    if d in ok.split() and k not in OPEN
                ]
                + sorted(
                    {
                        v.label(c["params"]["label"])
                        for c in v.cors
                        if c["kind"] == "reclassify" and c["params"]["label"] not in jd.CATEGORIES
                    }
                )
            )
            for d in ("in", "out")
        },
    }


def insights(v: View) -> list[Json]:
    out: list[Json] = []
    u = unexplained(v)
    inn, exp = v.series("in"), v.series("out")
    period = (
        texts.many("insight.period", len(v.window)) if v.complete else say("insight.period.none")
    )
    if u["cents"]:
        top = asks(v)[0][:1]
        t = say(
            "insight.open.between" if len(v.months) > 1 else "insight.open.one",
            first=month_pt(v.months[0]),
            last=month_pt(v.months[-1]),
            unknown=pct_pt(u["unknown"]),
            people=pct_pt(u["people"]),
        )
        if u["guessed"]:
            t += " " + say("insight.open.guessed", share=pct_pt(u["guessed"]))
        if top:
            total = sum(e["cents"] for e in v.rows if e["label"] == "unknown")
            t += " " + say(
                "insight.open.top",
                name=name_pt(shown_name(top[0][1]), top[0][1][0]["dkey"]),
                share=pct_pt(sum(e["cents"] for e in top[0][1] if e["label"] == "unknown") / total),
            )
        out.append(
            {
                "title": say("insight.open.title", share=pct_pt(u["both"])),
                "text": t,
                "scope": "open",
            }
        )
    total = sum(exp[m] for m in v.window)
    cats: dict[str, list[tuple[Row, int]]] = {}
    for e, m, c in v.parts:
        if e["direction"] == "out" and e["label"] not in OPEN and m in v.window:
            cats.setdefault(e["label"], []).append((e, c))
    if cats and total > 0:
        k = min(cats, key=lambda x: (-sum(c for _, c in cats[x]), x))
        val = sum(c for _, c in cats[k])
        pay: dict[str, list[tuple[int, Row]]] = {}
        for e, c in cats[k]:
            if not e["dkey"].startswith(("row:", "label:")):
                pay.setdefault(e["party"], []).append((c, e))
        t = say("insight.largest.text", value=brl_pt(val), period=period, share=pct_pt(val / total))
        if pay:
            c, _, g = max((sum(c for c, _ in g), k, [e for _, e in g]) for k, g in pay.items())
            if c >= 0.3 * val:
                t += " " + say(
                    "insight.largest.payee", name=name_pt(shown_name(g)), share=pct_pt(c / val)
                )
        out.append(
            {
                "title": say("insight.largest.title", label=v.label(k)),
                "text": t,
                "scope": "label:out:" + k,
            }
        )
    if len(v.earlier) >= 3:
        best = None
        for k in sorted(
            {
                e["label"]
                for e, _, _ in v.parts
                if e["direction"] == "out" and e["label"] not in OPEN
            }
        ):
            s = v.series("label:out:" + k)
            a = v.avg(s, v.earlier)
            if best is None or abs(s[v.ref_month] - a) > abs(best[1] - best[2]):
                best = (k, s[v.ref_month], a)
        if best and best[1] != best[2]:
            k, now, a = best
            out.append(
                {
                    "title": say(
                        "insight.change.above" if now > a else "insight.change.below",
                        label=v.label(k),
                        month=month_pt(v.ref_month),
                    ),
                    "text": say(
                        "insight.change.text",
                        now=brl_pt(now),
                        avg=brl_pt(a),
                        n=len(v.earlier),
                        gap=brl_pt(now - a),
                    ),
                    "scope": "label:out:" + k,
                    "month": v.ref_month,
                }
            )
    si, so = sum(inn[m] for m in v.window), sum(exp[m] for m in v.window)
    if v.complete and si > 0:
        neg = [m for m in v.window if exp[m] > inn[m]]
        out.append(
            {
                "title": say("insight.rate.title", rate=pct_pt((si - so) / si), period=period),
                "text": say(
                    "insight.rate.text",
                    inn=brl_pt(si),
                    out=brl_pt(so),
                    k=len(neg),
                    months=texts.many("word.months", len(v.window)),
                ),
                "scope": "net",
            }
        )
    if v.plans:
        left = sum((t - i) * e["cents"] for i, t, e in v.plans)
        out.append(
            {
                "title": say("insight.parts.title", left=brl_pt(left)),
                "text": texts.many(
                    "insight.parts.text",
                    len(v.plans),
                    month=brl_pt(sum(p[2]["cents"] for p in v.plans)),
                ),
                "scope": "plans",
                "month": max(p[2]["month"] for p in v.plans),
            }
        )
    rest = v.led["restated_closed_months"]
    if rest:
        causes: dict[str, int] = {}
        for r in rest:
            for k, n in r["causes"].items():
                causes[k] = causes.get(k, 0) + n

        def change(s: str) -> str:
            c = int(Decimal(s) * 100)
            return ("+" if c > 0 else "") + brl_pt(c) if c else say("insight.restated.same")

        def cause(k: str, n: int) -> str:
            rows = texts.many("word.rows", n)
            return say(CAUSES[k], x=rows) if k in CAUSES else "%s %s" % (rows, k)

        out.append(
            {
                "title": texts.many("insight.restated.title", len(rest)),
                "text": " ".join(
                    [
                        say(
                            "insight.restated.month",
                            month=cap(month_pt(r["month"])),
                            inn=change(r["inflow_change"]),
                            out=change(r["outflow_change"]),
                        )
                        for r in rest
                    ]
                    + [
                        say(
                            "insight.restated.why",
                            causes="; ".join(cause(k, n) for k, n in sorted(causes.items())),
                        )
                    ]
                ),
                "scope": None,
            }
        )
    return out


def page(v: View) -> Json:
    tot = {k: sum(v.series(k).values()) for k in ("in", "out")}
    return {
        "user": v.user,
        "cut": v.cut,
        "cuts": v.cuts,
        "ref_month": v.ref_month,
        "ref_complete": v.ref_month in v.complete,
        "earlier": len(v.earlier),
        "months": v.months,
        "partial": v.partial,
        "last_day": v.last_day,
        "lead": lead(v),
        "cards": cards(v),
        "unexplained": unexplained(v),
        "monthly": monthly(v),
        "subscriptions": subscriptions(v),
        "insights": insights(v),
        "questions": questions(v),
        "recurring": recurring(v),
        "requests": requests(v),
        "pending": " ".join(leftout.sentences(v.conn, v.cut)),
        "people": {
            d: any(e["label"] == "transfer_person" and e["direction"] == d for e in v.live)
            for d in ("in", "out")
        },
        "totals": dict(tot, rows=len(v.rows), first=v.months[0]),
    }


# ------------------------------------------------------------------------------------------ answers
def known_label(v: View, text: str, direction: str) -> str | None:
    """The category these words name exactly, in either language, or None. Raises Refused if it does
    not say what the money was for."""
    f = " ".join(pv.tokens(text))
    known = {
        " ".join(pv.tokens(texts.t(lang, "cat." + k))): k for lang in texts.LANGS for k in LABELS
    }
    known.update({k.replace("_", " "): k for k in jd.CATEGORIES})
    for c in v.cors:
        if c["kind"] == "reclassify" and c["params"]["label"] not in jd.CATEGORIES:
            known[" ".join(pv.tokens(v.label(c["params"]["label"])))] = c["params"]["label"]
    lab = known.get(f)
    if lab in OPEN:
        raise Refused(say("answer.not_a_purpose", label=v.label(lab)))
    if lab in jd.CATEGORIES and direction not in jd.CATEGORIES[lab][1].split():
        raise Refused(say("answer.wrong_way." + direction, label=v.label(lab)))
    return lab


def has_name(v: View, text: str) -> bool:
    return bool(names.holds_name(v.conn, v.rows, v.deny, v.cut, text))


def can_create(v: View, text: str) -> bool:
    """Letters only: digits would be dropped from the name, and the person would get a category they
    did not write. And nothing the local check reads as a name."""
    return _short(text) and not has_name(v, text)


def _short(text: str) -> bool:
    return (
        bool(corrections.LABEL.match(slug(text)))
        and len(text) <= 60
        and not re.search(r"[^\w\s-]|\d|_", text)
    )


def clean_answer(text: str) -> str:
    text = " ".join(str(text or "").split())
    if not text:
        raise Refused(say("answer.empty"))
    if len(text) > 1000 or pv.CPF_LIKE.search(text):
        raise Refused(say("answer.unfit"))
    return text


def decided(conn: sqlite3.Connection, rows: Sequence[Row]) -> dict[str, int]:
    """{ledger key: the correction that decides its label}, for rows resolved on this copy."""
    made = dict(conn.execute("SELECT id, correction FROM decisions WHERE correction IS NOT NULL"))
    return {e["key"]: made[e["decision"]] for e in rows if e["decision"] in made}


def later(store: sqlite3.Connection, since: str, keys: Sequence[str]) -> set[int]:
    """The corrections that decide any of these rows at a month from `since` on: a new answer is the
    latest word on the rows it covers there too, even when it is given with an earlier month on
    screen."""
    wanted, out = set(keys), set()
    for cut in sorted(
        {since}
        | {
            c["cut"]
            for c in dec.corrections(store, "9999")
            if c["cut"] >= since and c["kind"] == "reclassify"
        }
    ):
        ws = as_of(store, cut)
        try:
            _, rows, _ = report._at(ws, cut, "")
            out |= {c for k, c in decided(ws, rows).items() if k in wanted}
        finally:
            ws.close()
    return out


def target(store: sqlite3.Connection, v: View, r: str) -> tuple[Row, Json]:
    """What a question or an answer on the page stands for -> (a row, what a correction must cover):
    for a question, the payee's rows that are open; for an answer, the rows it decides. Those rows
    keep it whatever is decided later. Rows that arrive later follow it only while they are open or,
    for a changed answer, would have followed the answer it replaces. An answer given with an
    earlier month on screen takes from a later one only the rows it listed."""
    again = [e for e in v.rows if ref("review:" + e["dkey"]) == r]
    # a label to look at again: the answer takes its place for the whole payee, kept or changed
    if again:
        return again[0], {"key": again[0]["dkey"]}
    waits = far.groups(v).get(r)
    if waits:
        return waits[1][0], stretched.target(waits[1])
    g = [e for e in v.rows if ref(e["party"]) == r and e["label"] in OPEN and "beyond" not in e]
    old = None
    if not g:
        mine = {
            i
            for e in v.rows
            for i in [v.by.get(e["key"])]
            if i and r in (ref(e["party"]), ref("answer:%d" % i))
        }
        if len(mine) != 1:
            raise Refused(say("answer.gone"))
        old = mine.pop()
        g = [e for e in v.rows if v.by.get(e["key"]) == old]
    p = next((c["params"] for c in v.cors if c["id"] == old), {})
    # not a payee: the answer covers these rows only
    if "tx" in p or g[0]["dkey"].startswith(("label:", "row:")):
        return g[0], {"tx": sorted(e["key"] for e in g)}
    # the stored correction also keeps the rows it covers now (corrections._plan)
    out: Json = {"over": [old]} if old else {}
    if len({e["party"] for e in g}) == 1:
        out["party"] = g[0]["party"]
    return g[0], out if old else dict(out, open=True)


def answer(
    store: sqlite3.Connection, v: View, r: str, text: str, create: bool = False
) -> tuple[str, bool] | None:
    """Store an answer that is a category name as a typed `reclassify` given at the view's cut. ->
    (label, is it new), or None if the words name no category and the person did not ask for a new
    one."""
    text = clean_answer(text)
    if r in same_as(v):
        ask, _ = same_as(v)[r]
        if text not in ("yes", "no"):
            raise Refused(say("ask.same.only"))
        dec.add_correction(store, v.cut, *reworded.reply(ask, text == "yes", v.cors), None)
        return ask["label" if text == "yes" else "now"], False
    f, g = far.groups(v).get(r, (None, ()))
    if f and f["correction"] in v.themes:
        if text not in ("yes", "no"):
            raise Refused(say("ask.same.only"))
        dec.add_correction(store, v.cut, "theme_part", stretched.part(g, f, text == "yes"), None)
        return far.title(v, f["correction"]), False
    e, about = target(store, v, r)
    lab = known_label(v, text, e["direction"])
    if not lab and not create:
        return None
    if not lab:
        if not _short(text):
            raise Refused(say("answer.short_name"))
        if has_name(v, text):
            raise Refused(say("answer.person_name"))
        lab = slug(text)
    new = lab not in {x["label"] for x in v.rows} and lab not in jd.CATEGORIES
    # validated and built by the same code as the command line, on the copy that stops at this cut
    # (the code refuses a correction older than the store it is given to), then appended to the UI's
    # own store
    ws = as_of(store, v.cut)
    try:
        build(ws, v.cut)  # the copy's ledger was of the newest month
        corrections.correct(
            ws, corrections._ns(v.cut, text, correct="reclassify", label=lab, **about)
        )
        c = dec.corrections(ws, v.cut)[-1]
    except corrections.CorrectionError as x:
        raise Refused(say("answer.refused", why=x)) from x
    finally:
        ws.close()
    dec.add_correction(store, c["cut"], c["kind"], c["params"], text)
    return lab, new


# ----------------------------------------------------------------------- requests in plain language
def _last(conn: sqlite3.Connection, table: str) -> int:
    (n,) = conn.execute("SELECT COALESCE(MAX(id), 0) FROM %s" % table).fetchone()  # noqa: S608 - our own table names
    return int(n)


def token(conn: sqlite3.Connection, pid: int) -> str | None:
    """Ties a proposal's number to what it says, so number 1 of one person can never confirm number
    1 of another."""
    row = conn.execute(
        "SELECT cut, text, args FROM correction_proposals WHERE id=?", (pid,)
    ).fetchone()
    holder = conn.execute("SELECT sha256 FROM raw_responses ORDER BY id LIMIT 1").fetchone()[0]
    return ref("|".join(map(str, (pid, holder) + row))) if row else None


def propose(
    store: sqlite3.Connection,
    cut: str,
    text: str,
    client: llm.Caller | None,
    choices: Sequence[str] = (),
    about: Json | None = None,
    questions: bool = False,
    turns: Sequence[Json] = (),
    chosen: dict[str, str] | None = None,
    again: bool = False,
    kept: reuse.Kept | None = None,
) -> Json:
    """corrections.propose on a copy that stops at the cut; then the model call and the proposal go
    to the UI's own store, even when the reply was refused, so every prompt and its cost stay on
    record. Returns the engine's reply."""
    corrections._proposals(store)
    ws, basis = as_of(store, cut), _last(store, "corrections")
    try:
        calls, props = _last(ws, "llm_calls"), _last(ws, "correction_proposals")
        try:
            r = corrections.propose(
                ws,
                cut,
                text,
                client,
                choices,
                about=about,
                questions=questions,
                turns=turns,
                chosen=chosen,
                again=again,
                kept=kept,
                labels=[
                    c["params"]["label"]
                    for c in dec.corrections(store, "9999")
                    if c["kind"] == "reclassify"
                ],
            )
        finally:
            ids: dict[int, int | None] = {}
            for row in ws.execute(
                "SELECT * FROM llm_calls WHERE id>? ORDER BY id", (calls,)
            ).fetchall():
                marks = ",?" * (len(row) - 1)
                ids[row[0]] = store.execute(
                    "INSERT INTO llm_calls VALUES (NULL%s)" % marks,  # noqa: S608 - question marks only
                    row[1:],
                ).lastrowid
            for row in ws.execute(
                "SELECT * FROM correction_proposals WHERE id>? ORDER BY id", (props,)
            ).fetchall():
                marks = ",?" * (len(row) - 1)
                cur = store.execute(
                    "INSERT INTO correction_proposals VALUES (NULL%s)" % marks,  # noqa: S608 - question marks only
                    row[1:-1] + (ids.get(row[-1]),),
                )
                pid = cast("int", cur.lastrowid)  # an INSERT always sets it
                _basis(store, pid, basis)
            store.commit()
        if r["status"] in ("question", "no_answer", "unclear", "help"):
            r = dict(r, id=pid)
        if r["status"] == "proposed":
            r = dict(r, id=pid, token=token(store, pid))
        return r
    finally:
        ws.close()


ANSWER_FIELDS = '["question", "facts"]'  # what the call that words an answer carries


def suggest(store: sqlite3.Connection, cut: str, text: str, shown: str, pid: int, p: Json) -> int:
    """Keep a view that fits a question as a pending proposal, confirmed or discarded like any
    other. -> its number"""
    cur = store.execute(
        "INSERT INTO correction_proposals (cut, text, proposal, args, status, llm_call) SELECT "
        "?,?,?,?,?, llm_call FROM correction_proposals WHERE id=?",
        (
            cut,
            text,
            json.dumps({"suggested_by": "code", "question": pid}),
            json.dumps(
                dict(
                    vars(corrections._ns(cut, text, correct="view", view=p)),
                    shown=shown,
                    basis=_last(store, "corrections"),
                ),
                sort_keys=True,
            ),
            "proposed",
            pid,
        ),
    )
    store.commit()
    return cast("int", cur.lastrowid)  # an INSERT always sets it


def _basis(
    store: sqlite3.Connection, pid: int, basis: int, rows: Sequence[str] | None = None
) -> None:
    """Note on a pending proposal the last correction, of any month, that its preview knew about,
    and the rows it is about."""
    (args,) = store.execute("SELECT args FROM correction_proposals WHERE id=?", (pid,)).fetchone()
    if args:
        store.execute(
            "UPDATE correction_proposals SET args=? WHERE id=?",
            (
                json.dumps(
                    dict(json.loads(args), basis=basis, **({"rows": rows} if rows else {})),
                    sort_keys=True,
                ),
                pid,
            ),
        )


def confirm(store: sqlite3.Connection, pid: int, tok: str) -> tuple[str, Json | None]:
    """Confirm on a copy that stops at the proposal's own cut, then append the correction to the
    UI's store. -> (its cut, None), or, if any correction was stored since the preview, (its cut,
    the new preview): nothing applied."""
    corrections._proposals(store)
    row = store.execute(
        "SELECT cut, text, status, args FROM correction_proposals WHERE id=?", (pid,)
    ).fetchone()
    if not row or token(store, pid) != tok:
        raise Refused(say("proposal.not_yours"))
    if row[2] != "proposed":
        raise Refused(
            say(
                "proposal.already."
                + (row[2] if row[2] in ("confirmed", "discarded") else "refused")
            )
        )
    args, basis = json.loads(row[3]), _last(store, "corrections")
    # the rows asked about may have newer answers
    if args.get("basis") != basis and (args.get("open") or args.get("over")):
        _basis(store, pid, args.get("basis"), args.get("keys"))
        store.commit()
    ws = as_of(store, row[0])
    try:
        if args.get("basis") != basis:
            r = corrections.refresh(ws, pid)
            if r["status"] != "changed":
                raise Refused(r["reason"][:1].upper() + r["reason"][1:])
            _basis(store, pid, basis)
            store.commit()
            return row[0], dict(r, token=token(store, pid))
        r = corrections.confirm(ws, pid, checked=True)
        if r["status"] != "confirmed":
            raise Refused(r["reason"][:1].upper() + r["reason"][1:])
        c = dec.corrections(ws, row[0])[-1]
    finally:
        ws.close()
    # committed with the next line
    store.execute("UPDATE correction_proposals SET status='confirmed' WHERE id=?", (pid,))
    dec.add_correction(store, c["cut"], c["kind"], c["params"], row[1])
    return row[0], None


def discard(store: sqlite3.Connection, pid: int, tok: str) -> None:
    corrections._proposals(store)
    if token(store, pid) != tok or corrections.discard(store, pid)["status"] != "discarded":
        raise Refused(say("proposal.not_pending"))


def join(xs: Sequence[str], last: str) -> str:
    return last.join(x for x in (", ".join(xs[:-1]), xs[-1]) if x) if xs else ""


def payee_names(rows: Iterable[Row], every: Iterable[Row]) -> dict[str, str]:
    """{decision key: the payee's name} of the rows. Where the bank only wrote the means of payment
    ("Pix"), the name the same payee has in another of its rows."""

    def bare(name: str) -> bool:
        return all(t in pv.SAFE for t in pv.tokens(name))

    known: dict[str, str] = {}
    for e in every:
        if not e["dkey"].startswith("row:") and not bare(e["name"]):
            known.setdefault(e["party"], e["name"])
    return {
        e["dkey"]: name_pt(
            known.get(e["party"], e["name"]) if bare(e["name"]) else e["name"], e["dkey"]
        )
        for e in rows
    }


def type_pt(t: str | None) -> str:
    return type_name(t) if t else say("type.unnamed")


def limits(v: View, p: Json, hit: Sequence[Row]) -> str:
    """ "por PIX, a partir de R$ 100,00": what narrows a correction about a payee, or nothing."""
    # a changed answer
    while p.get("over") and not p.get("open") and not set(p) & {"type", "min_cents", "max_cents"}:
        # keeps the limits of the first one
        p = next((c["params"] for c in v.cors if c["id"] == p["over"][0]), {})
    out = []
    if (
        "type" in p
        or "key" in p
        and any(e["party"] == jd.party_key(p["key"]) and e["dkey"] != p["key"] for e in v.rows)
    ):
        out.append(
            say(
                "limit.only",
                types=texts.join(sorted({type_pt(e["tx_type"]) for e in hit}), "word.and"),
            )
        )
    return ", ".join(
        out
        + [
            say(w, value=brl_pt(p[k]))
            for k, w in (("min_cents", "limit.min"), ("max_cents", "limit.max"))
            if p.get(k)
        ]
    )


def day_long(d: str) -> str:
    return texts.date(texts.now(), d)


def days_of_week(days: Sequence[int]) -> str:
    """When, in words: "on weekends", "on Fridays and Saturdays"."""
    whole = {(5, 6): "weekend", (0, 1, 2, 3, 4): "work"}.get(tuple(days))
    return (
        say("week." + whole)
        if whole
        else texts.join([say("week.%d" % n) for n in days], "word.and")
    )


def days_note(v: View, p: Json, keys: Set[str], given: str | None = None) -> list[str]:
    """What to know of a range of days: which day was used for how many rows, the days without data,
    the difference from a month's total and, for a view given at an earlier cut, the rows that
    arrived for those days since."""
    hit = [e for e in v.rows if e["key"] in keys]
    posted = sum(1 for e in hit if e["by_posting"])
    out = (
        [say("days.guessed", a=day_long(p["first_day"]), b=day_long(p["last_day"]))]
        if p.get("guessed")
        else []
    )
    if hit:
        out.append(
            texts.many("days.bought", len(hit) - posted)
            + (texts.many("days.posted", posted) if posted else "")
            + "."
        )
    first = min([e["day"] for e in v.rows] or [v.cut])
    if p.get("first_day", first) < first or p.get("last_day", "") > v.last_day:
        out.append(say("days.no_data", a=day_long(first), b=day_long(v.last_day)))
    if any(e["kind"] == "card" for e in hit):
        out.append(say("days.not_the_month"))
    if given:
        seen = dict(v.conn.execute("SELECT key, first_seen FROM ledger_entries"))
        late = sum(1 for e in hit if (seen.get(e["key"]) or "") > given)
        if late:
            out.append(texts.many("days.late", late, month=month_pt(given[:7])))
    return out


def likely_rows(v: View, p: Json) -> list[Row]:
    """The rows not confirmed that a view of these categories would show if the model is right."""
    if not p.get("labels"):
        return []
    keys = set(v.view(dict(p, labels=[jd.NOT_CONFIRMED, jd.MOVE_NOT_CONFIRMED]))["rows"])
    return [e for e in v.live if e.get("likely") in p["labels"] and e["key"] in keys]


def likely_note(v: View, p: Json) -> str:
    """What may belong to these categories but is not confirmed, as a sentence, or nothing."""
    g = likely_rows(v, p)
    return (
        say(
            "view.likely",
            value=brl_pt(sum(e["cents"] for e in g)),
            labels=texts.join([v.label(k) for k in sorted({e["likely"] for e in g})], "word.and"),
        )
        if g
        else ""
    )


def notes(v: View, p: Json, keys: Set[str], given: str | None = None) -> list[str]:
    """The sentences a view needs beside its filter: on a range of days, on one-off payments, on
    guesses left out."""
    guess = likely_note(v, p)
    return (
        ([guess] if guess else [])
        + (days_note(v, p, keys, given) if {"first_day", "weekdays"} & set(p) else [])
        + ([say("view.one_off")] if p.get("one_off") else [])
    )


def which_facts(hit: Sequence[Row]) -> str:
    """How a payee or category is told from the others offered beside it: rows, money each way, the
    last date."""

    def way(d: str) -> str:
        return brl_pt(sum(e["cents"] for e in hit if e["direction"] == d))

    return say(
        "which.facts",
        rows=texts.many("word.rows", len(hit)),
        inn=way("in"),
        out=way("out"),
        date=texts.date(texts.now(), max(e["date"] for e in hit)),
    )


def filter_pt(v: View, kind: str, p: Json) -> str:
    """The stored filter of a view, or the words and codes of a theme, written from the spec and not
    by the model."""

    def words(ws: Sequence[str]) -> str:
        return "“%s”" % " ".join(
            say("name.hidden")
            if t not in names.COMMON and t not in pv.SAFE and (t in pv.NAMES or t in v.deny)
            else t
            for t in ws
        )

    def codes(cs: Sequence[str]) -> str:
        return say(
            "filter.codes",
            codes=texts.join(
                ["%s (%s)" % (c, v.label(jd.MCC[c])) if c in jd.MCC else c for c in cs], "word.or"
            ),
        )

    def payees(pick: Callable[..., Any]) -> str:
        hit = [e for e in v.rows if pick(e)]
        part = {e["party"] for e in v.rows if not pick(e)}
        ways: dict[str, set[str]] = {}
        for e in hit:
            ways.setdefault(e["party"], set()).add(type_pt(e["tx_type"]))
        # everything of a payee paid in several ways is the payee, whatever the means
        whole = {x for x, types in ways.items() if len(types) > 1 and x not in part}
        called = payee_names(hit, v.rows)
        seen = sorted(
            {
                called[e["dkey"]] + ("" if e["party"] in whole else " (%s)" % type_pt(e["tx_type"]))
                for e in hit
            }
        )
        return texts.join(seen, "word.or") or say("filter.no_payee")

    if kind == "track":
        said = [words(q["words"]) for q in p["any"] if "words" in q]
        other = [
            codes(q["mcc"])
            if "mcc" in q
            else say("filter.paid_to", names=payees(lambda e, q=q: jd.matches(q, e)))
            for q in p["any"]
            if "words" not in q
        ]
        parts = (
            [say("filter.words_in", words=texts.join(said, "word.or"))] if said else []
        ) + other
        return say(
            "filter.out_with" if said else "filter.out_only",
            what=(", %s " % say("word.or")).join(parts),
        )
    out = [say("filter." + p["direction"])]
    out.append(
        say(
            "filter.label.one" if len(p["labels"]) == 1 else "filter.label.other",
            labels=texts.join([v.label(x) for x in p["labels"]], "word.or"),
        )
        if "labels" in p
        else say("filter.all_labels")
    )
    if p.get("one_off"):
        out.append(say("filter.one_off"))
    if "keys" in p:
        out.append(say("filter.payee", names=payees(lambda e: e["dkey"] in p["keys"])))
    if "words" in p:
        out.append(say("filter.words", words=texts.join([words(w) for w in p["words"]], "word.or")))
    if "mcc" in p:
        out.append(codes(p["mcc"]))
    if "type" in p:
        out.append(say("limit.only", types=type_pt(p["type"])))
    lo, hi = p.get("min_cents"), p.get("max_cents")
    out.append(
        say("filter.between", a=brl_pt(lo), b=brl_pt(hi))
        if lo is not None and hi is not None
        else say("limit.min", value=brl_pt(lo))
        if lo is not None
        else say("limit.max", value=brl_pt(hi))
        if hi is not None
        else say("filter.any_value")
    )
    a, b = p.get("from"), p.get("to")
    out.append(
        say("filter.between", a=day_long(p["first_day"]), b=day_long(p["last_day"]))
        if "first_day" in p
        else say("filter.between", a=month_pt(a), b=month_pt(b))
        if a and b
        else say("filter.since", a=month_pt(a))
        if a
        else say("filter.until", b=month_pt(b))
        if b
        else say("filter.all_months")
    )
    if "weekdays" in p:
        out.append(say("limit.only", types=days_of_week(p["weekdays"])))
    return "; ".join(out)


def what(v: View, kind: str, p: Json, hit: Sequence[Row]) -> tuple[str, str]:
    """(heading, sentence) saying what a correction does, for the person. hit: the rows it
    covers."""
    n, total = texts.many("word.rows", len(hit)), brl_pt(sum(e["cents"] for e in hit))
    seen = []
    for e in hit:
        nm = name_pt(e["name"], e["dkey"])
        if nm not in seen:
            seen.append(nm)
    who_ = ", ".join(seen[:3])
    if len(seen) > 3:
        who_ = say("name.more", names=who_, n=len(seen) - 3)
    only = say("change.only.one" if len(hit) == 1 else "change.only.other")
    if kind == "reclassify":
        lim, ways = limits(v, p, hit), {e["direction"] for e in hit}
        text = say(
            "change.label.%s" % ("both" if len(ways) > 1 else "in" if "in" in ways else "out"),
            rows=n,
            total=total,
        )
        follow = say(
            "change.next",
            which=" " + say("change.which.open")
            if p.get("open")
            else " " + say("change.which.over")
            if "over" in p
            else "",
            how=say("change.how.limit") if lim else say("change.how.any") if "party" in p else "",
        )
        return say("change.label", names=who_, label=v.label(p["label"])), "%s%s. %s" % (
            text,
            ", " + lim if lim else "",
            only if "tx" in p else follow,
        )
    if kind == "spread":
        at = spread_starts(p, hit, v.cut) if p.get("start") else []
        said = [
            say(
                "change.spread.from",
                rows=n,
                total=total,
                month=texts.join([month_pt(m) for m in at], "word.and"),
            )
            if at
            else say("change.spread.text", rows=n, total=total)
        ]
        if at and at != [p["start"]]:
            said.append(say("change.spread.not_before", month=month_pt(p["start"])))
        if any(
            m > v.cm
            for e in hit
            for m, _ in placed(e, [{"id": 0, "cut": v.cut, "kind": kind, "params": p}])[0]
        ):
            said.append(say("change.spread.later", month=month_pt(v.cm)))
        return say("change.spread", names=who_, n=p["months"]), " ".join(
            said + ([only] if "tx" in p else [])
        )
    if kind == "cancel":
        return say("change.cancel", names=who_), say(
            "change.cancel.text", value=brl_pt(hit[0]["cents"])
        )
    if kind == "track":
        return say("change.track", theme=theme_pt(p["theme"])), say(
            "change.track.text", rows=n, total=total
        )
    if "first_day" in p:
        return say("change.view", title=scrub(p["title"])), " ".join(
            [
                say(
                    "change.view.days",
                    rows=n,
                    first=day_long(p["first_day"]),
                    last=day_long(p["last_day"]),
                )
            ]
            + notes(v, p, {e["key"] for e in hit})
        )
    a, b = view_period(p, v.months[0])
    return say("change.view", title=scrub(p["title"])), " ".join(
        [
            say("change.view.ends", rows=n, first=month_pt(a), last=month_pt(b))
            if b
            else say("change.view.text", rows=n, first=month_pt(a))
        ]
        + notes(v, p, set())
    )


TOLERANCE = (
    10  # %: months count as about equal while the highest is at most this much above the lowest
)
ENOUGH = 3  # complete months that must be about equal before the page projects anything


def stats(v: View, p: Json) -> Json:
    """The months of a view's filter and what plain arithmetic says of them. Money in cents. A month
    with missing days is marked and left out of every average. The projection is the recent average
    carried on, or a reason not to give one."""
    q = {k: x for k, x in p.items() if k not in ("share_of", "display", "ahead")}
    x = v.view(dict(q, title="", group_by="month", measure="sum"))
    ser = {g["group"]: int(Decimal(g["value"] or 0) * 100) for g in x["groups"]}
    comp = [m for m in sorted(ser) if m in v.complete]
    run: list[str] = []
    for m in reversed(comp):
        vals = [ser[k] for k in run + [m]]
        if min(vals) <= 0 or 100 * max(vals) > (100 + TOLERANCE) * min(vals):
            break
        run.insert(0, m)

    def spread(ms: Sequence[str]) -> Decimal | None:
        lo, hi = (min(ser[m] for m in ms), max(ser[m] for m in ms)) if ms else (0, 0)
        return Decimal(hi - lo) / lo if lo > 0 else None

    recent = run if len(run) >= ENOUGH else comp[-ENOUGH:]
    why = None
    if p.get("to", "9999") < (v.complete or [v.cm])[-1]:
        why = say("trend.ends")
    elif len(comp) < ENOUGH:
        why = (
            texts.many("trend.few", len(comp), need=ENOUGH)
            if comp
            else say("trend.none", need=ENOUGH)
        )
    elif len(run) < ENOUGH:
        why = (
            say("trend.varies", n=ENOUGH, limit=TOLERANCE)
            if any(ser[m] for m in comp[-ENOUGH:])
            else say("trend.nothing", n=ENOUGH)
        )
    return {
        "series": ser,
        "complete": comp,
        "stable": run,
        "recent": recent,
        "level": v.avg(ser, recent) if recent else None,
        "average": v.avg(ser, comp) if comp else None,
        "why": why,
        "spread": spread(run),
        "last_spread": spread(comp[-ENOUGH:]),
        "keys": x["rows"],
        "left": x["internal_moves_left_out"],
    }


def trend(v: View, p: Json, s: Json | None = None) -> Json:
    """The `trend` display of a monthly view: real months, the recent average, and the projection
    kept apart from them."""
    s = s or stats(v, p)
    return {
        "months": [
            {"m": m, "cents": c, "partial": v.partial.get(m)}
            for m, c in sorted(s["series"].items())
        ],
        "level": s["level"],
        "n": len(s["recent"]),
        "first": s["recent"][0] if s["recent"] else None,
        "last": s["recent"][-1] if s["recent"] else None,
        "why": s["why"],
        "tolerance": TOLERANCE,
        "spread": None if s["spread"] is None else pct_pt(s["spread"]),
        "ahead": []
        if s["why"]
        else [_add_months(v.cm, i) for i in range(1, min(p.get("ahead", 6), 12) + 1)],
    }


def block(v: View, kind: str, p: Json, cid: int | None = None) -> Json:
    """Values by group of a view, or by month of a theme. Money in cents; a count is a plain
    number."""
    if kind == "track":
        by: dict[str, int] = {}
        rows = [
            e
            for e in v.live
            if (
                e["key"] in v.themes[cid][0]
                if cid
                else e["direction"] == "out" and any(jd.matches(q, e) for q in p["any"])
            )
        ]
        for e in rows:
            by[e["month"]] = by.get(e["month"], 0) + e["cents"]
        return {
            "title": theme_pt(p["theme"]),
            "filter": filter_pt(v, kind, p),
            "about": say("view.theme"),
            "money": True,
            "share": None,
            "left": None,
            "groups": [
                {"name": cap(month_pt(m)), "value": c, "share": None} for m, c in sorted(by.items())
            ],
            "total": sum(by.values()),
            "rows": len(rows),
        }
    x, money = v.view(p), p["measure"] != "count"

    def val(a: Any) -> Any:
        return None if a is None else int(Decimal(a) * 100) if money else a

    names_of: dict[str, Callable[[str], str]] = {
        "month": lambda g: cap(month_pt(g)),
        "category": v.label,
        "payee": name_pt,
        "type": type_name,
    }
    name = names_of[p["group_by"]]
    left = x["internal_moves_left_out"]
    about = say(
        "view.about",
        way=say("view.way." + p["direction"]),
        measure=say("view.measure." + p["measure"]),
        group=say("view.group." + p["group_by"]),
    )
    return {
        "title": scrub(p["title"]),
        "filter": filter_pt(v, kind, p),
        "money": money,
        "average": p["measure"] == "average",
        "rows": len(x["rows"]),
        "total": val(x["total"]),
        "about": say("view.about.share_" + p["share_of"], about=about)
        if p.get("share_of")
        else about,
        "trend": trend(v, p) if p.get("display") == "trend" else None,
        "share": x.get("total_share"),
        "shares": bool(p.get("share_of")),
        "left": say(
            "view.left",
            moves=texts.many("word.moves", left["rows"]),
            value=brl_pt(int(Decimal(left["value"]) * 100)),
        )
        if left["rows"]
        else None,
        "groups": [
            {"name": name(g["group"]), "value": val(g["value"]), "share": g.get("share")}
            for g in x["groups"]
        ],
    }


def replaces(v: View, store: sqlite3.Connection, hit: Sequence[Row]) -> str:
    """The person's earlier answers, of any month, that decide some of these rows and would no
    longer."""
    ids = {v.by[e["key"]] for e in hit if e["key"] in v.by}
    if v.later:
        ids |= later(store, v.cut, [e["key"] for e in hit])
    return texts.join(
        [
            say(
                "change.replaces", label=v.label(c["params"]["label"]), month=month_pt(c["cut"][:7])
            )
            for c in dec.corrections(store, "9999")
            if c["id"] in ids
        ],
        "word.and",
    )


def moves(v: View, hit: Sequence[Row], label: str) -> str:
    """The sentence a person must see before rows that already had a category get another."""
    by = corrections.moved(hit, label)
    n = sum(x[1] for x in by)
    return (
        texts.many(
            "change.moves",
            n,
            list=(";%s " % (" " + say("word.and"))).join(
                x for x in ("; ".join(p[:-1]), p[-1]) if x
            ),
        )
        if n
        and (
            p := [
                say("change.moves.item", n=k, label=v.label(x), value=brl_pt(c)) for x, k, c in by
            ]
        )
        else ""
    )


def reply_json(v: View, r: Json, store: sqlite3.Connection) -> Json:
    """An engine reply as the page gets it: masked names, opaque refs, no ledger key."""
    if r["status"] == "which_one":
        return {
            "status": "which_one",
            "question": say("which.question", mention=r["mention"]),
            "candidates": [
                {
                    "choice": c["choice"],
                    "name": say("which.holder") if c["choice"] == "Holder" else name_pt(c["name"]),
                    "facts": say(
                        "which.facts",
                        rows=texts.many("word.rows", c["rows"]),
                        inn=brl_pt(int(Decimal(c["total_in"] or "0") * 100)),
                        out=brl_pt(int(Decimal(c["total_out"] or "0") * 100)),
                        date=texts.date(texts.now(), c["last_date"]),
                    )
                    if c["rows"]
                    else say("which.own"),
                }
                for c in r["candidates"]
            ],
        }
    if r["status"] == "refused":
        return {"status": "refused", "code": r["code"], "reason": sentence(r["reason"])}
    by_key = {e["key"]: e for e in v.rows}
    hit = [by_key[k] for k in r["keys"] if k in by_key]
    head, text = what(v, r["kind"], r["params"], hit)
    pre, lines = r["preview"], []

    def num(x: str) -> int:
        return int(Decimal(x) * 100)

    for k, t in (("inflow", say("change.total.in")), ("outflow", say("change.total.out"))):
        a, b = (
            num(pre[w][k + "_without_internal_moves"]) for w in ("totals_before", "totals_after")
        )
        lines.append({"name": t, "before": a, "after": b})
    lines += [
        {"name": v.label(c["label"]), "before": num(c["before"]), "after": num(c["after"])}
        for c in pre["categories"]
    ]
    if r["kind"] == "spread":
        lines += [
            {
                "name": say(
                    "change.in_month", label=v.label(c["label"]), month=month_pt(c["month"])
                ),
                "before": num(c["before"]),
                "after": num(c["after"]),
            }
            for c in pre["months"]
        ]
    shown = sorted(hit, key=lambda e: (-e["cents"], e["date"], e["key"]))[:30]
    return {
        "status": "proposed",
        "id": r["id"],
        "token": r["token"],
        "kind": r["kind"],
        "cut": v.cut,
        "changed": r["status"] == "changed",
        "replaces": replaces(v, store, hit) if r["kind"] == "reclassify" else "",
        "moves": moves(v, hit, r["params"]["label"]) if r["kind"] == "reclassify" else "",
        "title": head,
        "text": text,
        "new": r["kind"] == "reclassify"
        and r["params"]["label"] not in jd.CATEGORIES
        and r["params"]["label"] not in {e["label"] for e in v.rows},
        "lines": lines,
        "rows_total": len(hit),
        "rows": [row_json(v, e, e["cents"]) for e in shown],
        "block": block(v, r["kind"], r["params"]) if r["kind"] in ("view", "track") else None,
    }


def examples(v: View) -> list[str]:
    """Two or three things to type that this person's data can answer, built from it."""
    out: list[str] = []
    by: dict[str, int] = {}
    for e, m, c in v.parts:
        if (
            e["direction"] == "out"
            and e["label"] in jd.CATEGORIES
            and e["label"] not in OPEN
            and m in v.window
        ):
            by[e["label"]] = by.get(e["label"], 0) + c
    top = sorted(by, key=lambda k: (-by[k], k))
    flat = next(
        (k for k in top[:8] if not stats(v, {"direction": "out", "labels": [k]})["why"]), None
    )
    if flat:
        out.append(say("example.ahead", label=v.label(flat).lower()))
    elif top:
        out.append(say("example.rising", label=v.label(top[0]).lower()))
    out.append(say("example.most", month=month_pt(v.ref_month)))
    if v.plans:
        out.append(say("example.parts"))
    elif len(top) > 1:
        out.append(
            say("example.by_month", label=v.label(next(k for k in top if k != flat)).lower())
        )
    return out[:3]


def requests(v: View) -> Json:
    """Corrections in force that are not answers, the views and themes, and what the requests typed
    here cost."""
    others, blocks = [], []
    by_key = {e["key"]: e for e in v.rows}
    for c in v.cors:
        p, text = c["params"], v.texts.get(c["id"]) or ""
        if c["kind"] in ("view", "track"):
            notes_ = (
                notes(v, p, set(v.view(p)["rows"]), c["cut"])
                if c["kind"] == "view"
                else [far.note(v, c["id"])]
            )
            blocks.append(
                dict(
                    block(v, c["kind"], p, c["id"]),
                    text=text,
                    cut=c["cut"],
                    notes=" ".join(notes_),
                    scope="%s:%d" % ("view" if c["kind"] == "view" else "theme", c["id"]),
                )
            )
        elif c["kind"] in ("spread", "cancel"):
            hit = (
                [by_key[k] for k in p["tx"] if k in by_key]
                if c["kind"] == "cancel"
                else [e for e in v.rows if jd.matches(p, e)]
            )
            if hit:
                head, t = what(v, c["kind"], p, hit)
                others.append({"title": head, "what": t, "text": text, "cut": c["cut"]})
    return {"others": others, "views": blocks, "examples": examples(v)}
