"""Direction 3: the model writes one function at the first step. It runs unchanged on every later
month, in the project's sandbox (cashflow/engines/sandbox.py), and is rewritten only when the person
makes a request.
"""

from __future__ import annotations

from typing import Any

from cashflow.engines import engines, sandbox

from benchmark.adapters._ai import BY_ROW, FORMAT, AiEngine, Answer, months_of
from benchmark.adapters._shared import Json, counted, recall, remember
from benchmark.contract import Output, Step
from benchmark.paid import PaidCalls


def run(code: str, rows: list[Json], deny: set[str]) -> Answer:
    raw, why = sandbox.run(code, engines.code_rows(rows, deny))
    if why:
        raise ValueError("the code stopped: " + why)
    if not isinstance(raw, dict) or not isinstance(raw.get("labels"), dict):
        raise ValueError("analyse(rows) returned no labels")
    keys = {"r%d" % n: r["key"] for n, r in enumerate(rows, 1)}  # engines.code_rows numbers them so
    changed = raw.get("row_changes") or {}
    if not isinstance(changed, dict) or set(changed) - set(keys):
        raise ValueError("row_changes needs {row id: {month: cents}}")
    shown = engines.normal(
        raw, {key: str(raw["labels"].get(i, "(no label)")) for i, key in keys.items()}, 1
    )
    return Answer(shown, raw, {keys[i]: months_of(parts, 1) for i, parts in changed.items()})


class ENGINE(AiEngine):
    name = "ai_code"

    def answer(self, step: Step, conn: Any, led: Json, calls: PaidCalls) -> Output:
        rows, deny = counted(conn, step.cut)
        code = recall(step.workdir, "code", None)
        requests = self.requests(step, conn, rows, deny)
        if code is not None and step.do != "request":
            return self.translate(step, rows, run(code, rows, deny), requests)
        prompt, names = engines.code_prompt(rows, step.cut, deny)
        if code is not None:
            asked = self.as_text(requests)
            if not asked:  # nothing could be sent
                return self.translate(step, rows, run(code, rows, deny), requests)
            prompt += engines.rewrite_text(code, asked)

        def usable(text: str) -> tuple[str, Answer]:
            written = engines.code_block(text)
            return written, run(written, rows, deny)

        code, got = self.ask(
            step,
            calls,
            engines.AI_CODE + FORMAT % (step.rules, BY_ROW),
            prompt,
            names + [r["text"] for r in requests if r["text"]],
            deny,
            usable,
        )
        remember(step.workdir, "code", code)
        return self.translate(step, rows, got, requests)
