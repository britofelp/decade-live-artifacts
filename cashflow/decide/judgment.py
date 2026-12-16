"""Judgment layer: decision keys, rules, the Haiku -> Sonnet cascade, replay. Follows D-001
(accepted 2026-12-14).

Key, from the row alone (never from order or other rows), for every counted (posted, non-mirror)
row:
  id:<hash>|type|dir           structured counterparty id present (account rows)
  desc:<hash>|type|dir         account row without id: words of the descriptor, digits dropped
  merchant:<hash>|mcc|type|dir card row with a merchant descriptor
  label:<text>|mcc|type|dir    card row whose descriptor is a generic category label. A class, NOT a
  payee: it can
                               carry a category, but a correction on it is refused (it would hit
                               unrelated payees)
  row:<hash>                   nothing identifies the payee ("Pix", no id; generic label without
  MCC): never merged
  fx|dir, loan_release         FX operations and unmatched loan releases
  tx:<ledger key>              a user decision on one transaction; outranks the decision on the
  row's key
Order for a key: user correction, stored decision, rule, Haiku in batches, Sonnet for items Haiku is
unsure of, else `unknown` with a reason. A stored decision is replayed; it is superseded only by the
user, or by new evidence that the counterparty is the account holder (the bank labels a transfer
with that id "mesmo titular"). Transfers to or from a person are `transfer_person`: the rule never
asserts rent, loan or family.
"""

from __future__ import annotations

import json
import sqlite3
import statistics
from collections.abc import Collection, Sequence
from typing import Any, TypedDict, cast

from cashflow.decide import decisions as dec
from cashflow.decide import privacy as pv
from cashflow.decide import reworded, stretched
from cashflow.llm import BudgetExceeded, Client

Item = dict[str, Any]  # one group as the model sees it: plain JSON, optional fields left out


class _Ledger(TypedDict):
    key: str
    kind: str  # account, card, fx_op or loan_release
    date: str
    month: str
    direction: str
    cents: int
    tx_type: str | None
    descriptor: str | None
    cp_id: str | None
    cp_person: str | None
    mcc: str | None
    fx_check: str | None
    raw_id: int | None
    dkey: str  # its decision key
    was: Sequence[str]  # keys the same transaction had before


class Row(_Ledger, total=False):
    """One counted ledger row. resolve() adds the last four."""

    name: str  # masked
    label: str
    decision: int | None
    source: str
    day: str  # when it was bought or paid, if the bank says; else the day it was posted
    by_posting: bool  # the day is the one it was posted
    guess: bool  # the model said so at medium confidence
    large: bool  # and its payee's money is large: see unsure
    likely: str  # the label behind a "not confirmed" one
    beyond: stretched.Far  # far from what the rule that covers it has settled: see stretched
    party: str  # the payee as the page groups it, set by its View
    same_as: Asked  # open until the person says if this is a payment corrected before (reworded)


class Asked(TypedDict):
    """A question about a payee: is it the one a correction was about, in new words?"""

    party: str
    old: str
    correction: int
    label: str  # what the correction says
    now: str  # what the rules or the model say of the new one


class Relabel(TypedDict):
    id: int | None  # None for one that is tried and not stored
    cut: str
    params: dec.Params


Keyed = tuple[str, list[Row]]  # a decision key and its rows

