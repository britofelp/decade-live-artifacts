"""Direction 2: each payee resolved once into the fixed categories, then code.

Same labelling as ours, with its own model calls. A request has a place to go only if it gives
one payee one of the existing categories, as in cashflow/engines/engines.py.
"""

from __future__ import annotations

from cashflow.decide import judgment

from benchmark.adapters._pipeline import Pipeline
from benchmark.adapters._shared import Json


class ENGINE(Pipeline):
    name = "resolve_once"
    reserve = 0.02

    def no_place_for(self, proposal: Json) -> str | None:
        params = proposal["params"]
        if (
            proposal["kind"] == "reclassify"
            and params["label"] in judgment.CATEGORIES
            and not {"min_cents", "max_cents"} & set(params)
        ):
            return None
        return (
            "a fixed schema of one category per payee has no place for this %s" % proposal["kind"]
        )
