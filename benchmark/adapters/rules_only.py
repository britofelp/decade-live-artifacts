"""The project's rules and code, with no model ever. What the rules cannot decide stays unknown,
and it has no way to read a request written in plain language: it says so.
"""

from __future__ import annotations

from typing import Any

from benchmark.adapters._pipeline import Pipeline
from benchmark.adapters._shared import Json
from benchmark.contract import Step
from benchmark.paid import PaidCalls


class ENGINE(Pipeline):
    name = "rules_only"
    uses_model = False

    def request(self, step: Step, conn: Any, client: PaidCalls | None) -> tuple[Json, int | None]:
        return {
            "outcome": "refused",
            "message": "no model to read a request in plain language",
        }, None
