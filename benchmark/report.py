"""Turns case results into one table per engine: by bucket, measures side by side, never one score."""

from __future__ import annotations

from collections import Counter
from typing import Any

from benchmark.scoring import Json, usage

# measure -> lines: (what it says, numerator, denominator)
LINES: dict[str, list[tuple[str, str, str]]] = {
    "accuracy": [
        ("right, by value", "right_cents", "cents"),
        ("right, by rows", "right_rows", "rows"),
        ("  of these, rightly said unknown (rows)", "right_to_say_unknown_rows", "rows"),
        ("wrong and stated, by value", "wrong_cents", "cents"),
        ("wrong and stated, by rows", "wrong_rows", "rows"),
        ("unknown but knowable, by value", "unknown_cents", "cents"),
        ("unknown but knowable, by rows", "unknown_rows", "rows"),
        ("  of these, 'purpose not stated' (value)", "purpose_not_stated_cents", "cents"),
        ("  of these, 'purpose not stated' (rows)", "purpose_not_stated_rows", "rows"),
        ("missing from the analysis, by rows", "missing_rows", "rows"),
    ],
    "labels": [
        ("named rows right", "right_rows", "rows"),
        ("named rows wrong and stated", "wrong_rows", "rows"),
        ("named rows unknown but knowable", "unknown_rows", "rows"),
    ],
    "totals": [
        ("monthly totals right", "right", "cells"),
        ("money off, of the true total", "off_cents", "true_cents"),
    ],
    "counting": [("named events counted right", "right", "events")],
    "repeat": [
        ("items the same on the same input", "same", "items"),
        ("runs fully the same", "runs_identical", "runs"),
    ],
    "settled": [("closed items changed without cause", "changed_without_cause", "items")],
    "requests": [
        (name.replace("_", " "), name, "asked_of_engine")
        for name in (
            "done",
            "partly",
            "refused",
            "asked_needlessly",
            "accepted_but_wrong",
            "asked_rightly",
            "refused_rightly",
        )
    ]
    + [("still holding later", "held", "later_checks"), ("lost later", "lost", "later_checks")],
    "trace": [("trace available", "available", "asked"), ("trace right", "right", "asked")],
}
BUCKETS = ("happy", "sad", "edge")


def summarise(results: list[Json]) -> Json:
    """engine, then bucket, measure and run. Counts are kept, so every percentage can show what it is made of."""
    runs = sorted({r["run"] for r in results})
    buckets: Json = {}
    for bucket in (*BUCKETS, "all"):
        chosen = [r for r in results if bucket in ("all", r["bucket"])]
        per_run: Json = {}
        for run in runs:
            pooled: dict[str, Counter] = {}
            for result in chosen:
                if result["run"] == run:
                    for name, counts in result["measures"].items():
                        pooled.setdefault(name, Counter()).update(counts)
            per_run[str(run)] = {name: dict(c) for name, c in pooled.items()}
        buckets[bucket] = {"status": dict(Counter(r["status"] for r in chosen)), "runs": per_run}
    cost: Json = {}
    for run in runs:
        steps: dict[str, Any] = {}
        for result in results:
            if result["run"] == run:
                steps.update(
                    {name: (s["do"], {"usage": s["usage"]}) for name, s in result["steps"].items()}
                )
        cost[str(run)] = {do: dict(line) for do, line in usage(steps).items()}
    first = results[0] if results else {"engine": "-", "model": "-"}
    return {
        "engine": first["engine"],
        "model": first["model"],
        "buckets": buckets,
        "usage": cost,
        "not_run": sorted({(r["case"], r["why"]) for r in results if r["status"] == "not_run"}),
        "errors": sorted({(r["case"], r["why"]) for r in results if r["status"] == "error"}),
    }


def share(counts: list[Json], top: str, bottom: str) -> str:
    """ "97.5% (39/40)", with the lowest and highest run when there are several. No checks -> "not measured"."""
    pairs = [(c.get(top, 0), c.get(bottom, 0)) for c in counts if c.get(bottom, 0)]
    if not pairs:
        return "not measured"
    if any(c.get("by_category_month") for c in counts) and bottom == "rows":
        return "not measured"
    rates = [100.0 * a / b for a, b in pairs]
    a, b = sum(p[0] for p in pairs), sum(p[1] for p in pairs)
    if bottom.endswith("cents"):
        made_of = "R$ %s of %s" % (format(a / 100, ",.2f"), format(b / 100, ",.2f"))
    else:
        made_of = "%d/%d" % (a, b)
    spread = "" if len(pairs) < 2 else "; runs %.1f to %.1f%%" % (min(rates), max(rates))
    return "%.1f%% (%s%s)" % (100.0 * a / b, made_of, spread)


def text(summary: Json) -> str:
    out = ["", "Engine %s, model %s" % (summary["engine"], summary["model"])]
    for bucket in (*BUCKETS, "all"):
        part = summary["buckets"][bucket]
        state = part["status"]
        if not state:
            continue
        out.append(
            "\n%s: %d case runs finished, %d not run, %d failed"
            % (bucket, state.get("ok", 0), state.get("not_run", 0), state.get("error", 0))
        )
        for measure, lines in LINES.items():
            counts = [run.get(measure, {}) for run in part["runs"].values()]
            skipped = sum(
                c.get("checks_not_run", 0) + c.get("not_run", 0) + c.get("later_not_run", 0)
                for c in counts
            )
            if not any(counts):
                continue
            notes = []
            if skipped:
                notes.append("%d checks not run, not in the figures" % skipped)
            if any(c.get("by_category_month") for c in counts):
                notes.append("scored by category and month, because the engine gives no rows")
            if any(c.get("by_month_total") for c in counts):
                notes.append("compared by monthly total, because the engine gives no rows")
            unmeasured = sum(
                c.get("not_measurable", 0) + c.get("later_not_measurable", 0) for c in counts
            )
            if unmeasured:
                notes.append("%d not measurable without rows" % unmeasured)
            out.append("  %s%s" % (measure, " [" + "; ".join(notes) + "]" if notes else ""))
            for label, top, bottom in lines:
                value = share(counts, top, bottom)
                quiet = bottom == "asked_of_engine" and not any(c.get(top) for c in counts)
                if not quiet and value != "not measured":
                    out.append("    %-44s %s" % (label, value))
    out.append("\ncost, each shared step counted once")
    for run, kinds in summary["usage"].items():
        for do in ("first_run", "new_month", "same_again", "request"):
            line = kinds.get(do)
            if line:
                numbers = []
                for name in ("calls", "tokens_in", "tokens_out", "cost_usd", "seconds"):
                    missing = line.get(name + "_not_reported", 0)
                    if missing == line["steps"]:
                        numbers.append(name + " not reported")
                    else:
                        average = line.get(name, 0) / (line["steps"] - missing)
                        note = " (%d not reported)" % missing if missing else ""
                        numbers.append("%s %s each%s" % (name, format(average, ",.4g"), note))
                out.append(
                    "  run %s  %-10s %3d steps  %s" % (run, do, line["steps"], ", ".join(numbers))
                )
    for title, entries in (("not run", summary["not_run"]), ("failed", summary["errors"])):
        for case_id, why in entries:
            out.append("  %s: %s (%s)" % (title, case_id, why))
    return "\n".join(out)
