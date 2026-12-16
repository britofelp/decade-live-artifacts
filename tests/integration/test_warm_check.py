"""The warm check against the files of the main store: what may differ is named, and nothing else may."""

import json
import os

from tests.helpers.world import CUTS

from cashflow.paths import under


def line(out):
    return next(x for x in out.splitlines() if "vs main" in x)


def test_only_the_record_numbers_differ_after_the_main_store_went_on(env):
    for c in CUTS[:3]:
        env.cut(c)
    env.main("--correct", "reclassify", "--cut", CUTS[2], "--key", next(
        r["key"] for r in env.analysis(CUTS[2])["rows"] if r["row"].endswith("|shop-0")), "--label", "health")  # fmt: skip
    env.cut(CUTS[2])
    rc, out = env.main("--warm-check", "--cut", CUTS[2])
    assert rc == 0, out
    assert "ledger.json identical, labels and totals identical" in line(out)
    assert "DIFFERENT" not in line(out)
    assert "record numbers" in line(out)


def test_a_label_that_moved_is_still_called_different(env):
    for c in CUTS[:2]:
        env.cut(c)
    p = os.path.join(under(env.root).output(7), "cut-" + CUTS[1], "analysis.json")
    with open(p, encoding="utf-8") as f:
        an = json.load(f)
    an["rows"][0]["label"] = "cash"
    with open(p, "w", encoding="utf-8") as f:
        json.dump(an, f)
    _, out = env.main("--warm-check", "--cut", CUTS[1])
    assert "labels and totals DIFFERENT" in line(out)
