#!/usr/bin/env python3
"""Increment 3: scan the committed analyses (analyses/u<N>.md) and the generated HTML (runs/u<N>/report/) for every
value of every user's customer_data.json and for CPF / CNPJ shapes. Prints counts only, never a value.

  python3 docs/worklog/research/scripts/inc3_scan_analyses.py

Checks, per file, against all three users' customer_data (a value of another user counts too):
  values   every string leaf of 3+ characters, folded (case and accents), as a substring of the folded file
  tokens   every word of 4+ letters in those strings that is not banking/category vocabulary (privacy.SAFE),
           as a whole word
  ids      every 11- or 14-digit number in customer_data, inside the file's digits-only runs
  shapes   CPF-shaped (000.000.000-00 or 11 bare digits) and CNPJ-shaped numbers
  persons  every word of 4+ letters, not banking/category vocabulary, in the descriptors of the rows the privacy
           filter treats as a person or a withheld name (runs/u<N>/store.sqlite), as a whole word
"""
import glob
import json
import os
import re
import sqlite3
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))
sys.path.insert(0, ROOT)
from cashflow import paths  # noqa: E402
from cashflow.decide import privacy as pv
from cashflow import cli as run

CPF = re.compile(r"(?<![\d])\d{3}\.?\d{3}\.?\d{3}-?\d{2}(?![\d])")
CNPJ = re.compile(r"(?<!\d)\d{2}\.?\d{3}\.?\d{3}/?\d{4}-?\d{2}(?!\d)")

values, toks, ids = set(), set(), set()
for n in (1, 2, 3):
    with open(os.path.join(run.find_export(os.path.join(ROOT, "data", "openfinance"), n), "customer_data.json"),
              encoding="utf-8") as f:
        data = json.load(f)

    def walk(x):
        if isinstance(x, dict):
            for v in x.values():
                walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)
        elif isinstance(x, (str, int)) and not isinstance(x, bool):
            s = str(x).strip()
            if len(s) >= 3:
                values.add(pv.fold(s))
            toks.update(t for t in re.findall(r"[a-z]+", pv.fold(s)) if len(t) >= 4 and t not in pv.SAFE)
            if len(pv.digits(s)) in (11, 14):
                ids.add(pv.digits(s))
    walk(data)

persons = set()
for n in (1, 2, 3):
    conn = sqlite3.connect(paths.HERE.main(n))
    deny = pv.deny_words(conn)
    for kind, desc, cp_id, cp_person in conn.execute(
            "SELECT kind, descriptor, cp_id, cp_person FROM ledger_entries WHERE counted=1"):
        if pv.classify(kind, desc or "", cp_id, cp_person, deny)[0] in ("person", "withheld"):
            persons.update(t for t in pv.unknown_words(pv.tokens(desc or "")) if len(t) >= 4 and t not in pv.SAFE)
    conn.close()

# short generic values (country codes, enums, "true") would match anything: keep values that hold a letter run of 4+
# or 6+ digits
values = {v for v in values if re.search(r"[a-z]{4,}|\d{6,}", v)}
print("customer_data: %d distinct values, %d name-like tokens, %d ids (11 or 14 digits); %d person-name tokens from "
      "the rows" % (len(values), len(toks), len(ids), len(persons)))
files = sorted(glob.glob(os.path.join(ROOT, "analyses", "u*.md")) + glob.glob(os.path.join(paths.HERE.outputs, "u[123]",
                                                                                          "report", "analysis.*")))
for p in files:
    with open(p, encoding="utf-8") as f:
        text = f.read()
    low = pv.fold(text)
    words = set(re.findall(r"[a-z]+", low))
    runs_ = re.findall(r"\d+", text)
    print("%-40s values %d  tokens %d  persons %d  ids %d  CPF-shaped %d  CNPJ-shaped %d" % (
        os.path.relpath(p, ROOT), sum(1 for v in values if v in low), len(words & toks), len(words & persons),
        sum(1 for i in ids if any(i in r for r in runs_)), len(CPF.findall(text)), len(CNPJ.findall(text))))