CATEGORIES = {  # label: (meaning, directions allowed)
    "salary": ("payroll", "in"),
    "investment_yield": ("interest, dividends, yield received", "in"),
    "refund_cashback": ("refund, chargeback or cashback", "in"),
    "other_income": ("other money in from a company with a clear purpose", "in"),
    "transfer_person": ("transfer with a person; purpose not stated", "in out"),
    "own_transfer": ("between the holder's own accounts", "in out"),
    "investment_move": ("money put into or taken out of investments", "in out"),
    "card_bill": ("card bill payment that matched no bill in the data", "out"),
    "fx_remittance": ("currency exchange operation", "in out"),
    "loan_payment": ("loan or financing instalment", "out"),
    "housing": ("rent, condominium, home repair", "out"),
    "utilities_telecom": ("power, water, gas, phone, internet", "out"),
    "groceries": ("supermarket, bakery, convenience food", "out"),
    "restaurants": ("restaurants, bars, delivery", "out"),
    "transport": ("taxi, apps, fuel, parking, tolls, public transport, vehicle costs", "out"),
    "travel": ("airlines, hotels, agencies, car rental", "out"),
    "health": ("pharmacy, doctors, hospitals", "out"),
    "education": ("schools, courses", "out"),
    "shopping": ("goods: clothes, electronics, home, gifts, books, pet shops", "out"),
    "leisure_subscriptions": ("entertainment, sport, streaming, software, digital goods", "out"),
    "services": ("personal and professional services", "out"),
    "insurance": ("insurance premiums", "out"),
    "taxes_fees": ("taxes, bank fees, interest charged, card fees, IOF", "out"),
    "cash": ("cash withdrawal or deposit", "in out"),
    "unknown": ("not determinable from the evidence", "in out"),
}
# what a large guess is shown under, with its likely label beside it (unsure): never stored, and
# never offered to the model
NOT_CONFIRMED, MOVE_NOT_CONFIRMED = "not_confirmed", "move_not_confirmed"
# moves, not income or spending
INTERNAL = (
    "own_transfer",
    "investment_move",
    "card_bill",
    "fx_remittance",
    MOVE_NOT_CONFIRMED,
)
TRANSFER_TYPES = ("PIX", "TED", "DOC", "TRANSFERENCIA_MESMA_INSTITUICAO", "DEPOSITO")
VAGUE_CARD = {"", "outros", "comercio", "compra", "pagamento", "servico", "servicos"}
BATCH = 40
INCOME_TYPES = {"FOLHA_PAGAMENTO": "salary", "PORTABILIDADE_SALARIO": "salary"}


def _mcc_table() -> dict[str, str]:
    t = {}
    for label, spec in {
        "groceries": "5411 5422 5441 5451 5462 5499",
        "restaurants": "5811-5814",
        "transport": "4111 4112 4121 4131 4784 5511 5521 5531-5533 5541 5542 5571 7523 7531 7534 "
        "7535 7538 7542 7549",
        "travel": "3000-3350 3351-3441 3501-3999 4411 4511 4582 4722 7011 7012 7512 7513",
        "utilities_telecom": "4812 4814 4816 4899 4900",
        "health": "4119 5047 5122 5912 5975 5976 8011 8021 8031 8041-8043 8049 8050 8062 8071 8099",
        "education": "8211 8220 8241 8244 8249 8299 8351",
        "shopping": "5200 5211 5231 5251 5261 5300 5309-5311 5331 5399 5611 5621 5631 5641 5651 "
        "5655 5661 5681 5691 5697-5699 5712-5714 5718 5719 5722 5732-5735 5921 5931 "
        "5932 5937 5940-5950 5970-5973 5977 5978 5992-5995",
        "leisure_subscriptions": "5815-5818 5968 7372 7829 7832 7841 7911 7922 7929 7932 7933 "
        "7941 7991-7999",
        "services": "742 7210 7211 7216 7217 7221 7230 7251 7296-7298",
        "insurance": "5960 6300",
        "taxes_fees": "9211 9222 9311",
        "cash": "6010 6011",
    }.items():
        for part in spec.split():
            lo, _, hi = part.partition("-")
            for m in range(int(lo), int(hi or lo) + 1):
                t[str(m)] = label
    return t


MCC = _mcc_table()

SYSTEM = """You label groups of bank transactions from Brazil for a cashflow report. Each item is one group with one counterparty or merchant type. Descriptors are in Portuguese; names of people have been removed on purpose, and "name_withheld" means you must judge from the other fields only.
Use exactly one label from this list, and only labels whose direction fits the item:
%s
Confidence: "high" when the descriptor or MCC settles it, "medium" when it is the most likely reading, "low" when you would be guessing. Use "unknown" when the fields do not say what the money was for: a visible unknown is better than a wrong label. Never infer rent, loan or family from amounts or timing.
Reply with JSON only, no prose and no code fence: {"items":[{"i":<item number>,"label":"<label>","confidence":"high|medium|low","reason":"<at most 12 words>"}]} with every item exactly once.""" % "\n".join(  # noqa: E501 - prompt text as sent
    "- %s (%s): %s" % (k, d.replace(" ", "/"), m) for k, (m, d) in CATEGORIES.items()
)


