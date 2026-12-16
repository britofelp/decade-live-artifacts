#!/usr/bin/env python3
"""Increment 3: copy the four demonstration corrections of increment 2 (runs/corrections-check/u<N>, given at
2026-04-30 and chosen there by a script from the data) into the main store runs/u<N>, given at the store's latest cut.

  python3 docs/research/scripts/inc3_apply_corrections.py

Idempotent: a correction whose kind and params are already in the main store is skipped. The params are decision
keys (hashes), MCCs and ledger keys; no name is read or printed. Each copy is stored with text "demo: ..." so the
report marks it as a demonstration, not the holder's words. Prints counts only.
"""
import os
import sqlite3
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "prototype"))
import decisions as dec  # noqa: E402

TEXT = "demo: copied from runs/corrections-check by inc3_apply_corrections.py (increment 2 demonstration)"

for n in (1, 2, 3):
    src = sqlite3.connect(os.path.join(ROOT, "runs", "corrections-check", "u%d" % n, "store.sqlite"))
    dst = sqlite3.connect(os.path.join(ROOT, "runs", "u%d" % n, "store.sqlite"))
    dec.init(dst)
    cut = dst.execute("SELECT MAX(cut) FROM raw_responses").fetchone()[0]
    have = {(k, p) for k, p in dst.execute("SELECT kind, params FROM corrections")}
    added = []
    for kind, params in src.execute("SELECT kind, params FROM corrections ORDER BY id"):
        if (kind, params) not in have:
            dst.execute("INSERT INTO corrections (cut, kind, params, text) VALUES (?,?,?,?)", (cut, kind, params, TEXT))
            added.append(kind)
    dst.commit()
    print("U%d: %d corrections in the demo store, %d added at cut %s (%s)" % (
        n, src.execute("SELECT COUNT(*) FROM corrections").fetchone()[0], len(added), cut, ", ".join(added) or "none"))
