"""Derived ledger, rebuilt from raw_responses only (D-009). Derived tables are dropped and rebuilt every run.

Rules (Q-008 count-once, D-003 / D-012 pending):
- Units. Account tx: one per (account, transactionId). Card tx: one per (card, transactionId) over CC (card
  transactions) U BT (bill transactions) U CUR (transactions-current); the CC copy wins, then BT, then CUR.
  Bill payments: bills[].payments[] entries, one per (card, billId, index). FX: one per exchange operation
  (its events are never summed). Loan releases: one per (contract, paymentId, instalmentId, paidDate, paidAmount).
- Pending (excluded from totals). Account: a version from transactions-current or with
  TRANSACAO_PROCESSANDO. Card: from transactions-current, billPostDate 0001-01-01, or billPostDate after the cut.
  A pending version is "replaced" when a posted version with the same id exists (posted wins), or, when ids
  differ, when a posted unit of the same account/card, direction and amount within +-3 days, first seen at the
  same or a later cut, exists (greedy smallest gap, one-to-one; the link is recorded). A card row that was
  visible while its billPostDate was in the future and is now posted is counted as "matured".
- Months: account rows by transaction date; card rows by billPostDate (instalments repeat the purchase date);
  FX by operationDate; releases by paidDate.
- Amounts: account transactionAmount; card amount if BRL else brazilianAmount of the winning copy (CC).
- Mirrors (greedy one-to-one by (amount gap, day gap, keys); +-1 centavo, +-7 days):
  1. posted account DEBITO <-> bill payment: account row `mirror_bill_payment`, excluded (card purchases carry
     the spend); the bill payment itself is never an outflow.
  2. posted card CREDITO <-> bill payment of the same card: `mirror_card_payment`, excluded.
  3. FX operation (outflow for VENDA, inflow otherwise, operation value) <-> posted account row in that
     direction not yet a mirror: account row `mirror_fx`, excluded; the operation is counted once.
  4. loan release <-> posted account DEBITO of type OPERACAO_CREDITO not yet a mirror (the type restriction keeps
     tiny amount coincidences out, Q-008 section 7): release `mirror_loan_release`, excluded (the
     account debit carries it); an unmatched release is counted as an outflow.
- Other posted account rows: CREDITO inflow, DEBITO outflow. Other posted card rows: DEBITO outflow (PAGAMENTO
  + DEBITO is a purchase), CREDITO inflow (refunds, cashback).
- Foreign currency: a row in another currency without brazilianAmount has no BRL value: role `fx_no_brl`, excluded
  and flagged, never counted as BRL. Bill-only (BT) foreign rows are checked against the median implied rate of the
  CC rows in the same currency (fx_check): `ok` (0.8-1.25 of it), `tax_sized` (2.5%-7.5%: the size of the IOF tax on
  the purchase beside it), `odd`, or `no_reference`. The check flags; it does not change totals.
- Cross-id duplicates (second dedupe pass, after the union by id): a CC-only row and a BT-only row with different
  ids are the same event when they share card, direction, amount in cents and currency, purchase date,
  transactionType (so an IOF tax line never folds onto its purchase), chargeIdentificator (both null or equal) and
  chargeNumber (0, 1 and null all mean "no instalments") and, when both sides carry it, the same bill (billId
  if both have one, else the billPostDate month). Matching is one-to-one and greedy in a fixed order (bill confirmed
  before unconfirmed, then by keys), so two identical same-day purchases are never folded onto one row. The CC copy
  wins unless it is still pending and the BT copy is posted (then the posted copy is kept, so the purchase stays in
  the cut); the other row gets status `duplicate` (excluded) and a `duplicate_cross_id` link. Rows with more than one
  candidate are folded greedily by the same order and counted as ambiguous. Two rows whose descriptors differ
  are paired only if both carry the same counterparty id and the same MCC.
- Restatements: the previous cut is recomputed from raw; closed months whose totals differ are listed with causes.
"""

import datetime
import json
import statistics

from util import brl, cents, date_of, is_sentinel, money

PENDING_STATUS = "TRANSACAO_PROCESSANDO"
MATCH_CENTS, MATCH_DAYS, LINK_DAYS = 1, 7, 3