# ------------------------------------------------------------------------------------------ keys
def decision_key(
    kind: str,
    key: str,
    direction: str,
    tx_type: str | None,
    descriptor: str | None,
    cp_id: str | None,
    mcc: str | None,
) -> str:
    tail = "%s|%s" % (tx_type or "-", direction)
    if kind == "fx_op":
        return "fx|" + direction
    if kind == "loan_release":
        return "loan_release"
    toks = pv.tokens(descriptor)
    text = " ".join(toks)
    generic = not pv.unknown_words(toks)
    if kind == "account":
        if pv.digits(cp_id).strip("0"):
            return "id:%s|%s" % (pv.short_hash(pv.digits(cp_id)), tail)
        if generic and set(toks) <= pv.PAYMENT_WORDS:
            return "row:" + pv.short_hash(key)
        return "desc:%s|%s" % (pv.short_hash(text), tail)
    brand = generic and any(t in pv.BRANDS for t in toks)
    if generic and not brand:
        if not mcc and (text in VAGUE_CARD or text == "comercio geral"):
            return "row:" + pv.short_hash(key)
        return "label:%s|%s|%s" % (text, mcc or "-", tail)
    return "merchant:%s|%s|%s" % (pv.short_hash(text), mcc or "-", tail)


def party_key(dkey: str) -> str:
    """The payee and direction behind a decision key, whatever the payment type (or, on a card, the
    merchant code)."""
    part = dkey.split("|")
    return part[0] + "|" + part[-1] if dkey.startswith(("id:", "desc:", "merchant:")) else dkey


ROW_COLS = (
    "key",
    "kind",
    "date",
    "month",
    "direction",
    "cents",
    "tx_type",
    "descriptor",
    "cp_id",
    "cp_person",
    "mcc",
    "fx_check",
    "raw_id",
)


def counted_rows(conn: sqlite3.Connection) -> list[Row]:
    """Counted ledger rows with their decision key. was: the keys the same purchase or payment had
    before the bank posted it under another id (ledger_links), so what a person said of one follows
    it."""
    out: list[Row] = []
    was: dict[str, list[str]] = {}
    for old, new in conn.execute(
        "SELECT from_key, to_key FROM ledger_links WHERE kind IN ('duplicate_cross_id', "
        "'pending_replaced')"
    ):
        was.setdefault(new, []).append(old)
    # a ledger built before the column existed has only the posting day
    has = any(c[1] == "bought" for c in conn.execute("PRAGMA table_info(ledger_entries)"))
    bought = (
        dict(conn.execute("SELECT key, bought FROM ledger_entries WHERE bought>'1900'"))
        if has
        else {}
    )
    for r in conn.execute(
        "SELECT %s FROM ledger_entries WHERE counted=1 ORDER BY date, key" % ", ".join(ROW_COLS)  # noqa: S608 - fixed columns
    ):
        e = cast("Row", dict(zip(ROW_COLS, r)))
        e["descriptor"] = pv.mask_holder(e["descriptor"])
        e["dkey"] = decision_key(
            e["kind"], e["key"], e["direction"], e["tx_type"], e["descriptor"], e["cp_id"], e["mcc"]
        )
        e["was"] = was.get(e["key"], ())
        day = bought.get(e["key"]) if e["kind"] == "card" else e["date"]
        e["day"], e["by_posting"] = day or e["date"], not day
        out.append(e)
    return out


def display(conn: sqlite3.Connection, e: Row, deny: Collection[str], cut: str) -> str:
    """Masked counterparty name for outputs (D-008)."""
    if e["kind"] == "fx_op":
        return "Currency exchange"
    if e["kind"] == "loan_release":
        return "Loan payment"
    cls, safe = pv.classify(e["kind"], e["descriptor"], e["cp_id"], e["cp_person"], deny)
    if cls in ("person", "withheld"):
        ref = pv.digits(e["cp_id"]) or " ".join(pv.tokens(e["descriptor"]))
        return dec.pseudonym(
            conn, "person" if cls == "person" else "business", pv.short_hash(ref), cut
        )
    return safe or "no description"


# ------------------------------------------------------------------------------- rules (zero calls)
def holder_ids(conn: sqlite3.Connection) -> set[str]:
    """Counterparty ids the bank itself marks as the holder's: a transfer descriptor saying 'mesmo
    titular'."""
    out = set()
    for d, i in conn.execute(
        "SELECT descriptor, cp_id FROM ledger_entries WHERE kind='account' AND cp_id IS NOT NULL"
    ):
        toks = pv.tokens(d)
        if pv.digits(i) and any(
            a in ("mesmo", "mesma") and b.startswith("titular") for a, b in zip(toks, toks[1:])
        ):
            out.add(pv.digits(i))
    return out


