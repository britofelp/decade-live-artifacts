"""Direction 1: the model gets every row at every step and returns the whole analysis. It keeps
only the requests.
"""

from __future__ import annotations

from typing import Any

from cashflow.engines import engines

from benchmark.adapters._ai import BY_PAYEE, FORMAT, AiEngine, Answer, months_of
from benchmark.adapters._shared import Json, counted
from benchmark.contract import Output, Step
from benchmark.paid import PaidCalls


def changes(raw: Json, refs: dict[str, str], rows: list[Json]) -> dict[str, dict[str, int]]:
    """A transaction is named by payee, day and amount. Two alike are taken in order, once each."""
    out: dict[str, dict[str, int]] = {}
    for item in raw.get("row_changes") or []:
        if not (isinstance(item, list) and len(item) == 4):
            raise ValueError("row_changes needs [ref, day, amount, {month: amount}]")
        ref, day, amount, parts = item
        same = [
            r["key"]
            for r in rows
            if (r["dkey"], r["date"], r["cents"]) == (refs.get(ref), day, engines._int(amount, 100))
            and r["key"] not in out
        ]
        if not same:
            raise ValueError(
                "row_changes names a transaction that is not in the data: %s %s" % (ref, day)
            )
        out[same[0]] = months_of(parts, 100)
    return out


class ENGINE(AiEngine):
    name = "regenerate"

    def answer(self, step: Step, conn: Any, led: Json, calls: PaidCalls) -> Output:
        rows, deny = counted(conn, step.cut)
        requests = self.requests(step, conn, rows, deny)
        prompt, refs, names = engines.regenerate_prompt(
            rows, step.cut, deny, self.as_text(requests)
        )

        def usable(text: str) -> Answer:
            raw = engines.last_json(text)
            return Answer(engines.read_regenerated(text, refs, rows), raw, changes(raw, refs, rows))

        got = self.ask(
            step,
            calls,
            engines.REGENERATE + FORMAT % (step.rules, BY_PAYEE),
            prompt,
            names + [r["text"] for r in requests if r["text"]],
            deny,
            usable,
            len(rows),
        )
        return self.translate(step, rows, got, requests)