DERIVED = """
DROP TABLE IF EXISTS ledger_entries;
DROP TABLE IF EXISTS ledger_links;
CREATE TABLE ledger_entries (
  key TEXT PRIMARY KEY, kind TEXT, label TEXT, date TEXT, month TEXT, direction TEXT, cents INTEGER,
  status TEXT, role TEXT, counted INTEGER, first_seen TEXT, matured INTEGER, replaced_by_id INTEGER,
  tx_type TEXT, descriptor TEXT, cp_id TEXT, cp_person TEXT, mcc TEXT, fx_check TEXT, raw_id INTEGER
);
CREATE TABLE ledger_links (kind TEXT, from_key TEXT, to_key TEXT, day_gap INTEGER, cents_gap INTEGER);
"""


def _labels(ids, prefix):
    return {x: "%s %d" % (prefix, i + 1) for i, x in enumerate(sorted(ids))}


def _iso(d):
    return d.isoformat() if d else None


def greedy(left, right, ok, days_of):
    """left/right: lists of entry dicts. Returns [(l, r, dc, dd)] one-to-one, greedy by (|dc|, |dd|, keys).
    Candidates are found by cents (+-MATCH_CENTS) then filtered by ok(l, r) and the day window."""
    by_c = {}
    for r in right:
        by_c.setdefault(r["cents"], []).append(r)
    edges = []
    for l in left:
        for c in range(l["cents"] - MATCH_CENTS, l["cents"] + MATCH_CENTS + 1):
            for r in by_c.get(c, ()):
                dd = abs((days_of(l) - days_of(r)).days)
                if dd <= MATCH_DAYS and ok(l, r):
                    edges.append((abs(l["cents"] - r["cents"]), dd, l["key"], r["key"], l, r))
    edges.sort(key=lambda e: e[:4])
    used_l, used_r, out = set(), set(), []
    for dc, dd, lk, rk, l, r in edges:
        if lk in used_l or rk in used_r:
            continue
        used_l.add(lk)
        used_r.add(rk)
        out.append((l, r, dc, dd))
    return out


def load_raw(conn, cut_s):
    rows = conn.execute(
        "SELECT id, cut, endpoint, resource, params, body FROM raw_responses WHERE http_status=200 AND cut<=? "
        "ORDER BY id",
        (cut_s,),
    ).fetchall()
    out = []
    for rid, cut, ep, res, params, body in rows:
        out.append(
            {
                "id": rid,
                "cut": cut,
                "endpoint": ep,
                "resource": res,
                "params": json.loads(params),
                "data": json.loads(bytes(body))["data"],
            }
        )
    return out


def fx_check(ratio, reference):
    """Compare a foreign row's implied BRL rate with the reference rate of its currency."""
    if not reference:
        return "no_reference"
    q = ratio / reference
    return "ok" if 0.8 <= q <= 1.25 else "tax_sized" if 0.025 <= q <= 0.075 else "odd"


def _row_fields(row, versions):
    """Attributes the judgment layer reads, plus the earliest raw response that holds exactly this copy."""
    mcc = row.get("payeeMCC")
    return {
        "tx_type": row.get("type") or row.get("transactionType"),
        "descriptor": row.get("transactionName"),
        "cp_id": row.get("partieCnpjCpf"),
        "cp_person": row.get("partiePersonType"),
        "mcc": str(mcc) if mcc else None,
        "raw_id": min(v[0] for v in versions if v[3] == row),
    }