def rule(
    rows: Sequence[Row], holders: Collection[str], deny: Collection[str]
) -> tuple[str, str, str] | None:
    """-> (label, confidence, reason) or None. Plain code over structured fields and bank
    vocabulary."""
    e = rows[0]
    out, typ, mcc = e["direction"] == "out", e["tx_type"] or "", e["mcc"]
    toks = pv.tokens(e["descriptor"])

    def has(*w: str) -> bool:
        return any(t in toks for t in w)

    if e["kind"] == "fx_op":
        return "fx_remittance", "high", "exchange operation"
    if e["kind"] == "loan_release":
        return "loan_payment", "high", "loan payment listed by the lender"
    if e["kind"] == "card":
        if not out:
            return "refund_cashback", "high", "credit on the card that is not a bill payment"
        if typ == "TARIFA" or has("iof", "anuidade"):
            return "taxes_fees", "high", "card fee or tax by type or descriptor"
        if sum(1 for r in rows if r["fx_check"] == "tax_sized") * 2 > len(rows):
            return "taxes_fees", "medium", "foreign rows whose BRL value is the size of the IOF tax"
        if mcc in MCC:
            return MCC[mcc], "high", "MCC %s" % mcc
        if e["dkey"].startswith("row:"):
            return "unknown", "low", "generic label and no MCC: nothing identifies the merchant"
        return None
    if pv.digits(e["cp_id"]) in holders or any(
        a in ("mesmo", "mesma") and b.startswith("titular") for a, b in zip(toks, toks[1:])
    ):
        return "own_transfer", "high", "bank marks this counterparty as the same holder"
    if typ in INCOME_TYPES and not out:
        return INCOME_TYPES[typ], "high", "transaction type " + typ
    if typ == "RENDIMENTO_APLIC_FINANCEIRA" and not out:
        return "investment_yield", "high", "transaction type " + typ
    if typ == "RESGATE_APLIC_FINANCEIRA":
        return "investment_move", "high", "transaction type " + typ
    if typ in ("ENCARGOS_JUROS_CHEQUE_ESPECIAL", "TARIFA_SERVICOS_AVULSOS") or (
        out and has("iof", "tarifa")
    ):
        return (
            ("taxes_fees" if out else "refund_cashback"),
            "high",
            "bank charge by type or descriptor",
        )
    if out and has("seguro", "seguros"):
        return "insurance", "high", "descriptor says insurance"
    if typ == "OPERACAO_CREDITO" and out:
        return "loan_payment", "high", "transaction type " + typ
    if typ == "SAQUE" or (typ == "DEPOSITO" and has("dinheiro")):
        return "cash", "high", "transaction type " + typ
    if has("cashback", "estorno", "devolucao", "reembolso") and not out:
        return "refund_cashback", "high", "descriptor says refund or cashback"
    if typ == "OUTROS":
        if not out and has(
            "dividendos",
            "dividendo",
            "juros",
            "jcp",
            "rendimento",
            "rendimentos",
            "remuneracao",
            "remuner",
        ):
            return "investment_yield", "high", "descriptor says yield"
        if has(
            "aplicacao",
            "resgate",
            "cdb",
            "rdb",
            "lci",
            "lca",
            "cor",
            "corretora",
            "btc",
            "caixinha",
            "cotas",
            "fidc",
            "previdencia",
            "brasilprev",
        ):
            return "investment_move", "high", "descriptor says investment or brokerage"
    cls, _ = pv.classify("account", e["descriptor"], e["cp_id"], e["cp_person"], deny)
    if cls == "person" and typ in TRANSFER_TYPES:
        return "transfer_person", "high", "transfer with a person; purpose not stated"
    if out and "cartao" in toks and has("pagamento", "fatura") and typ == "CARTAO":
        return "card_bill", "medium", "card payment with no matching bill payment"
    if e["dkey"].startswith("row:"):
        return "unknown", "low", "generic descriptor and no counterparty id"
    return None


# ------------------------------------------------------------------------------------ model payload
def amount_band(c: float) -> str:
    for lim, name in (
        (5000, "under 50"),
        (20000, "50-200"),
        (100000, "200-1000"),
        (500000, "1000-5000"),
    ):
        if c < lim:
            return name
    return "over 5000"


