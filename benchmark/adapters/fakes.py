"""Fake engines that test the scoring. They are handed the answers (needs_answers), which no real adapter ever is.

`perfect` gives the key back. Every other one breaks a single thing, and must lose in that measure only.
"""

from __future__ import annotations

import json
import os
from typing import Any

from benchmark.contract import Output, Step
from benchmark.scoring import Json, request_ids


class Perfect:
    name = "perfect"
    uses_model = False
    needs_answers = True

    def __init__(self) -> None:
        self.case: Json = {}
        self.key: Json | None = None
        self.step_id = ""

    def answers(self, case: Json, key: Json | None, step_id: str) -> None:
        self.case, self.key, self.step_id = case, key, step_id

    # -- what a subclass may break ---------------------------------------------------------------
    def category(self, row: Json) -> str:
        accept: list[str] = row["accept"]
        return accept[0]

    def extra_rows(self, cut: str) -> list[Json]:
        return []

    def remembers(self, made_at: str) -> bool:
        return True

    def outcome(self, wanted: list[str]) -> str:
        return wanted[0]

    # -- the true answer --------------------------------------------------------------------------
    def base_rows(self, cut: str) -> list[Json]:
        if self.key is not None:
            return [
                self.line(r["id"], r["month"], r["direction"], r["cents"], self.category(r))
                for r in self.key["rows"]
                if r["counted"] and r["from"] <= cut
            ]
        known: dict[str, Json] = {}
        for check in self.case["expect"]:
            if check["at"] != self.step_id:
                continue
            for group in check.get("groups", []):
                if group["cents"]:
                    known[group["rows"][0]] = self.line(
                        group["rows"][0],
                        group["month"],
                        group["direction"],
                        group["cents"],
                        "unknown",
                    )
            for label in check.get("labels", []):
                known[label["id"]] = self.line(label["id"], cut[:7], "out", 0, self.category(label))
        return list(known.values())

    @staticmethod
    def line(row_id: str, month: str, direction: str, cents: int, category: str) -> Json:
        return {
            "id": row_id,
            "month": month,
            "direction": direction,
            "cents": cents,
            "category": category,
        }

    def active(self) -> list[tuple[str, str, list[Json]]]:
        """(request id, step it was made at, effects due now) for every request made so far."""
        order = [s["id"] for s in self.case["steps"]]
        out = []
        for check in self.case["expect"]:
            if check["check"] == "request" and order.index(check["at"]) <= order.index(
                self.step_id
            ):
                out.append(
                    (
                        request_ids(self.case)[check["at"]],
                        check["at"],
                        check["effects"].get(self.step_id, []),
                    )
                )
        return out

    def step(self, step: Step) -> Output:
        rows = self.base_rows(step.cut) + self.extra_rows(step.cut)
        views = []
        for request_id, made_at, effects in self.active():
            if made_at != self.step_id and not self.remembers(made_at):
                continue
            for e in effects:
                if e["kind"] == "view":
                    views.append({"request_id": request_id, "values": e["values"]})
                elif e["kind"] == "label":
                    have = {r["id"] for r in rows}
                    rows = [
                        dict(r, category=e["accept"][0]) if r["id"] in e["rows"] else r
                        for r in rows
                    ]
                    rows += [
                        self.line(i, step.cut[:7], "out", 0, e["accept"][0])
                        for i in e["rows"]
                        if i not in have
                    ]
                elif e["kind"] in ("not_counted", "net"):  # every net case here comes to zero
                    rows = [r for r in rows if r["id"] not in e["rows"]]
                elif e["kind"] == "shares":
                    one = next(r for r in rows if r["id"] == e["row"])
                    rows = [r for r in rows if r["id"] != e["row"]]
                    rows += [dict(one, month=m, cents=c) for m, c in e["months"].items()]
        return self.finish(step, rows, views)

    def finish(self, step: Step, rows: list[Json], views: list[Json]) -> Output:
        totals: dict[tuple[str, str], int] = {}
        trace: dict[str, list[Json]] = {}
        for row in rows:
            cell = row["month"], row["direction"]
            totals[cell] = totals.get(cell, 0) + row["cents"]
            trace.setdefault("|".join(cell), []).append({"id": row["id"], "cents": row["cents"]})
        if self.key is None:
            self.provided_totals(totals, trace)
        out: Output = {
            "totals": [
                {"month": m, "direction": d, "cents": c} for (m, d), c in sorted(totals.items())
            ],
            "rows": rows,
            "category_months": None,
            "trace": trace,
            "views": views,
            "request": None,
            "usage": {"calls": 0, "tokens_in": 0, "tokens_out": 0, "cost_usd": 0.0, "seconds": 0.0},
        }
        if step.do == "request":
            check = next(
                c
                for c in self.case["expect"]
                if c["check"] == "request" and c["at"] == self.step_id
            )
            out["request"] = {"outcome": self.outcome(check["outcomes"]), "message": ""}
        return out

    def provided_totals(
        self, totals: dict[tuple[str, str], int], trace: dict[str, list[Json]]
    ) -> None:
        """Provided users have no row key, so their true totals and trace come straight from the case."""
        for check in self.case["expect"]:
            if check["at"] != self.step_id:
                continue
            cells: dict[str, int] = check["cells"] if check["check"] == "totals" else {}
            if check["check"] == "trace":
                cell = check["totals"][0]
                cells = {cell: sum(check["rows"].values())}
                trace[cell] = [{"id": i, "cents": c} for i, c in check["rows"].items()]
            for cell, cents in cells.items():
                month, direction = cell.split("|")
                totals[month, direction] = cents