def compute(conn, cut):
    """Pure read of raw_responses at one cut. Returns (ledger dict, entries, links)."""
    cut_d = cut if isinstance(cut, datetime.date) else datetime.date.fromisoformat(cut)
    C = cut_d.isoformat()
    raw = load_raw(conn, C)

    acc_v, card_v, bills, rels, fx = {}, {}, {}, {}, {}
    acc_ids, card_ids, con_ids = set(), set(), set()
    for r in raw:
        ep, res, data = r["endpoint"], r["resource"], r["data"]
        if ep == "accounts.list":
            acc_ids.update(a["accountId"] for a in data)
        elif ep == "cards.list":
            card_ids.update(c["creditCardAccountId"] for c in data)
        elif ep in ("loans.list", "financings.list"):
            con_ids.update((ep.split(".")[0], c["contractId"]) for c in data)
        elif ep in ("accounts.transactions", "accounts.transactions-current"):
            src = "tx" if ep == "accounts.transactions" else "cur"
            for row in data:
                acc_v.setdefault((res, row.get("transactionId")), []).append(
                    (r["id"], r["cut"], src, row)
                )
        elif ep in ("cards.transactions", "cards.transactions-current", "cards.bill-transactions"):
            src = {"cards.transactions": "cc", "cards.transactions-current": "cur"}.get(ep, "bt")
            cid = res.split("/")[0]
            for row in data:
                card_v.setdefault((cid, row.get("transactionId")), []).append(
                    (r["id"], r["cut"], src, row)
                )
        elif ep == "cards.bills":
            for b in data:
                k = (res, b.get("billId"))
                first = bills[k]["first_seen"] if k in bills else r["cut"]
                bills[k] = {"bill": b, "first_seen": min(first, r["cut"])}
        elif ep in ("loans.payments", "financings.payments"):
            kind = ep.split(".")[0]
            for row in data.get("releases") or []:
                k = (
                    kind,
                    res,
                    str(row.get("paymentId")),
                    str(row.get("instalmentId")),
                    str(row.get("paidDate")),
                    str(row.get("paidAmount")),
                )
                if k not in rels:
                    rels[k] = {"row": row, "first_seen": r["cut"]}
        elif ep == "exchanges.detail":
            if res not in fx:
                fx[res] = {"detail": data, "first_seen": r["cut"], "events": set()}
            else:
                fx[res]["detail"] = data
        elif ep == "exchanges.events":
            fx.setdefault(res, {"detail": None, "first_seen": r["cut"], "events": set()})
            for i, e in enumerate(data):
                fx[res]["events"].add(str(e.get("eventSequenceNumber") or i))

    acc_lab = _labels(acc_ids | {k[0] for k in acc_v}, "Account")
    card_lab = _labels(card_ids | {k[0] for k in card_v} | {k[0] for k in bills}, "Card")
    con_lab = _labels({c[1] for c in con_ids} | {k[1] for k in rels}, "Contract")
    fx_lab = _labels(fx.keys(), "FX operation")

    entries = []
    links = []
    counts = {
        "pending": 0,
        "replaced_by_id": 0,
        "replaced_linked": 0,
        "matured": 0,
        "fx_missing_brl": 0,
    }

    # ---------------------------------------------------------------- account units
    def acc_pending(src, row):
        return src == "cur" or row.get("completedAuthorisedPaymentType") == PENDING_STATUS

    for (aid, tid), vs in sorted(acc_v.items(), key=lambda kv: (kv[0][0], str(kv[0][1]))):
        posted = [v for v in vs if not acc_pending(v[2], v[3])]
        chosen = max(posted or vs, key=lambda v: v[0])
        pend = acc_pending(chosen[2], chosen[3])
        by_id = (not pend) and any(acc_pending(v[2], v[3]) for v in vs)
        row = chosen[3]
        c, cur = money(row.get("transactionAmount"))
        no_brl = cur not in (None, "BRL")
        if no_brl:
            c = None
        d = date_of(row.get("transactionDateTime"))
        entries.append(
            {
                "key": "acc|%s|%s" % (aid, tid),
                "kind": "account",
                "label": acc_lab[aid],
                "res": aid,
                "date": d,
                "cents": c,
                "direction": "in" if row.get("creditDebitType") == "CREDITO" else "out",
                "status": "pending" if pend else "posted",
                "role": "fx_no_brl" if no_brl else "normal",
                "first_seen": min(v[1] for v in vs),
                "matured": False,
                "replaced_by_id": by_id,
                "pending_by_source": pend,
                **_row_fields(row, vs),
            }
        )

    # ---------------------------------------------------------------- card units
    rates = {}
    card_chosen = {}
    rank = {"cc": 3, "bt": 2, "cur": 1}
    for (cid, tid), vs in sorted(card_v.items(), key=lambda kv: (kv[0][0], str(kv[0][1]))):
        chosen = card_chosen[cid, tid] = max(vs, key=lambda v: (rank[v[2]], v[0]))
        (a, cur), (b, _) = money(chosen[3].get("amount")), money(chosen[3].get("brazilianAmount"))
        if chosen[2] == "cc" and cur != "BRL" and a and b:
            rates.setdefault(cur, []).append(b / a)
    rates = {k: statistics.median(v) for k, v in rates.items()}
    twins = {}
    for (cid, tid), vs in sorted(card_v.items(), key=lambda kv: (kv[0][0], str(kv[0][1]))):
        chosen = card_chosen[cid, tid]
        row = chosen[3]
        bpd_raw = row.get("billPostDate")
        bpd = date_of(bpd_raw)
        tx_d = date_of(row.get("transactionDateTime"))
        src_pending = chosen[2] == "cur"
        date_pending = is_sentinel(bpd_raw) or (bpd is not None and bpd > cut_d)
        pend = src_pending or date_pending
        by_id = (not pend) and any(v[2] == "cur" for v in vs)
        a, cur = raw_c, _ = money(row.get("amount"))
        check = None
        if cur != "BRL":
            b, _ = money(row.get("brazilianAmount"))
            if chosen[2] == "bt" and a and b:
                check = fx_check(b / a, rates.get(cur))
            a = b
        first = min(v[1] for v in vs)
        post_d = bpd or tx_d
        matured = (not pend) and bpd is not None and first < bpd.isoformat()
        entries.append(
            {
                "key": "card|%s|%s" % (cid, tid),
                "kind": "card",
                "label": card_lab[cid],
                "res": cid,
                "date": post_d,
                "tx_date": tx_d,
                "cents": a,
                "direction": "in" if row.get("creditDebitType") == "CREDITO" else "out",
                "status": "pending" if pend else "posted",
                "role": "fx_no_brl" if cur != "BRL" and a is None else "normal",
                "first_seen": first,
                "matured": matured,
                "replaced_by_id": by_id,
                "pending_by_source": src_pending,
                "fx_check": check,
                **_row_fields(row, vs),
            }
        )
        srcs = {v[2] for v in vs}
        if raw_c is not None and tx_d is not None and len(srcs & {"cc", "bt"}) == 1:
            cn = None if row.get("chargeNumber") is None else str(row.get("chargeNumber"))
            sig = (
                cid,
                row.get("creditDebitType"),
                row.get("transactionType"),
                raw_c,
                cur,
                tx_d,
                None
                if row.get("chargeIdentificator") is None
                else str(row.get("chargeIdentificator")),
                None if cn in ("0", "1") else cn,
            )
            bill = (
                row.get("billId"),
                None if is_sentinel(bpd_raw) or bpd is None else bpd.strftime("%Y-%m"),
            )
            twins.setdefault(sig, {"cc": [], "bt": []})["cc" if "cc" in srcs else "bt"].append(
                (entries[-1], bill)
            )

    # ---------------------------------------------------------------- cross-id CC/BT duplicates
    def same_bill(x, y):
        """0: same bill confirmed, 1: not checkable (a side lacks bill data), None: different bills."""
        if x[0] is not None and y[0] is not None:
            return 0 if x[0] == y[0] else None
        if x[1] is not None and y[1] is not None:
            return 0 if x[1] == y[1] else None
        return 1

    edges, cand = [], {}
    for sig in sorted(twins, key=lambda k: json.dumps(k, default=str)):
        for c, cb in twins[sig]["cc"]:
            for b, bb in twins[sig]["bt"]:
                conf = same_bill(cb, bb)
                if c["descriptor"] != b["descriptor"] and not (
                    c["cp_id"] and c["mcc"] and (c["cp_id"], c["mcc"]) == (b["cp_id"], b["mcc"])
                ):
                    conf = None  # different names need a positive counterparty id and MCC match
                if conf is not None:
                    edges.append((conf, c["key"], b["key"], c, b))
                    cand[c["key"]] = cand.get(c["key"], 0) + 1
                    cand[b["key"]] = cand.get(b["key"], 0) + 1
    edges.sort(key=lambda e: e[:3])
    used, dup_cents, kept_bt = set(), [], 0
    for conf, ck, bk, c, b in edges:
        if ck in used or bk in used:
            continue
        used.update((ck, bk))
        if c["status"] == "pending" and b["status"] == "posted":
            c, b, ck, bk = b, c, bk, ck  # keep the posted copy so the purchase stays in the cut
            kept_bt += 1
        dup_cents.append(b["cents"] if b["status"] == "posted" and b["cents"] is not None else 0)
        b["status"] = "duplicate"
        links.append(("duplicate_cross_id", bk, ck, 0, 0))

    # ---------------------------------------------------------------- bill payments
    pays = []
    for (cid, bid), b in sorted(bills.items(), key=lambda kv: (kv[0][0], str(kv[0][1]))):
        for i, p in enumerate(b["bill"].get("payments") or []):
            pays.append(
                {
                    "key": "pay|%s|%s|%d" % (cid, bid, i),
                    "kind": "bill_payment",
                    "label": card_lab[cid],
                    "res": cid,
                    "date": date_of(p.get("paymentDate")),
                    "cents": cents(p.get("amount")),
                    "direction": None,
                    "status": "posted",
                    "role": "bill_payment",
                    "first_seen": b["first_seen"],
                    "matured": False,
                    "replaced_by_id": False,
                }
            )
    pays = [p for p in pays if p["date"] is not None and p["cents"] is not None]

    # ---------------------------------------------------------------- FX operations and loan releases
    fx_entries = []
    for oid in sorted(fx):
        d = fx[oid]["detail"]
        if not d:
            continue
        v, _ = money(d.get("localCurrencyOperationValue"))
        od = date_of(d.get("operationDate"))
        if v is None or od is None:
            continue
        fx_entries.append(
            {
                "key": "fx|%s" % oid,
                "kind": "fx_op",
                "label": fx_lab[oid],
                "res": oid,
                "date": od,
                "cents": v,
                "direction": "out" if d.get("operationType") == "VENDA" else "in",
                "status": "posted",
                "role": "normal",
                "first_seen": fx[oid]["first_seen"],
                "matured": False,
                "replaced_by_id": False,
                "events": len(fx[oid]["events"]),
            }
        )
    rel_entries = []
    for k in sorted(rels):
        row = rels[k]["row"]
        c, d = cents(row.get("paidAmount")), date_of(row.get("paidDate"))
        if c is None or d is None:
            continue
        rel_entries.append(
            {
                "key": "rel|%s" % "|".join(k),
                "kind": "loan_release",
                "label": con_lab[k[1]],
                "res": k[1],
                "date": d,
                "cents": c,
                "direction": "out",
                "status": "posted",
                "role": "normal",
                "first_seen": rels[k]["first_seen"],
                "matured": False,
                "replaced_by_id": False,
            }
        )

    # ---------------------------------------------------------------- pending replaced by a different id
    def link_pending(kind):
        pend = [
            e
            for e in entries
            if e["kind"] == kind
            and e["status"] == "pending"
            and e["pending_by_source"]
            and e["date"] is not None
            and e["cents"] is not None
        ]
        post = [
            e
            for e in entries
            if e["kind"] == kind
            and e["status"] == "posted"
            and e["date"] is not None
            and e["cents"] is not None
        ]
        day = (lambda e: e["tx_date"] or e["date"]) if kind == "card" else (lambda e: e["date"])
        by = {}
        for q in post:
            by.setdefault((q["res"], q["direction"], q["cents"]), []).append(q)
        edges = []
        for p in pend:
            for q in by.get((p["res"], p["direction"], p["cents"]), ()):
                dd = abs((day(p) - day(q)).days)
                if dd <= LINK_DAYS and q["first_seen"] >= p["first_seen"]:
                    edges.append((dd, p["key"], q["key"], p, q))
        edges.sort(key=lambda e: e[:3])
        up, uq = set(), set()
        for dd, pk, qk, p, q in edges:
            if pk in up or qk in uq:
                continue
            up.add(pk)
            uq.add(qk)
            p["status"] = "replaced"
            links.append(("pending_replaced", pk, qk, dd, 0))

    link_pending("account")
    link_pending("card")

    # ---------------------------------------------------------------- mirrors
    acc_posted = [
        e
        for e in entries
        if e["kind"] == "account"
        and e["status"] == "posted"
        and e["cents"] is not None
        and e["date"] is not None
    ]
    card_credit = [
        e
        for e in entries
        if e["kind"] == "card"
        and e["status"] == "posted"
        and e["direction"] == "in"
        and e["cents"] is not None
        and (e["tx_date"] or e["date"]) is not None
    ]
    by_date = lambda e: e["date"]  # noqa: E731
    for a, p, dc, dd in greedy(
        [e for e in acc_posted if e["direction"] == "out"], pays, lambda a, p: True, by_date
    ):
        a["role"] = "mirror_bill_payment"
        links.append(("mirror_bill_payment", a["key"], p["key"], dd, dc))
    for c, p, dc, dd in greedy(
        card_credit,
        pays,
        lambda c, p: c["res"] == p["res"],
        lambda e: e.get("tx_date") or e["date"],
    ):
        c["role"] = "mirror_card_payment"
        links.append(("mirror_card_payment", c["key"], p["key"], dd, dc))
    free = [e for e in acc_posted if e["role"] == "normal"]
    for f, a, dc, dd in greedy(
        fx_entries, free, lambda f, a: f["direction"] == a["direction"], by_date
    ):
        a["role"] = "mirror_fx"
        links.append(("mirror_fx", a["key"], f["key"], dd, dc))
    free = [
        e
        for e in acc_posted
        if e["role"] == "normal" and e["direction"] == "out" and e["tx_type"] == "OPERACAO_CREDITO"
    ]
    for r, a, dc, dd in greedy(rel_entries, free, lambda r, a: True, by_date):
        r["role"] = "mirror_loan_release"
        a["role"] = "loan_payment"
        links.append(("mirror_loan_release", r["key"], a["key"], dd, dc))

    # ---------------------------------------------------------------- totals
    allents = entries + pays + fx_entries + rel_entries
    for e in allents:
        e["counted"] = (
            e["status"] == "posted"
            and e["kind"] != "bill_payment"
            and e["cents"] is not None
            and e["role"] in ("normal", "loan_payment")
        )
    months = {}
    for e in allents:
        if e["counted"]:
            m = months.setdefault(e["date"].strftime("%Y-%m"), [0, 0])
            m[0 if e["direction"] == "in" else 1] += e["cents"]
    tx = [e for e in entries]
    checks = [e["fx_check"] for e in tx if e.get("fx_check")]
    counts.update(
        {
            "fx_missing_brl": sum(1 for e in tx if e["role"] == "fx_no_brl"),
            "bill_only_fx_check": {
                k: checks.count(k) for k in ("ok", "tax_sized", "odd", "no_reference")
            },
            "card_cross_id_duplicates": {
                "pairs": len(dup_cents),
                "posted_value_removed": brl(sum(dup_cents)),
                "ambiguous_rows": sum(1 for v in cand.values() if v > 1),
                "kept_posted_bt_over_pending_cc": kept_bt,
            },
            "transactions_total": len(tx),
            "account_transactions": sum(1 for e in tx if e["kind"] == "account"),
            "card_transactions": sum(1 for e in tx if e["kind"] == "card"),
            "new_since_previous_cut": sum(1 for e in tx if e["first_seen"] == C),
            "pending": sum(1 for e in tx if e["status"] == "pending"),
            "replaced_by_id": sum(1 for e in tx if e["replaced_by_id"]),
            "replaced_linked": sum(1 for e in tx if e["status"] == "replaced"),
            "matured": sum(1 for e in tx if e["matured"]),
            "bill_payments": len(pays),
            "bill_payments_without_account_debit": len(pays)
            - sum(1 for l in links if l[0] == "mirror_bill_payment"),
            "fx_operations": len(fx_entries),
            "fx_events_seen_not_counted": sum(e["events"] for e in fx_entries),
            "loan_releases": len(rel_entries),
            "loan_releases_counted_unmatched": sum(1 for e in rel_entries if e["counted"]),
            "mirrors": {
                "account_debit_bill_payment": sum(
                    1 for e in tx if e["role"] == "mirror_bill_payment"
                ),
                "card_credit_bill_payment": sum(
                    1 for e in tx if e["role"] == "mirror_card_payment"
                ),
                "account_fx": sum(1 for e in tx if e["role"] == "mirror_fx"),
                "loan_release_mirrored_by_account": sum(
                    1 for e in rel_entries if e["role"] == "mirror_loan_release"
                ),
            },
        }
    )
    excluded = {
        "mirror_bill_payment": 0,
        "mirror_card_payment": 0,
        "mirror_fx": 0,
        "mirror_loan_release": 0,
        "pending": 0,
        "duplicate_cross_id": 0,
    }
    for e in allents:
        if e["cents"] is None:
            continue
        if e["status"] == "pending":
            excluded["pending"] += e["cents"]
        elif e["status"] == "duplicate":
            excluded["duplicate_cross_id"] += e["cents"]
        elif e["role"] in excluded:
            excluded[e["role"]] += e["cents"]
    inflow = sum(v[0] for v in months.values())
    outflow = sum(v[1] for v in months.values())

    led = {
        "cut": C,
        "rules": "increment-2 (Q-008 count-once, D-012 pending)",
        "months": [
            {"month": m, "inflow": brl(v[0]), "outflow": brl(v[1]), "net": brl(v[0] - v[1])}
            for m, v in sorted(months.items())
        ],
        "totals": {
            "inflow": brl(inflow),
            "outflow": brl(outflow),
            "net": brl(inflow - outflow),
            "excluded": {k: brl(v) for k, v in excluded.items()},
        },
        "counts": counts,
    }
    return led, allents, links