def cadence(rows: Sequence[Row]) -> str:
    months = sorted({r["month"] for r in rows})
    if len(rows) == 1:
        return "once"
    if len(months) >= 3 and len(rows) <= 1.5 * len(months):
        return "about monthly"
    return "several in one month" if len(months) == 1 else "irregular"


def payload(
    conn: sqlite3.Connection, i: int, rows: Sequence[Row], deny: Collection[str], cut: str
) -> Item:
    e = rows[0]
    cls, safe = pv.classify(e["kind"], e["descriptor"], e["cp_id"], e["cp_person"], deny)
    it = {
        "i": i,
        "source": e["kind"],
        "type": e["tx_type"],
        "direction": e["direction"],
        "amount_band": amount_band(statistics.median(r["cents"] for r in rows)),
        "count": len(rows),
        "cadence": cadence(rows),
    }
    if safe:
        it["descriptor"] = safe
    if cls in ("person", "withheld"):
        it["name_withheld"] = display(conn, e, deny, cut).split(" (")[0]
    if e["mcc"]:
        it["mcc"] = e["mcc"]
    return it


def parse_reply(text: str, items: Sequence[Item]) -> dict[int, tuple[str, str, str]] | None:
    """Strict check. -> {i: (label, confidence, reason)}; None if the reply as a whole is unusable.
    An item that is missing, repeated or malformed is left out. One surrounding code fence is
    tolerated."""
    t = text.strip()
    if t.startswith("```") and t.endswith("```"):
        t = t.strip("`").strip()
        t = t[4:] if t.startswith("json") else t
    try:
        got = json.loads(t)["items"]
        if not isinstance(got, list):
            return None
    except (ValueError, KeyError, TypeError):
        return None
    dirs = {it["i"]: it["direction"] for it in items}
    out: dict[int, tuple[str, str, str]] = {}
    seen = set()
    for g in got:
        if not isinstance(g, dict) or not isinstance(g.get("i"), int) or g["i"] not in dirs:
            continue
        if g["i"] in seen:
            out.pop(g["i"], None)
            continue
        seen.add(g["i"])
        lab, conf, why = g.get("label"), g.get("confidence"), g.get("reason")
        if (
            isinstance(lab, str)
            and lab in CATEGORIES
            and dirs[g["i"]] in CATEGORIES[lab][1].split()
            and conf in ("high", "medium", "low")
            and isinstance(why, str)
        ):
            out[g["i"]] = (lab, conf, why[:160])
    return out


class Unanswered(Exception):
    """The model gave no reply at all, twice: not found, a timeout, an error."""


def _send(
    conn: sqlite3.Connection,
    client: Client,
    tier: str,
    keyed: Sequence[Keyed],
    deny: Collection[str],
    cut: str,
) -> tuple[dict[str, tuple[str, str, str, int | None]], str]:
    """One call, logged. -> ({key: (label, conf, reason, call)} of the valid items, why there is no
    reply at all or "")."""
    items = [payload(conn, i + 1, rows, deny, cut) for i, (_, rows) in enumerate(keyed)]
    body = json.dumps(items, ensure_ascii=False)
    pv.assert_clean(body, deny, " ".join(it.get("descriptor", "") for it in items))
    prompt = "Items:\n" + body
    fields = json.dumps(sorted({k for it in items for k in it}))
    r = client.call(tier, SYSTEM, prompt)
    call = conn.execute(
        "INSERT INTO llm_calls (cut, tier, model_id, fields_sent, items, prompt, reply, ok, "
        "error, tokens_in, tokens_out, cost_usd, ms, claude_ms, api_ms, tokens_new, "
        "tokens_cache_write, tokens_cache_read) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (
            cut,
            tier,
            r["model_id"],
            fields,
            len(items),
            prompt,
            r["text"],
            int(r["ok"]),
            r["error"],
            r["tokens_in"],
            r["tokens_out"],
            r["cost_usd"],
        )
        + dec.measured(r),
    ).lastrowid
    conn.commit()
    parsed = (parse_reply(r["text"], items) if r["ok"] else None) or {}
    got = {k: (*parsed[i + 1], call) for i, (k, _) in enumerate(keyed) if i + 1 in parsed}
    return got, "" if r["ok"] else r["error"] or "no reply"


