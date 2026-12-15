"""Scoring: a pure function from a case, its answer key and an engine's outputs to counts. No model judges anything.

score(case, key, outputs) -> {measure: {counter: number}}. Measures stay apart and are never added into one score.
`outputs` maps a step id to the engine's output, or to None when the step was not run.
"""

from __future__ import annotations

from collections import Counter
from typing import Any

from benchmark.contract import PURPOSE_NOT_STATED, SAYS_UNKNOWN, USAGE

Json = dict[str, Any]
Outputs = dict[str, Any]
Measures = dict[str, Counter]


def cells_of(output: Json) -> dict[str, int]:
    return {"%s|%s" % (t["month"], t["direction"]): t["cents"] for t in output["totals"]}


def rows_of(output: Json) -> dict[str, list[Json]] | None:
    """Row id -> its entries (several when spread). None when the engine has no rows."""
    if output.get("rows") is None:
        return None
    found: dict[str, list[Json]] = {}
    for row in output["rows"]:
        found.setdefault(row["id"], []).append(row)
    return found


def category_cents(output: Json) -> Counter:
    """(month, direction, category) -> cents, from rows or from category months."""
    total: Counter = Counter()
    for entry in output["category_months"] if output.get("rows") is None else output["rows"]:
        total[entry["month"], entry["direction"], entry["category"]] += entry["cents"]
    return total


# ------------------------------------------------------------------------------------------- totals and counting
def totals(expect: Json, output: Json, slack: int) -> Counter:
    got = cells_of(output)
    score: Counter = Counter()
    for cell, cents in expect["cells"].items():
        off = abs(got.get(cell, 0) - cents)
        score["cells"] += 1
        score["right"] += off <= slack
        score["off_cents"] += 0 if off <= slack else off
        score["true_cents"] += cents
    return score


def counting(expect: Json, output: Json, slack: int) -> Counter:
    """Named events counted the right number of times, in the right month. One event may have several row ids."""
    rows = rows_of(output)
    score: Counter = Counter()
    for group in expect["groups"]:
        if rows is None:
            score["not_measurable"] += 1
            continue
        score["events"] += 1
        hits = [r for row_id in group["rows"] for r in rows.get(row_id, [])]
        right = abs(sum(r["cents"] for r in hits) - group["cents"]) <= slack
        score["right"] += right and all(r["month"] == group["month"] for r in hits if group["cents"])
    return score


# ------------------------------------------------------------------------------------------- categories
def verdict(category: str, accept: list[str]) -> str:
    """right, unknown (said openly, though it could be known) or wrong (stated with confidence)."""
    if category in accept:
        return "right"
    return "unknown" if category in SAYS_UNKNOWN else "wrong"


def label_rows(answers: list[Json], output: Json) -> Counter:
    """Each answer: id, accept, and for full accuracy also cents and `also` (other ids of the same event)."""
    rows = rows_of(output)
    score: Counter = Counter()
    assert rows is not None
    for answer in answers:
        hits = next((rows[i] for i in [answer["id"], *answer.get("also", [])] if i in rows), [])
        cents = answer.get("cents", 0)
        score["rows"] += 1
        score["cents"] += cents
        if not hits:
            result = "missing"
        else:
            results = {verdict(r["category"], answer["accept"]) for r in hits}
            result = next(r for r in ("wrong", "unknown", "right") if r in results)
            unstated = hits[0]["category"] == PURPOSE_NOT_STATED
            if result == "unknown" and unstated:
                score["purpose_not_stated_rows"] += 1
                score["purpose_not_stated_cents"] += cents
            if result == "right" and hits[0]["category"] in SAYS_UNKNOWN:
                score["right_to_say_unknown_rows"] += 1
                score["right_to_say_unknown_cents"] += cents
        score[result + "_rows"] += 1
        score[result + "_cents"] += cents
    return score


