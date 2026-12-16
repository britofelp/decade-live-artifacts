#!/usr/bin/env python3
"""Increment 4: the brief's four example requests and two view requests, typed in Portuguese, on a copy of U1 at
2026-04-30, then later cuts with the model off. Payees are chosen here from the data; no name is printed.

  python3 docs/worklog/research/scripts/inc4_real_requests.py prepare --src <runs/u1> --work <dir>   # copy, trimmed to the cut
  python3 -m cashflow --user 1 --cut 2026-04-30 --runs-root <dir> --export-dir <export>
  python3 docs/worklog/research/scripts/inc4_real_requests.py ask --work <dir> --export-dir <export> --budget <model_budget.json>
  python3 -m cashflow --user 1 --cut 2026-05-31 (then 06-30, 07-31) ... --model none
  python3 docs/worklog/research/scripts/inc4_real_requests.py check --work <dir> --export-dir <export>    # holding, and the scan
  python3 docs/worklog/research/scripts/inc4_real_requests.py sweep --src <copy of a store.sqlite> --export-dir <export>  # no call
"""
import argparse
import json
import os
import re
import shutil
import sqlite3
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))
sys.path.insert(0, ROOT)
from cashflow.decide import corrections
from cashflow.decide import decisions as dec
from cashflow.decide import judgment as jd
from cashflow.decide import names
from cashflow.decide import privacy as pv
from cashflow.ingest.ledger import build
from cashflow.llm import ClaudeCodeClient
from cashflow.util import brl

CUT = "2026-04-30"


def prepare(a):
    d = os.path.join(a.work, "u1")
    os.makedirs(d, exist_ok=True)
    p = os.path.join(d, "store.sqlite")
    shutil.copyfile(os.path.join(a.src, "store.sqlite"), p)
    c = sqlite3.connect(p)
    for (t,) in c.execute("SELECT name FROM sqlite_master WHERE type='trigger'").fetchall():
        c.execute("DROP TRIGGER " + t)
    c.execute("DELETE FROM decisions WHERE correction IS NOT NULL")
    c.execute("DELETE FROM corrections")
    c.execute("DROP TABLE IF EXISTS correction_proposals")
    for t in ("raw_responses", "sync_log", "llm_calls", "decisions", "pseudonyms"):
        c.execute("DELETE FROM %s WHERE cut>?" % t, (CUT,))
    c.execute("DELETE FROM llm_calls WHERE fields_sent LIKE '%request%'")
    c.commit()
    dec.init(c)
    print("prepared at", c.execute("SELECT MAX(cut) FROM raw_responses").fetchone()[0])


def pick(conn):
    """-> (rent payee, cancelling pair, how many of each). Local only."""
    rows, deny = jd.counted_rows(conn), pv.deny_words(conn)
    hidden, visible = names.payees(conn, rows, deny, CUT)
    raw = dict(conn.execute("SELECT key, descriptor FROM ledger_entries"))

    def word(h):
        ws = [t for t in pv.tokens(raw[h["rows"][0]["key"]]) if t in pv.NAMES]
        return ws[0] if ws else None
    monthly = []
    for n, h in hidden.items():
        out = [e for e in h["rows"] if e["direction"] == "out" and e["tx_type"] == "PIX"]
        if word(h) and n.startswith("Person") and len({e["month"] for e in out}) >= 4:
            monthly.append((len({e["month"] for e in out}) / len(out), sum(e["cents"] for e in out), n, word(h)))
    who = {e["key"]: n for n, h in hidden.items() for e in h["rows"]}
    by = {}
    for e in rows:
        by.setdefault(e["cents"], []).append(e)
    pairs = []
    for c, v in by.items():  # an amount seen exactly twice, once out and once in, both with a named payee
        v = sorted(v, key=lambda e: e["direction"], reverse=True)
        if len(v) == 2 and [e["direction"] for e in v] == ["out", "in"] and all(e["key"] in who and word(hidden[who[e["key"]]]) for e in v):
            pairs.append((c, [who[e["key"]] for e in v], [word(hidden[who[e["key"]]]) for e in v]))
    return max(monthly) if monthly else None, max(pairs) if pairs else None, len(monthly), len(pairs)