def ask(
    conn: sqlite3.Connection,
    client: Client,
    tier: str,
    keyed: Sequence[Keyed],
    deny: Collection[str],
    cut: str,
) -> dict[str, tuple[str, str, str, int | None]]:
    """One batch, then once more for what had no valid answer. -> {key: (label, conf, reason,
    call)}, without the items that are still invalid. Raises Unanswered if both calls failed."""
    got, failed = _send(conn, client, tier, keyed, deny, cut)
    left = [x for x in keyed if x[0] not in got]
    if left:
        more, again = _send(conn, client, tier, left, deny, cut)
        if failed and again:
            raise Unanswered(again)
        got.update(more)
    return got


# --------------------------------------------------------------------------------- user corrections
# labels that do not say what the money was for
OPEN = ("unknown", "transfer_person", NOT_CONFIRMED, MOVE_NOT_CONFIRMED)


def scoped(params: dec.Params) -> bool:
    """Does this relabel cover less than every row it matches? "open": only rows with no stated
    purpose when it is applied; "over": also the rows those earlier corrections decide; "rows": the
    ones it covered when it was given, which it keeps whatever is decided later. Any of them is
    enough. Corrections stored before "rows" existed have none."""
    return "open" in params or "over" in params


def machine_label(
    conn: sqlite3.Connection,
    key: str,
    g: Sequence[Row],
    at: str,
    cut: str,
    holders: Collection[str],
    deny: Collection[str],
) -> str:
    """What the rule or model says of a decision key, whatever the person said: as it stood at `at`,
    or the first answer for a key decided later. A later change of mind by a rule does not take rows
    out of an answer already given."""
    said = [d for d in dec.chain(conn, key) if d["cut"] <= cut and d["source"] != "user"]
    if said:
        return ([d for d in said if d["cut"] <= at] or said[:1])[-1]["label"]
    hit = rule(g, holders, deny)  # the person spoke before any rule was asked
    return hit[0] if hit else "unknown"


def winners(
    conn: sqlite3.Connection, rows: Sequence[Row], cut: str, extra: dec.Params | None = None
) -> dict[str, Relabel]:
    """{row key: the relabel that decides it}. Corrections apply in the order given, so the latest
    one covering a row wins, whether it names rows, a range of amounts or a payee. extra: params of
    one more, tried but not stored."""
    cors = cast(
        "list[Relabel]", [c for c in dec.corrections(conn, cut) if c["kind"] == "reclassify"]
    )
    cors += [{"id": None, "cut": cut, "params": extra}] if extra else []
    groups: dict[str, list[Row]] = {}
    win: dict[str, Relabel] = {}
    said: dict[tuple[str, str], str] = {}
    if any("open" in c["params"] for c in cors):
        from cashflow.analyse import unsure  # it uses this module

        unsure.mark(rows, unsure.find(conn, rows, cut))
        holders, deny = holder_ids(conn), pv.deny_words(conn)
        for e in rows:
            groups.setdefault(e["dkey"], []).append(e)

    def is_open(e: Row, c: Relabel) -> bool:
        if e["key"] in win:
            return win[e["key"]]["params"]["label"] in OPEN
        k = (e["dkey"], c["cut"])
        if k not in said:
            said[k] = machine_label(conn, k[0], groups[k[0]], k[1], cut, holders, deny)
        if said[k] in OPEN:
            return True
        if c["id"] is None:  # being tried: every row shown as open
            return bool(e.get("large"))
        # stored: the guesses the person was asked about, with what comes later, and new ones
        return bool(e.get("guess")) and (
            e["dkey"] in asked
            or bool(e.get("large"))
            and dec.chain(conn, e["dkey"])[0]["cut"] > c["cut"]
        )

    for c in cors:
        p = c["params"]
        asked = {e["dkey"] for e in rows if is_one(e, p["rows"])} if p.get("rows") else set()
        for e in rows:
            if matches(p, e) and (
                not scoped(p)
                or is_one(e, p.get("rows", ()))
                or e["key"] in win
                and win[e["key"]]["id"] in p.get("over", ())
                or p.get("open")
                and is_open(e, c)
            ):
                win[e["key"]] = c
    return win


def covers(
    conn: sqlite3.Connection, rows: Sequence[Row], cut: str, params: dec.Params
) -> list[Row]:
    """The rows a relabel given now would decide."""
    win = winners(conn, rows, cut, dict(params, label=params.get("label", "")))
    return [e for e in rows if e["key"] in win and win[e["key"]]["id"] is None]


def is_one(e: Row, keys: Collection[str]) -> bool:
    return e["key"] in keys or any(k in keys for k in e.get("was", ()))