def restatements(prev, cur):
    """Closed months (ended by the previous cut) whose totals changed, with row-level causes in plain counts."""
    (pl, pe, _), (cl, ce, _) = prev, cur
    pm, cm = ({m["month"]: m for m in x["months"]} for x in (pl, cl))
    old, new = {e["key"]: e for e in pe}, {e["key"]: e for e in ce}

    def part(e):
        return (
            (e["date"].strftime("%Y-%m"), e["direction"], e["cents"])
            if e and e["counted"]
            else None
        )

    out = []
    for m in sorted(set(pm) | set(cm)):
        zero = {"inflow": "0.00", "outflow": "0.00"}
        a, b = pm.get(m, zero), cm.get(m, zero)
        if m > pl["cut"][:7] or (a["inflow"], a["outflow"]) == (b["inflow"], b["outflow"]):
            continue
        causes = {}
        for k in set(old) | set(new):
            x, y = part(old.get(k)), part(new.get(k))
            if x == y or m not in (x and x[0], y and y[0]):
                continue
            now = new.get(k) and (
                new[k]["role"] if new[k]["status"] == "posted" else new[k]["status"]
            )
            why = (
                "row seen later"
                if k not in old
                else "pending row posted"
                if old[k]["status"] == "pending"
                else "became " + now
                if k in new and x and not y
                else "row values changed"
            )
            causes[why] = causes.get(why, 0) + 1
        out.append(
            {
                "month": m,
                "inflow_before": a["inflow"],
                "inflow_after": b["inflow"],
                "outflow_before": a["outflow"],
                "outflow_after": b["outflow"],
                "inflow_change": brl(cents(b["inflow"]) - cents(a["inflow"])),
                "outflow_change": brl(cents(b["outflow"]) - cents(a["outflow"])),
                "causes": causes,
            }
        )
    return out


