"""How often would a taught rule raise a question? (docs/architecture.md, section 4)

In memory, on the committed stores: the category of every payee with 3 or more payments is taught at
November 2025, and every later payment is judged by cashflow/decide/stretched.py. Counts and sums
only. Run from the repository root:

    PYTHONPATH=. python3 docs/worklog/research/scripts/rule_stretch_trial.py
"""

import sqlite3

from cashflow.decide import decisions as dec
from cashflow.decide import judgment as jd
from cashflow.decide import stretched
from cashflow.web import ui_data as ud

AT = "2025-11-30"

for n in (1, 2, 3):
    src = sqlite3.connect("file:storage/main/u%d.sqlite?mode=ro" % n, uri=True)
    mem = sqlite3.connect(":memory:")
    src.backup(mem)
    mem.execute("DROP TRIGGER IF EXISTS corrections_no_delete")
    mem.execute("DELETE FROM corrections")
    mem.commit()
    last = ud.cuts_of(mem)[-1]
    rows = ud.View(mem, "U%d" % n, last).rows
    payees: dict = {}
    for e in rows:
        if e["label"] not in jd.INTERNAL and not e["dkey"].startswith(("label:", "row:")):
            payees.setdefault(e["party"], []).append(e)
    by, rules, later = {}, 0, 0
    for party, g in payees.items():
        if sum(e["date"] <= AT for e in g) < stretched.HISTORY:
            continue
        rules, later = rules + 1, later + sum(e["date"] > AT for e in g)
        cid = dec.add_correction(mem, AT, "reclassify", {"party": party, "label": "housing"}, "x")
        by.update({e["key"]: cid for e in g})
    far = stretched.find(mem, rows, last, by)
    print(
        "U%d: %d rules, %d later payments, %d asked about in %d questions, R$%.2f"
        % (
            n,
            rules,
            later,
            len(far),
            len({(f["correction"], f["first"]) for f in far.values()}),
            sum(e["cents"] for e in rows if e["key"] in far) / 100,
        )
    )
