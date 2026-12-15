"""How often the question "is this the payment you corrected before?" would come up.

The stores hold few corrections, so this pretends that the person had corrected every payee without
an id, which is the most it could ever ask. Run every month of the three users. Prints counts only.

  python3 docs/research/scripts/reworded_payments_check.py --runs-root runs
"""

import argparse
import os
import sqlite3
import sys

ROOT = os.path.abspath(__file__)
for _ in range(4):
    ROOT = os.path.dirname(ROOT)
sys.path.insert(0, os.path.join(ROOT, "prototype"))

import judgment as jd  # noqa: E402
import reworded  # noqa: E402
import ui_data as ud  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--runs-root", default=os.path.join(ROOT, "runs"))
    a = ap.parse_args()
    for user in (1, 2, 3):
        path = os.path.join(a.runs_root, "u%d" % user, "store.sqlite")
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
