"""Scan every stored prompt (llm_calls in every store under runs/u<N>) and every HTML / JSON output for values from
that user's customer_data.json (name tokens and ids, built in memory by privacy.load_holder). Prints counts only.
Usage: python3 docs/worklog/research/scripts/holder_scan.py"""
import glob
import os
import re
import sqlite3
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))
sys.path.insert(0, ROOT)
from cashflow import paths  # noqa: E402
from cashflow.decide import privacy as pv
from cashflow import cli as run


def hits(text, h):
    words = re.findall(r"[a-z]+", pv.fold(text))
    return sum(1 for w in words if w in h["tokens"]) + sum(pv.digits(text).count(i) for i in h["ids"])


for n in (1, 2, 3):
    h = pv.load_holder(os.path.join(run.find_export(os.path.join(ROOT, "data", "openfinance"), n), "customer_data.json"))
    base = paths.RUNS.output(n)
    prompts = [0, 0, 0]  # prompts scanned, prompts with a hit, of which written before the holder list
    for db in glob.glob(os.path.join(base, "**", "store.sqlite"), recursive=True):
        c = sqlite3.connect(db)
        for (p,) in c.execute("SELECT prompt FROM llm_calls"):
            prompts[0] += 1
            prompts[1] += hits(p or "", h) > 0
        c.close()
    files = [0, 0]
    for ext in ("html", "json", "jsonl"):
        for f in glob.glob(os.path.join(base, "**", "*." + ext), recursive=True):
            files[0] += 1
            with open(f, encoding="utf-8", errors="replace") as fh:
                files[1] += hits(fh.read(), h) > 0
    print("U%d prompts scanned %d, with a holder value %d; html/json files scanned %d, with a holder value %d"
          % (n, prompts[0], prompts[1], files[0], files[1]))
