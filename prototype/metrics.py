"""Measurements (measurement contract in .claude/commands/decade-build.md), written to runs/<user>/metrics.json."""

import glob
import json
import os


def _load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def flips(a, b):
    """Contract: same transaction in cuts k and k+1, different label, no correction in between, no new transaction
    sharing its key. Changes with a new transaction on the key are listed apart, not hidden."""
    old = {r["row"]: r for r in a["rows"]}
    fresh = {r["key"] for r in b["rows"] if r["row"] not in old}
    out = {
        "from": a["cut"],
        "to": b["cut"],
        "compared": 0,
        "flips": [],
        "changed_with_new_rows_on_key": [],
        "changed_by_correction": 0,
    }
    for r in b["rows"]:
        o = old.get(r["row"])
        if not o:
            continue
        out["compared"] += 1
        if o["label"] == r["label"]:
            continue
        if r["source"] == "user":
            out["changed_by_correction"] += 1
        else:
            item = {
                "key": r["key"],
                "before": o["label"],
                "after": r["label"],
                "decision": r["decision"],
            }
            out["changed_with_new_rows_on_key" if r["key"] in fresh else "flips"].append(item)
    return out


def write(out_root):
    ans = [_load(p) for p in sorted(glob.glob(os.path.join(out_root, "cut-*", "analysis.json")))]
    first = {}
    with open(os.path.join(out_root, "ledger.jsonl"), encoding="utf-8") as f:
        for line in f:
            r = json.loads(line)
            first.setdefault(r["cut"], r)
    m = {
        "cost_vs_change": [
            {
                k: r[k]
                for k in (
                    "cut",
                    "transactions_total",
                    "new_since_previous_cut",
                    "keys_total",
                    "new_keys",
                    "new_keys_to_model",
                    "model_calls",
                    "tokens_in",
                    "tokens_out",
                    "cost_usd",
                    "wall_time_s",
                )
            }
            for _, r in sorted(first.items())
        ],
        "cost_note": "first run of each cut",
        "flips": [flips(a, b) for a, b in zip(ans, ans[1:])],
        "unknown_share": [
            {
                "cut": a["cut"],
                "unknown": a["unknown"],
                "purpose_not_stated": a["purpose_not_stated"],
            }
            for a in ans
        ],
    }
    for name in ("warm", "cold"):
        found = [
            _load(p)
            for p in sorted(
                glob.glob(os.path.join(out_root, name + "-check", "cut-*", "result*.json"))
            )
        ]
        m[name + "_determinism"] = found
    with open(os.path.join(out_root, "metrics.json"), "w", encoding="utf-8") as f:
        json.dump(m, f, sort_keys=True, indent=1)
    return m
