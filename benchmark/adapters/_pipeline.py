"""The three engines that decide each payee once and let code do the rest (cashflow/decide/judgment.py,
analysis.py).

They differ in two things only: whether a model may decide what the rules cannot, and which
requests have a place to go. A person would see a preview and confirm it. Here nobody looks, so
every valid proposal is confirmed: a wrong reading of a request counts against the engine in
full.
"""

from __future__ import annotations

from typing import Any

from cashflow.analyse.analysis import analyse
from cashflow.decide import corrections, judgment

from benchmark.adapters._shared import Adapter, Json, from_decisions, recall, remember
from benchmark.contract import Output, Step
from benchmark.paid import PaidCalls


class Pipeline(Adapter):
    def answer(self, step: Step, conn: Any, led: Json, calls: PaidCalls) -> Output:
        client = calls if self.uses_model and step.model != "none" else None
        requests: list[Json] = recall(step.workdir, "requests", [])
        result = None
        if step.do == "request":
            result, correction = self.request(step, conn, client)
            requests.append(
                {"id": step.request_id, "shape": step.answer_shape, "correction": correction}
            )
            remember(step.workdir, "requests", requests)
        rows = judgment.resolve(conn, step.cut, client)
        notes: list[str] = []
        output = from_decisions(conn, rows, analyse(conn, rows, led), requests, notes)
        return {**output, "request": result, "notes": notes}

    def request(self, step: Step, conn: Any, client: PaidCalls | None) -> tuple[Json, int | None]:
        """Our own text-to-operation step -> (what the person is told, id of the correction
        stored)."""
        got = corrections.propose(conn, step.cut, step.text, client)
        if got.get("code") == "invalid" and got["calls"]:  # the one retry every engine gets
            got = corrections.propose(conn, step.cut, step.text, client)
        if got["status"] == "which_one":
            return {"outcome": "asked", "message": got["question"]}, None
        if got["status"] != "proposed":
            return {"outcome": "refused", "message": got["reason"]}, None
        no = self.no_place_for(got)
        if no:
            corrections.discard(conn, got["id"])
            return {"outcome": "refused", "message": no}, None
        done = corrections.confirm(conn, got["id"])
        if done["status"] != "confirmed":
            return {"outcome": "refused", "message": done.get("reason", "")}, None
        return {"outcome": "done", "message": got["summary"]}, done["correction"]

    def no_place_for(self, proposal: Json) -> str | None:
        return None