def build(conn, cut):
    """Compute the ledger at a cut, disclose restated closed months, and persist the derived tables."""
    led, allents, links = cur = compute(conn, cut)
    prev = conn.execute("SELECT MAX(cut) FROM raw_responses WHERE cut<?", (led["cut"],)).fetchone()[
        0
    ]
    led["restated_closed_months"] = restatements(compute(conn, prev), cur) if prev else []
    conn.executescript(DERIVED)
    for e in sorted(allents, key=lambda e: e["key"]):
        conn.execute(
            "INSERT INTO ledger_entries VALUES (%s)" % ",".join("?" * 20),
            (
                e["key"],
                e["kind"],
                e["label"],
                _iso(e["date"]),
                e["date"].strftime("%Y-%m") if e["date"] else None,
                e["direction"],
                e["cents"],
                e["status"],
                e["role"],
                int(e["counted"]),
                e["first_seen"],
                int(e["matured"]),
                int(e["replaced_by_id"]),
                e.get("tx_type"),
                e.get("descriptor"),
                e.get("cp_id"),
                e.get("cp_person"),
                e.get("mcc"),
                e.get("fx_check"),
                e.get("raw_id"),
            ),
        )
    for l in sorted(links):
        conn.execute("INSERT INTO ledger_links VALUES (?,?,?,?,?)", l)
    conn.commit()
    return led