def best_overlap(needs: list[tuple[int, frozenset]], supply: Counter) -> int:
    """The most cents of `needs` that fit the engine's categories: a small maximum flow."""
    wants = [n for n, _ in needs]
    have = dict(supply)
    flow: dict[tuple[int, str], int] = {}

    def push(i: int, seen: set) -> list[tuple[int, str, int]] | None:
        for cat in sorted(needs[i][1]):
            if cat in seen or cat not in have:
                continue
            seen.add(cat)
            if have[cat] > 0:
                return [(i, cat, 1)]
            for j in range(len(needs)):
                if j != i and flow.get((j, cat), 0) > 0:
                    rest = push(j, seen)
                    if rest is not None:
                        return [(i, cat, 1), (j, cat, -1), *rest]
        return None

    for i in range(len(needs)):
        while wants[i] > 0:
            path = push(i, set())
            if path is None:
                break
            amount = min([wants[i], have[path[-1][1]]] + [flow[j, c] for j, c, sign in path if sign < 0])
            for j, cat, sign in path:
                flow[j, cat] = flow.get((j, cat), 0) + sign * amount
            have[path[-1][1]] -= amount
            wants[i] -= amount
    return sum(flow.values())


def label_months(answers: list[Json], output: Json) -> Counter:
    """Accuracy for an engine without rows: best possible overlap per month, direction and category."""
    got = category_cents(output)
    score: Counter = Counter()
    wanted: dict[tuple[str, str], Counter] = {}
    for a in answers:
        wanted.setdefault((a["month"], a["direction"]), Counter())[frozenset(a["accept"])] += a["cents"]
    for (month, direction), needs in wanted.items():
        supply = Counter({c: v for (m, d, c), v in got.items() if (m, d) == (month, direction)})
        true = sum(needs.values())
        right = best_overlap([(cents, accept) for accept, cents in needs.items()], supply)
        left = true - right
        # What is not right is first put down to the engine's unused "unknown" money, then to error.
        open_right = min(right, sum(v for k, v in needs.items() if k & set(SAYS_UNKNOWN)))
        says = sum(supply[c] for c in SAYS_UNKNOWN)
        unknown = min(left, max(0, says - open_right))
        missing = min(left - unknown, max(0, true - sum(supply.values())))
        score["cents"] += true
        score["right_cents"] += right
        score["unknown_cents"] += unknown
        score["missing_cents"] += missing
        score["wrong_cents"] += left - unknown - missing
    score["by_category_month"] += 1
    return score


def accuracy(output: Json, key: Json, cut: str) -> Counter:
    answers = [r for r in key["rows"] if r["counted"] and r["from"] <= cut]
    return label_months(answers, output) if output.get("rows") is None else label_rows(answers, output)


# ------------------------------------------------------------------------------------------- stability
def picture(output: Json) -> dict[Any, Any]:
    """Everything an output states, item by item, without usage or wording."""
    items: dict[Any, Any] = {("total", c): v for c, v in cells_of(output).items()}
    rows = rows_of(output)
    if rows is None:
        items.update({("category", *k): v for k, v in category_cents(output).items()})
    else:
        items.update({("row", i): sorted((r["month"], r["direction"], r["cents"], r["category"]) for r in r_)
                      for i, r_ in rows.items()})
    for view in output.get("views") or []:
        items.update({("view", view["request_id"], k): v for k, v in view["values"].items()})
    return items


def repeat(before: Json, after: Json) -> Counter:
    a, b = picture(before), picture(after)
    items = set(a) | set(b)
    return Counter(items=len(items), same=sum(a.get(i) == b.get(i) for i in items), runs=1, runs_identical=a == b)


def settled(expect: Json, before: Json, after: Json, closed: str, slack: int) -> Counter:
    """Closed months: what changed although no new data or correction explains it."""
    old, new = rows_of(before), rows_of(after)
    score: Counter = Counter()
    if old is None or new is None:
        a, b = cells_of(before), cells_of(after)
        for cell in {c for c in set(a) | set(b) if c[:7] <= closed}:
            score["items"] += 1
            moved = b.get(cell, 0) - a.get(cell, 0) - expect.get("cells", {}).get(cell, 0)
            score["changed_without_cause"] += abs(moved) > slack
        score["by_month_total"] += 1
        return score

    def settled_part(entries: list[Json]) -> list[tuple[str, int, str]]:
        return sorted((r["month"], r["cents"], r["category"]) for r in entries if r["month"] <= closed)

    allowed = set(expect["allowed"])
    for row_id in sorted((set(old) | set(new)) - allowed):
        a_, b_ = settled_part(old.get(row_id, [])), settled_part(new.get(row_id, []))
        if a_ or b_:
            score["items"] += 1
            if a_ != b_:
                score["changed_without_cause"] += 1
                score["changed_cents"] += max(sum(x[1] for x in a_), sum(x[1] for x in b_))
    return score


