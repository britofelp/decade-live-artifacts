"""How often the question "is this the payment you corrected before?" would come up.

The stores hold few corrections, so this pretends that the person had corrected every payee without
an id, which is the most it could ever ask. Run every month of the three users. Prints counts only.

  python3 docs/worklog/research/scripts/reworded_payments_check.py --runs-root .
"""

import argparse
import os
import sqlite3
import sys

ROOT = os.path.abspath(__file__)
for _ in range(5):
    ROOT = os.path.dirname(ROOT)
sys.path.insert(0, ROOT)

from cashflow import paths  # noqa: E402
from cashflow.decide import judgment as jd
from cashflow.decide import reworded
from cashflow.web import ui_data as ud


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--runs-root", default=paths.ROOT, help="the folder that holds storage/ and outputs/")
    a = ap.parse_args()
    for user in (1, 2, 3):
        path = paths.under(a.runs_root).main(user)
        main_store = sqlite3.connect("file:%s?mode=ro" % path.replace("?", "%3f"), uri=True)
        for cut in ud.cuts_of(main_store):
            conn = ud.as_of(main_store, cut)
            ud.build(conn, cut)
            rows = jd.resolve(conn, cut, None)
            real = {e["same_as"]["party"] for e in rows if "same_as" in e}
            parties = sorted({reworded.party(e) for e in rows if e["dkey"].startswith("desc:")})
            number = {k: n for n, k in enumerate(parties, 1)}
            found = set()
            for old, n in number.items():  # one at a time: the new payee must not count as corrected
                cor = {"id": n, "cut": cut, "kind": "reclassify"}
                cor["params"] = {"party": old, "label": "corrected"}
                by = {e["key"]: n for e in rows if reworded.party(e) == old}
                found |= {(x["old"], x["party"]) for x in reworded.find(rows, [cor], by)}
            out = (user, cut, len(parties), len(found), len(real))
            print("U%d %s payees without an id %3d  asked at most %d  with real corrections %d" % out)
            conn.close()
        main_store.close()


if __name__ == "__main__":
    main()