def matches(params: dec.Params, e: Row) -> bool:
    """Does a reclassify / spread / track target fit this row? All given conditions must hold (see
    scoped, winners)."""
    if "tx" in params:
        return is_one(e, params["tx"])
    if "key" in params and e["dkey"] != params["key"]:
        return False
    if "party" in params and party_key(e["dkey"]) != params["party"]:
        return False
    if "words" in params and not set(params["words"]) <= set(pv.tokens(e["descriptor"])):
        return False
    if "mcc" in params and e["mcc"] not in params["mcc"]:
        return False
    if "type" in params and e["tx_type"] != params["type"]:
        return False
    if "direction" in params and e["direction"] != params["direction"]:
        return False
    return bool(params.get("min_cents", 0) <= e["cents"] <= params.get("max_cents", 10**15))


def apply_user(conn: sqlite3.Connection, rows: Sequence[Row], cut: str) -> None:
    """Turn reclassify corrections into user decisions, including for rows and keys first seen at
    this cut."""
    cors = [c for c in dec.corrections(conn, cut) if c["kind"] == "reclassify"]
    want: dict[str, dict[str, Any]] = {}  # decision key: its correction c and the rows
    for c in cors:  # later corrections win
        p = c["params"]
        if scoped(p):  # needs the labels of the rules and the model: see settle_user
            continue
        per_row = any(k in p for k in ("tx", "min_cents", "max_cents"))
        for e in rows:
            if matches(p, e):
                # a class or row key never carries a payee decision, so those rows are corrected one
                # by one
                one = per_row or e["dkey"].startswith(("label:", "row:"))
                want.setdefault("tx:" + e["key"] if one else e["dkey"], {"rows": []}).update(c=c)
                want["tx:" + e["key"] if one else e["dkey"]]["rows"].append(e["key"])
    for key in sorted(want):
        c, cur = want[key]["c"], dec.active(conn, key, cut)
        if not cur or (cur["correction"] or 0) < c["id"]:
            dec.record(
                conn,
                key,
                c["params"]["label"],
                "high",
                "user correction #%d" % c["id"],
                want[key]["rows"],
                "user",
                cut,
                cur and cur["id"],
                None,
                c["id"],
            )


def settle_user(conn: sqlite3.Connection, rows: Sequence[Row], cut: str) -> None:
    """Record, row by row, the corrections a payee decision cannot express: scoped ones, and a payee
    correction given after one about some of its rows."""
    win = winners(conn, rows, cut)
    for e in rows:
        c = win.get(e["key"])
        cur = c and dec.active(conn, "tx:" + e["key"], cut)
        now = cur or c and dec.active(conn, e["dkey"], cut)
        if c and (not now or now["correction"] != c["id"]):
            given = cast("int", c["id"])  # stored, so it has one
            dec.record(
                conn,
                "tx:" + e["key"],
                c["params"]["label"],
                "high",
                "user correction #%d" % given,
                [e["key"]],
                "user",
                cut,
                cur and cur["id"],
                None,
                given,
            )


# ---------------------------------------------------------------------------------- resolve one cut
INVALID = "invalid model reply"  # stored as a reason until 2026-12-16; such a key is asked again


class Pending:
    """What a run could not have judged: nothing is stored for these, so the next run asks again."""

    def __init__(self) -> None:
        self.keys: list[str] = []
        self.why = ""  # the last error, or "" if the replies were unusable
        self.limit: BudgetExceeded | None = None

    def add(self, batch: Sequence[Keyed], why: str) -> None:
        self.keys += [k for k, _ in batch]
        self.why = why or self.why


def invalid_decisions(conn: sqlite3.Connection, cut: str) -> list[dec.Decision]:
    """The active decisions that only record an unusable reply, which should not exist."""
    found = [d for d in dec.all_until(conn, cut) if d["reason"] == INVALID]
    return [d for d in found if dec.chain(conn, d["key"])[-1]["id"] == d["id"]]


