"""One-off payments of each user at every month, with months counted by payment type (before) and by payee (now).

    python3 docs/worklog/research/scripts/one_off_check.py [--runs-root .]

It reads copies in memory, changes nothing and calls no model.
"""

from __future__ import annotations

import argparse
import os
import sqlite3
import sys
from contextlib import closing
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))
sys.path.insert(0, ROOT)

from cashflow import paths  # noqa: E402
from cashflow.decide import judgment as jd
from cashflow.analyse import oneoff
from cashflow.analyse import report
from cashflow.web import ui_data as ud
from cashflow.util import brl


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--runs-root", default=paths.ROOT, help="the folder that holds storage/ and outputs/")
    a = ap.parse_args()
    for n in (1, 2, 3):
        path = paths.under(a.runs_root).main(n)
        with closing(sqlite3.connect("file:%s?mode=ro" % path, uri=True)) as main_store:
            store = sqlite3.connect(":memory:")
            main_store.backup(store)
        for cut in ud.cuts_of(store):
            with closing(ud.as_of(store, cut)) as conn:
                rows = report._at(conn, cut, "U%d" % n)[1]
                with mock.patch.object(jd, "party_key", lambda k: k):
                    before = oneoff.keys(conn, rows, (), (), cut)
                now = oneoff.keys(conn, rows, (), (), cut)
            said = [
                "%d, R$%s" % (len(k), brl(sum(e["cents"] for e in rows if e["key"] in k)))
                for k in (before, now)
            ]
            print("U%d %s  before %s  now %s" % (n, cut[:7], *said))
        store.close()


if __name__ == "__main__":
    main()