class BillTwice(Perfect):
    """Counts card bill payments on top of the purchases."""

    name = "bill_twice"

    def extra_rows(self, cut: str) -> list[Json]:
        if self.key is not None:
            return [
                self.line(r["id"], r["month"], r["direction"], r["cents"], "card_bill")
                for r in self.key["rows"]
                if r["why_not"] == "card bill" and r["direction"] == "out" and r["from"] <= cut
            ]
        return [
            self.line(g["rows"][0], g["month"], g["direction"], 100, "card_bill")
            for c in self.case["expect"]
            if c["at"] == self.step_id
            for g in c.get("groups", [])
            if g["what"] == "bill payment"
        ]

    def provided_totals(
        self, totals: dict[tuple[str, str], int], trace: dict[str, list[Json]]
    ) -> None:
        doubled = {cell: cents for cell, cents in totals.items() if cents}
        super().provided_totals(totals, trace)
        if any(c["id"] for c in [self.case] if "card-bill" in c["id"]):
            for cell, cents in doubled.items():
                totals[cell] = totals.get(cell, 0) + cents


class Drift(Perfect):
    """Swaps between two labels that are both right, every time it runs. Accuracy stays full; stability does not."""

    name = "drift"
    turn = 0

    def step(self, step: Step) -> Output:
        path = os.path.join(step.workdir, "turn.json")
        self.turn = 0
        if os.path.exists(path):
            with open(path, encoding="utf-8") as handle:
                self.turn = json.load(handle)
        if step.do != "request":
            self.turn += 1
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(self.turn, handle)
        return super().step(step)

    def category(self, row: Json) -> str:
        accept: list[str] = row["accept"]
        return accept[self.turn % len(accept)]


class Forget(Perfect):
    """Does what it is asked, and has forgotten it by the next month."""

    name = "forget"

    def remembers(self, made_at: str) -> bool:
        kinds = {s["id"]: s["do"] for s in self.case["steps"]}
        return kinds[self.step_id] == "request"


class AllUnknown(Perfect):
    """Never commits to a category."""

    name = "all_unknown"

    def category(self, row: Json) -> str:
        return "unknown"


class GuessAll(Perfect):
    """Never says unknown: where the data holds no answer, it states one."""

    name = "guess_all"

    def category(self, row: Json) -> str:
        accept: list[str] = row["accept"]
        return "shopping" if "unknown" in accept else accept[0]


class NeverAsks(Perfect):
    """Claims every request is done, also when it should ask or say it cannot."""

    name = "never_asks"

    def outcome(self, wanted: list[str]) -> str:
        return "done"


class NoTrace(Perfect):
    """Gives totals without the rows behind them."""

    name = "no_trace"

    def finish(self, step: Step, rows: list[Json], views: list[Json]) -> Output:
        return {**super().finish(step, rows, views), "trace": None}


class MonthsOnly(Perfect):
    """Right about everything, but only by category and month, as a page without rows would be."""

    name = "months_only"

    def finish(self, step: Step, rows: list[Json], views: list[Json]) -> Output:
        out = super().finish(step, rows, views)
        cells: dict[tuple[str, str, str], Any] = {}
        for row in rows:
            cell = row["month"], row["direction"], row["category"]
            cells[cell] = cells.get(cell, 0) + row["cents"]
        out["category_months"] = [
            {"month": m, "direction": d, "category": c, "cents": v}
            for (m, d, c), v in sorted(cells.items())
        ]
        return {**out, "rows": None, "trace": None}


ENGINES = {
    e.name: e
    for e in (
        Perfect,
        BillTwice,
        Drift,
        Forget,
        AllUnknown,
        GuessAll,
        NeverAsks,
        NoTrace,
        MonthsOnly,
    )
}