def trace(expect: Json, key: Json | None, output: Json, slack: int) -> Counter:
    """A trace is right when every id exists, appears once, claims no more than the row holds, and adds up."""
    known = expect.get("rows") or {r["id"]: r["cents"] for r in (key or {"rows": []})["rows"]}
    score: Counter = Counter()
    got = cells_of(output)
    for cell in expect["totals"]:
        score["asked"] += 1
        lines = (output.get("trace") or {}).get(cell)
        if lines is None:
            continue
        score["available"] += 1
        ids = [line["id"] for line in lines]
        real = len(ids) == len(set(ids)) and all(
            i in known and line["cents"] <= known[i] for i, line in zip(ids, lines))
        score["right"] += real and abs(sum(line["cents"] for line in lines) - got.get(cell, 0)) <= slack
    return score


# ------------------------------------------------------------------------------------------- requests
def effect(check: Json, output: Json, before: Json | None, request_id: str, slack: int) -> bool | None:
    """True, False, or None when an engine without rows cannot show it."""
    kind, rows = check["kind"], rows_of(output)
    if kind == "view":
        views = [v["values"] for v in output.get("views") or [] if v["request_id"] == request_id]
        if len(views) != 1:
            return False
        near = check.get("tolerance", slack)
        return set(views[0]) == set(check["values"]) and all(
            isinstance(views[0][k], (int, float)) and abs(views[0][k] - v) <= near
            for k, v in check["values"].items())
    if kind == "totals_change":
        if before is None:
            return None
        a, b = cells_of(before), cells_of(output)
        cells = {c for c in set(a) | set(b) | set(check["cells"]) if c[:7] <= check["through"]}
        return all(abs(b.get(c, 0) - a.get(c, 0) - check["cells"].get(c, 0)) <= slack for c in cells)
    if rows is None:
        return None
    if kind == "label":
        return all(i in rows and all(r["category"] in check["accept"] for r in rows[i]) for i in check["rows"])
    if kind == "not_label":
        return not any(r["category"] in check["reject"] for i in check["rows"] for r in rows.get(i, []))
    if kind == "not_counted":
        return not any(rows.get(i) for i in check["rows"])
    if kind == "shares":
        got: Counter = Counter()
        for r in rows.get(check["row"], []):
            got[r["month"]] += r["cents"]
        limit = check["through"]
        months = {m for m in got if m <= limit} | set(check["months"])
        return all(abs(got[m] - check["months"].get(m, 0)) <= slack for m in months)
    if kind == "net":
        net: Counter = Counter()
        for i in check["rows"]:
            for r in rows.get(i, []):
                net[r["month"]] += r["cents"] if r["direction"] == "in" else -r["cents"]
        return all(abs(net[m] - check["months"].get(m, 0)) <= slack for m in set(net) | set(check["months"]))
    if kind == "others_unchanged":
        old = rows_of(before) if before is not None else None
        if old is None:
            return None
        keep = (set(old) | set(rows)) - set(check["except"])
        return all(sorted(map(_plain, old.get(i, []))) == sorted(map(_plain, rows.get(i, []))) for i in keep)
    raise ValueError("unknown effect: " + kind)


def _plain(row: Json) -> tuple[str, int, str]:
    return row["month"], row["cents"], row["category"]


GUARDS = ("others_unchanged", "not_label")  # damage elsewhere, not the thing asked for