def judge(
    conn: sqlite3.Connection,
    cut: str,
    client: Client,
    todo: list[Keyed],
    deny: Collection[str],
    pending: Pending,
) -> None:
    """Haiku, then Sonnet for what Haiku is unsure of or answers badly twice. A key without a valid
    answer, or whose call failed, gets no decision and goes to pending."""
    for tier, nxt in (("haiku", "sonnet"), ("sonnet", None)):
        unsure: list[Keyed] = []
        for b in range(0, len(todo), BATCH):
            batch = todo[b : b + BATCH]
            if pending.limit:
                pending.add(batch, "")
                continue
            try:
                res = ask(conn, client, tier, batch, deny, cut)
            except BudgetExceeded as e:
                pending.limit = e
                pending.add(batch, str(e))
                continue
            except Unanswered as e:
                pending.add(batch, str(e))
                continue
            for key, g in batch:
                if key not in res:
                    if nxt:
                        unsure.append((key, g))
                    else:
                        pending.add([(key, g)], "")
                    continue
                label, conf, why, call = res[key]
                if conf == "low" and nxt:
                    unsure.append((key, g))
                    continue
                if conf == "low":
                    label, why = "unknown", "both models unsure: " + why
                model = conn.execute(
                    "SELECT model_id FROM llm_calls WHERE id=?", (call,)
                ).fetchone()[0]
                old = dec.active(conn, key, cut)  # an unusable reply of an earlier run, or None
                refs = [e["key"] for e in g]
                dec.record(
                    conn, key, label, conf, why, refs, model, cut, old["id"] if old else None, call
                )
        todo = unsure


def resolve(
    conn: sqlite3.Connection,
    cut: str,
    client: Client | None = None,
    pending: Pending | None = None,
) -> list[Row]:
    """Decide every unseen key, replay the rest. -> rows with label, decision id and masked name.
    pending: filled with what the model was asked and did not answer."""
    rows = counted_rows(conn)
    deny, holders = pv.deny_words(conn), holder_ids(conn)
    names = [display(conn, e, deny, cut) for e in rows]
    apply_user(conn, rows, cut)
    groups: dict[str, list[Row]] = {}
    for e in rows:
        groups.setdefault(e["dkey"], []).append(e)
    todo = []
    for key in sorted(groups):
        g = groups[key]
        cur = dec.active(conn, key, cut)
        refs = [e["key"] for e in g]
        if dec.chain(conn, key)[-1:] != ([cur] if cur else []):
            continue  # decided at a later month: that one is not known here, and is not asked again
        if cur and cur["reason"] == INVALID and client:
            todo.append((key, g))
            continue
        if cur:
            if (
                cur["source"] != "user"
                and cur["label"] != "own_transfer"
                and g[0]["kind"] == "account"
                and pv.digits(g[0]["cp_id"]) in holders
            ):
                dec.record(
                    conn,
                    key,
                    "own_transfer",
                    "high",
                    "new evidence: bank marks this counterparty as the same holder",
                    refs,
                    "rule",
                    cut,
                    cur["id"],
                )
            continue
        hit = rule(g, holders, deny)
        if hit:
            dec.record(conn, key, hit[0], hit[1], hit[2], refs, "rule", cut)
        else:
            todo.append((key, g))
    if client and todo:
        gaps = pending if pending is not None else Pending()
        judge(conn, cut, client, todo, deny, gaps)
        if pending is None and gaps.limit:
            raise gaps.limit  # nobody here to say what was not judged
    from cashflow.analyse import unsure  # it uses this module

    unsure.mark(rows, unsure.find(conn, rows, cut))
    settle_user(conn, rows, cut)
    conn.commit()
    by: dict[str, int | None] = {}
    for e, name in zip(rows, names):
        d = dec.active(conn, "tx:" + e["key"], cut) or dec.active(conn, e["dkey"], cut)
        e["name"] = name
        e["label"], e["decision"], e["source"] = (
            (d["label"], d["id"], d["source"]) if d else ("unknown", None, "none")
        )
        by[e["key"]] = d["correction"] if d else None
        if e.get("large") and d and d["source"] != "user":
            e["label"], e["likely"] = unsure.shown(d["label"]), d["label"]
    far = stretched.find(conn, rows, cut, by)
    for e in rows:
        if e["key"] in far:
            e["label"], e["likely"], e["beyond"] = (
                unsure.shown(e["label"]),
                e["label"],
                far[e["key"]],
            )
    waiting = {a["party"]: a for a in reworded.find(rows, dec.corrections(conn, cut), by)}
    for e in rows:  # not settled until the person answers
        same = waiting.get(party_key(e["dkey"]))
        if same and not by[e["key"]]:
            e["label"], e["decision"], e["source"], e["same_as"] = "unknown", None, "none", same
            e.pop("likely", None)
    return rows