def show(i, label, r, words):
    r = json.loads(json.dumps(r, ensure_ascii=False))
    text = r.get("summary") or r.get("reason") or r.get("question")
    for w in words:
        text = re.sub(re.escape(w), "<name>", text, flags=re.I)
    print("%d. %s -> %s%s, calls %d: %s" % (i, label, r["status"], " (%s)" % r["code"] if "code" in r else "", r["calls"], text))
    if r["status"] == "which_one":
        print("   candidates:", len(r["candidates"]))
    if r["status"] == "proposed":
        print("   rows %d, category cells moved %d, params %s" % (r["rows_total"], len(r["preview"]["months"]), sorted(r["params"])))
        if r["preview"]["view"]:
            v = r["preview"]["view"]
            print("   view:", {k: v[k] for k in ("group_by", "measure", "direction")}, "groups", len(v["groups"]), "total", v["total"],
                  "total share", v.get("total_share"), {k: x for k, x in r["params"].items() if k not in ("keys",)})


def ask(a):
    conn = sqlite3.connect(os.path.join(a.work, "u1", "store.sqlite"))
    dec.init(conn)
    client = ClaudeCodeClient(a.budget)
    rent, pair, n_rent, n_pair = pick(conn)
    print("payees with a monthly PIX:", n_rent, "| cancelling pairs:", n_pair)
    reqs = [("rent", "Aquele PIX mensal pra %s é meu aluguel" % rent[3].capitalize(), [rent[2]], [rent[3]]),
            ("tax", a.tax, [], []),
            ("cancel", "O PIX de R$ {0} que mandei pra {1} e os R$ {0} que recebi de {2} se anulam".format(
                brl(pair[0]).replace(".", ","), *[w.capitalize() for w in pair[2]]), pair[1], pair[2]),
            ("dog", "Comece a acompanhar quanto eu gasto com meu cachorro", [], []),
            ("view 1", "Quanto gasto por mês em restaurantes acima de R$ 200?", [], []),
            ("view 2", "Que parte da minha renda vai para mercado, mês a mês?", [], [])]
    for i, (label, text, choice, words) in enumerate(reqs, 1):
        if a.only and label not in a.only.split(","):
            continue
        r = corrections.propose(conn, CUT, text, client)
        show(i, label, r, words)
        answers = []
        while r["status"] == "which_one" and len(answers) < 3:
            answers.append(choice[r["nth"] - 1])
            r = corrections.propose(conn, CUT, text, client, answers)
            show(i, label + " (answered)", r, words)
        if r["status"] == "proposed" and a.confirm:
            print("  ", corrections.confirm(conn, r["id"])["summary"])
    print("calls and cost of this run:", json.dumps(client.snapshot()))


