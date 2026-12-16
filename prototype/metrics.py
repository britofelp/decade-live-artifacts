"""Measurements written to runs/<user>/metrics.json (contract: .claude/commands/decade-build.md)."""

from __future__ import annotations

import glob
import json
import os
from collections.abc import Mapping
from typing import Any, TypedDict

Output = Mapping[str, Any]  # a run's own JSON output, read back; analysis.py owns its shape


class Flip(TypedDict):
    key: str
    before: str
    after: str
    decision: int | None


# Labels that moved between two consecutive cuts, by why they moved.
CutComparison = TypedDict(
    "CutComparison",
    {
        "from": str,
        "to": str,
        "compared": int,
        "flips": list[Flip],
        "changed_with_new_rows_on_key": list[Flip],
        "changed_by_correction": int,
    },
)


def _load(path: str) -> Any:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def flips(a: Output, b: Output) -> CutComparison:
    """Contract: same transaction in cuts k and k+1, different label, no correction in between, no
    new transaction sharing its key. Changes with a new transaction on the key are listed apart, not
    hidden."""
    old = {r["row"]: r for r in a["rows"]}
    fresh = {r["key"] for r in b["rows"] if r["row"] not in old}
    out: CutComparison = {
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
        # a large guess is shown as not confirmed: its stored label is the one that may not move
        was, now = o.get("likely") or o["label"], r.get("likely") or r["label"]
        if was == now:
            continue
        if r["source"] == "user":
            out["changed_by_correction"] += 1
        else:
            item: Flip = {
                "key": r["key"],
                "before": was,
                "after": now,
                "decision": r["decision"],
            }
            out["changed_with_new_rows_on_key" if r["key"] in fresh else "flips"].append(item)
    return out


def write(out_root: str) -> Output:
    """Read every run output under out_root and write metrics.json beside them."""
    ans = [_load(p) for p in sorted(glob.glob(os.path.join(out_root, "cut-*", "analysis.json")))]
    first: dict[str, Output] = {}
    with open(os.path.join(out_root, "ledger.jsonl"), encoding="utf-8") as f:
        for line in f:
            r = json.loads(line)
            first.setdefault(r["cut"], r)
    m: dict[str, Any] = {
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