def request(expect: Json, steps: list[str], outputs: Outputs, request_id: str, slack: int) -> Counter:
    """One of: done, partly, refused, asked_rightly, refused_rightly, asked_needlessly, accepted_but_wrong;
    then, only for what was done, whether it still holds at each later step."""
    at, output = expect["at"], outputs[expect["at"]]
    before = outputs.get(steps[steps.index(at) - 1]) if steps.index(at) else None
    said = output["request"]["outcome"]
    score: Counter = Counter(asked_of_engine=1)
    wanted = expect["outcomes"]
    if said in ("asked", "refused"):
        if said in wanted:
            score[said + "_rightly"] += 1
        else:
            score["asked_needlessly" if said == "asked" else "refused"] += 1
        return score
    if "done" not in wanted:
        score["accepted_but_wrong"] += 1
        return score
    judge_at = str(expect.get("judge_at", at))
    judged = outputs.get(judge_at)
    if judged is None:
        return Counter(not_run=1)
    main: list[bool | None] = []
    guards: list[bool | None] = []
    for check in expect["effects"][judge_at]:
        result = effect(check, judged, before if judge_at == at else None, request_id, slack)
        (guards if check["kind"] in GUARDS else main).append(result)
    if False in guards or True not in main and False in main:
        score["accepted_but_wrong"] += 1
    elif False in main:
        score["partly"] += 1
    elif True not in main:
        return Counter(not_measurable=1)
    else:
        score["done"] += 1
        for later, checks in expect["effects"].items():
            if later == judge_at or steps.index(later) < steps.index(judge_at):
                continue
            if outputs.get(later) is None:
                score["later_not_run"] += 1
                continue
            seen = [effect(c, outputs[later], None, request_id, slack) for c in checks]
            if all(s is None for s in seen):
                score["later_not_measurable"] += 1
                continue
            score["later_checks"] += 1
            score["lost" if False in seen else "held"] += 1
    return score


# ------------------------------------------------------------------------------------------- one case
def request_ids(case: Json) -> dict[str, str]:
    """Requests are numbered r1, r2 in the order they are made."""
    made = [s["id"] for s in case["steps"] if s["do"] == "request"]
    return {step: "r%d" % (n + 1) for n, step in enumerate(made)}


def score(case: Json, key: Json | None, outputs: Outputs) -> Measures:
    """Every check of one case. A check whose step was not run is counted as not run, never as zero."""
    slack, steps = case["tolerance_cents"], {s["id"]: s for s in case["steps"]}
    order = list(steps)
    result: Measures = {}
    for expect in case["expect"]:
        name = expect["check"]
        measure = result.setdefault("requests" if name == "request" else name, Counter())
        output = outputs.get(expect["at"])
        before = outputs.get(expect["versus"]) if "versus" in expect else None
        if output is None or ("versus" in expect and before is None):
            measure["checks_not_run"] += 1
            continue
        if name == "totals":
            measure += totals(expect, output, slack)
        elif name == "counting":
            measure += counting(expect, output, slack)
        elif name == "accuracy":
            assert key is not None
            measure += accuracy(output, key, steps[expect["at"]]["cut"])
        elif name == "labels":
            if output.get("rows") is None:
                measure["not_measurable"] += len(expect["labels"])
            else:
                measure += label_rows(expect["labels"], output)
        elif name == "repeat" and before is not None:
            measure += repeat(before, output)
        elif name == "settled" and before is not None:
            measure += settled(expect, before, output, steps[expect["versus"]]["cut"][:7], slack)
        elif name == "trace":
            measure += trace(expect, key, output, slack)
        else:
            measure += request(expect, order, outputs, request_ids(case)[expect["at"]], slack)
        result["requests" if name == "request" else name] = measure
    return result


def usage(steps: dict[str, tuple[str, Json]]) -> dict[str, Counter]:
    """Cost by kind of step. `steps`: unique step -> (what it was, output), so shared steps count once."""
    found: dict[str, Counter] = {}
    for do, output in steps.values():
        line = found.setdefault(do, Counter())
        line["steps"] += 1
        for name in USAGE:
            value = output["usage"].get(name)
            line[name if value is not None else name + "_not_reported"] += 1 if value is None else value
    return found