def check(a):
    conn = sqlite3.connect(os.path.join(a.work, "u1", "store.sqlite"))
    cors = [(i, k, json.loads(p)) for i, k, p in conn.execute("SELECT id, kind, params FROM corrections ORDER BY id")]
    for d in sorted(x for x in os.listdir(os.path.join(a.work, "u1")) if x.startswith("cut-")):
        with open(os.path.join(a.work, "u1", d, "analysis.json"), encoding="utf-8") as f:
            an = json.load(f)
        hits = []
        for i, k, _ in cors:
            ids = {x for (x,) in conn.execute("SELECT id FROM decisions WHERE correction=?", (i,))}
            hits.append("#%d %s %d" % (i, k, {
                "reclassify": lambda: sum(r["decision"] in ids for r in an["rows"]),
                "spread": lambda: sum(r["spread_by"] == i for r in an["rows"]),
                "cancel": lambda: sum(r["cancelled_by"] == i for r in an["rows"]),
                "track": lambda: sum(t["rows"] for t in an["themes"] if t["correction"] == i),
                "view": lambda: sum(len(v["rows"]) for v in an.get("views", []) if v["correction"] == i)}[k]()))
        calls = conn.execute("SELECT COUNT(*) FROM llm_calls WHERE cut=?", (d[4:],)).fetchone()[0]
        print(d, "reconciles", an["reconciles_with_ledger"], "| rows hit:", ", ".join(hits), "| model calls at this cut:", calls)
    # scan: every stored prompt of a request, against person-row words, withheld payees' words and the holder's values
    rows, deny = jd.counted_rows(conn), pv.deny_words(conn)
    hidden, visible = names.payees(conn, rows, deny, "2026-07-31")
    hid = {t for h in hidden.values() for s in h["sets"] for t in s if t not in pv.SAFE and len(t) > 2}
    values = set()

    def walk(x):
        if isinstance(x, dict):
            for v in x.values():
                walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)
        elif isinstance(x, (str, int)) and not isinstance(x, bool) and len(str(x)) > 5:
            values.add(pv.fold(x))
    with open(os.path.join(a.export_dir, "customer_data.json"), encoding="utf-8") as f:
        walk(json.load(f))
    bodies = [p for (p,) in conn.execute("SELECT prompt FROM llm_calls WHERE fields_sent LIKE '%request%'")]
    n = {"prompts": len(bodies), "name_or_person_row_words": 0, "withheld_payee_words": 0, "customer_data_values": 0,
         "customer_data_enum_or_bank_vocabulary": 0, "cpf_like": 0}
    for b in bodies:
        d = json.loads(b)
        sent = " ".join([d["request"]] + [x["name"] for x in d["refs"]])
        toks = set(re.findall("[a-z]+", pv.fold(sent)))
        n["name_or_person_row_words"] += len({t for t in toks if t not in pv.SAFE and (t in deny or t in pv.NAMES)})
        # words of a withheld payee that a visible merchant also has, and ordinary request words, are not names
        n["withheld_payee_words"] += len({t for t in toks if t in hid and t not in visible and t not in names.COMMON})
        types = [pv.fold(t) for t in d["types"]]
        for v in values:  # a product type that is part of a transaction type name, or plain bank vocabulary, is counted apart
            plain = any(v in t for t in types) or pv.tokens(v) and not re.search(r"\d", v) and not pv.unknown_words(pv.tokens(v))
            n["customer_data_enum_or_bank_vocabulary" if plain else "customer_data_values"] += v in pv.fold(b)
        n["cpf_like"] += len(pv.CPF_LIKE.findall(b))
    print("scan:", json.dumps(n))


def sweep(a):
    """Every word of every withheld payee of a store, as "o pix para <word> é meu aluguel", with a model that only
    records what it is sent. No real call. Counts only."""
    src = sqlite3.connect(a.src)
    conn = sqlite3.connect(":memory:")
    src.backup(conn)
    cut = conn.execute("SELECT MAX(cut) FROM raw_responses").fetchone()[0]
    build(conn, cut)
    rows, deny = jd.counted_rows(conn), pv.deny_words(conn)
    hidden, visible = names.payees(conn, rows, deny, cut)
    words = sorted({t for h in hidden.values() for s in h["sets"] for t in s if len(t) > 1 and t not in pv.SAFE})
    n = {"payees_withheld": len(hidden), "words": len(words), "one": 0, "which_one": 0, "nobody": 0, "left_as_typed": 0,
         "ordinary_word_left_as_typed": 0,
         "gate_refuses": 0}
    for w in words:
        r = names.resolve(conn, rows, deny, cut, "o pix para %s é meu aluguel" % w)
        k = "nobody" if "nobody" in r else "which_one" if "which" in r else "one"
        if k == "one" and w in pv.tokens(r["text"]):
            k = "left_as_typed" if w not in names.COMMON else "ordinary_word_left_as_typed"
        n[k] += 1
        try:
            pv.assert_clean(r.get("text", ""), deny)
        except pv.PrivacyError:
            n["gate_refuses"] += 1
    print(json.dumps(n))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=("prepare", "ask", "check", "sweep"))
    ap.add_argument("--src")
    ap.add_argument("--work")
    ap.add_argument("--export-dir")
    ap.add_argument("--budget")
    ap.add_argument("--only")
    ap.add_argument("--confirm", action="store_true")
    ap.add_argument("--tax", default="Distribua aquele imposto anual pelos meses do ano")
    args = ap.parse_args()
    if args.export_dir:
        pv.load_holder(os.path.join(args.export_dir, "customer_data.json"))
    {"prepare": prepare, "ask": ask, "check": check, "sweep": sweep}[args.cmd](args)
