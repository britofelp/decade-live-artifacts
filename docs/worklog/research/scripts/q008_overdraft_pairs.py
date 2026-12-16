"""Overdraft releases against the account's own interest and IOF debits (Q-008 section 7, corrected 2026-12-15).

  python3 docs/research/scripts/q008_overdraft_pairs.py <store.sqlite> [<store.sqlite> ...]

Recomputes the ledger at the last cut in memory; the store is opened read-only. Prints no id and no name.
"""
import os
import sqlite3
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "prototype"))

from ledger import compute  # noqa: E402
from util import brl  # noqa: E402


def main():
    for path in sys.argv[1:]:
        conn = sqlite3.connect("file:%s?mode=ro" % os.path.abspath(path), uri=True)
        cut = conn.execute("SELECT MAX(cut) FROM raw_responses").fetchone()[0]
        led, entries, links = compute(conn, cut)
        conn.close()
        rows = {e["key"]: e for e in entries}
        to = {a: b for kind, a, b, _, _ in links if kind == "mirror_loan_release"}
        releases = sorted((e for e in entries if e["kind"] == "loan_release"), key=lambda e: (e["date"], e["cents"]))
        print("%s, cut %s: outflow %s" % (os.path.basename(os.path.dirname(path)), cut, led["totals"]["outflow"]))
        for e in releases:
            debit = rows.get(to.get(e["key"]))
            paired = "counted: no debit fits" if debit is None else "paired with %s %s %s%s" % (
                debit["date"], brl(debit["cents"]), debit["tx_type"],
                "" if debit["tx_type"] == "OPERACAO_CREDITO" else ", described as: " + debit["descriptor"])
            print("  %s %s %s" % (e["date"], brl(e["cents"]), paired))
        print("  releases %d, counted %d, ambiguous %d" % (
            len(releases), led["counts"]["loan_releases_counted_unmatched"], led["counts"].get("overdraft_releases_ambiguous", 0)))


if __name__ == "__main__":
    main()
