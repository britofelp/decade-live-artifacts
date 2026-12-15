"""The two AI directions of the brief (prototype/engines.py), translated to the contract.

Added to both prompts, word for word the same: the contract's counting rules, and an output
format that lets the engine say what the contract asks for (an outcome per request, rows that
count differently, the keys of a figure). Nothing in it comes from a case. Numbers the engine
states are passed on as stated, also when its sums do not match its rows.

Neither engine says which rows are behind a total, so `trace` is None. `rows` are the categories
the engine gave to the rows it was shown, with the cents it was shown, unless it says that a
request changed them.
"""

from __future__ import annotations

import re
from typing import Any

import engines
import sandbox

from benchmark import costs
from benchmark.adapters._shared import Adapter, Json, category, line, recall, remember, view, wanted
from benchmark.contract import Output, Step
from benchmark.paid import PaidCalls

DEFAULT_MODEL = "haiku"  # the same for both: the comparison is between directions, not models

FORMAT = """

%s
The rows you get already follow these rules.

The answer has two more fields, about the person's requests. Without requests, leave them empty.
  "request_outcomes": {"<request number>": {"outcome": "done", "partly", "refused" or "asked", "message": "<one sentence in Portuguese>"}}, one entry per request. "asked" means it cannot be carried out until the person answers a question: put the question in the message, and change nothing for it.
  "row_changes": %s. Only for transactions that, because of a request, count in other months, with another amount, or not at all. List every month the transaction then counts in; {} means it no longer counts. Your sums must already include this. Show no month after the last one of the period.
When a request says which entries its figure needs, use exactly those as the keys of its table, each with the single column "value"."""  # noqa: E501

BY_PAYEE = '[["K1", "YYYY-MM-DD", <its amount>, {"YYYY-MM": <amount>}], ...]'
BY_ROW = '{"<row id>": {"YYYY-MM": <cents>}}'


class Answer:
    """What came back: the engine's own shape (engines.normal), plus the two fields above."""

    def __init__(self, shown: Json, raw: Json, changes: dict[str, dict[str, int]]) -> None:
        self.shown, self.raw, self.changes = shown, raw, changes


class AiEngine(Adapter):
    def tier(self, step: Step) -> str:
        named = step.model[7:] if step.model.startswith("claude:") else DEFAULT_MODEL
        if named not in costs.OUT:
            raise SystemExit("no such model for the AI engines: " + named)
        return named

    @staticmethod
    def requests(step: Step, conn: Any, rows: list[Json], deny: set[str]) -> list[Json]:
        """Every request so far, names masked; the memory of both engines. `text` is None
        if a name may be left in it."""
        made: list[Json] = recall(step.workdir, "requests", [])
        if step.do == "request":
            made.append(
                {
                    "id": step.request_id,
                    "given": step.cut,
                    "text": masked(step, conn, rows, deny),
                    "shape": step.answer_shape,
                }
            )
            remember(step.workdir, "requests", made)
        return made

    @staticmethod
    def as_text(requests: list[Json]) -> list[Json]:
        out = []
        for r in (r for r in requests if r["text"]):
            text = r["text"]
            if r["shape"]:
                text += " [figure: %s; entries: %s]" % (
                    "a share, as a percentage"
                    if r["shape"]["unit"].startswith("ratio")
                    else "an amount",
                    r["shape"]["keys"],
                )
            out.append({"id": number(r), "given": r["given"], "text": text})
        return out

    def ask(
        self,
        step: Step,
        calls: PaidCalls,
        system: str,
        prompt: str,
        values: list[str],
        deny: set[str],
        usable: Any,
        size: int = 0,
    ) -> Any:
        """One question, one more try if the reply cannot be used, as engines.Calls.ask."""
        engines.pv.assert_clean(prompt, deny, " ".join(values))
        model, kind = self.tier(step), "regenerate" if self.name == "regenerate" else "code"
        expected = costs.dollars(kind, model, *costs.tokens(kind, len(system) + len(prompt), size))
        calls.reserve = 2 * expected  # the longest recorded reply was 1.8 times the expected one
        why = "no reply"
        for turn in range(2):
            reply = calls.call(
                model,
                system,
                prompt
                if not turn
                else prompt + "\n\nYour previous reply could not "
                "be used: " + why + ". Reply again in full.",
            )
            if reply["ok"]:
                try:
                    return usable(reply["text"])
                except (ValueError, sandbox.Refused) as error:
                    why = str(error)[:300]
            else:
                why = reply["error"] or "no reply"
        raise RuntimeError("no complete analysis in two replies: " + why)

    def translate(
        self, step: Step, rows: list[Json], answer: Answer, requests: list[Json]
    ) -> Output:
        notes: list[str] = []
        out = []
        for row in rows:
            label = category(answer.shown["labels"][row["key"]], notes)
            parts = answer.changes.get(row["key"], {row["month"]: row["cents"]})
            out += [line(row, month, cents, label) for month, cents in sorted(parts.items())]
        views = [
            v
            for r in requests
            if r["shape"]
            for v in [figure(r, answer.shown["tables"].get(number(r)) or {})]
            if v
        ]
        output: Output = {
            "totals": [
                {"month": m, "direction": d, "cents": v[d]}
                for m, v in sorted(answer.shown["month_totals"].items())
                for d in ("in", "out")
            ],
            "rows": out,
            "category_months": None,
            "trace": None,
            "views": views,
            "request": None,
            "notes": notes,
        }
        if step.do == "request":
            output["request"] = (
                said(answer, number(requests[-1]))
                if requests[-1]["text"]
                else {
                    "outcome": "refused",
                    "message": "a word of the request may be a person's name: nothing was sent",
                }
            )
        return output


def masked(step: Step, conn: Any, rows: list[Json], deny: set[str]) -> str | None:
    """Names leave this machine only as pseudonyms, with our own engine's lookup (names.py).

    That lookup stops a request at a word it cannot place, and takes a lone everyday word for a
    business that has it in its name. Both are our engine's own limits, so they are not passed on:
    such a word stays as typed, unless it stands where a name would or the privacy gate refuses it.
    A name that fits several payees becomes all of them, and the model may ask which one is meant."""
    names, held, text = engines.names, [], step.text or ""

    def hold(word: str, instead: str) -> None:  # out of the lookup's sight until the end
        nonlocal text
        text = re.sub(r"\b%s\b" % re.escape(word), chr(0xE000 + len(held)), text)
        held.append(instead)

    known = names.payees(conn, rows, deny, step.cut)
    for start, end, words, transfer in reversed(names.mentions(text, *known, deny)):
        word = text[start:end]
        opens = start == 0 or text[:start].rstrip()[-1:] in tuple(".!?:")
        everyday = len(words) == 1 and not transfer and (word.islower() or opens)
        if everyday and passes(word, deny):
            hold(word, word)
    for _ in range(50):
        got = names.resolve(conn, rows, deny, step.cut, text)
        if "which" in got:
            hold(got["which"], "(%s)" % " ou ".join(c["name"] for c in got["candidates"]))
        elif "nobody" in got:
            hold(got["nobody"], "(nome que nenhum favorecido tem)")
        else:
            break
    else:
        return None
    out = str(got["text"])
    for n, word in enumerate(held):
        out = out.replace(chr(0xE000 + n), word)
    return out if passes(out, deny) else None


def passes(text: str, deny: set[str]) -> bool:
    try:
        engines.pv.assert_clean(text, deny, text)
    except engines.pv.PrivacyError:
        return False
    return True


def number(request: Json) -> str:
    return str(request["id"])[1:]  # r1 -> 1, as the engines' prompts number them


def said(answer: Answer, n: str) -> Json:
    """The engine's own word. Silence about a request is a claim that it was carried out,
    unless it is in not_done."""
    given = answer.raw.get("request_outcomes")
    entry = given.get(n) if isinstance(given, dict) else None
    if isinstance(entry, dict) and entry.get("outcome") in ("done", "partly", "refused", "asked"):
        return {"outcome": entry["outcome"], "message": str(entry.get("message", ""))[:400]}
    left = [x for x in answer.shown["not_done"] if re.match(r"\s*%s\b" % n, x)]
    return {"outcome": "refused" if left else "done", "message": " ".join(left)}


def figure(request: Json, table: Json) -> Json | None:
    """A table of the engine, one number per entry. Percentages come in hundredths of a percent
    (engines.normal)."""
    ratio = request["shape"]["unit"].startswith("ratio")
    cells = {}
    for key, columns in table.items():
        value = (
            columns.get("value")
            if "value" in columns or len(columns) != 1
            else next(iter(columns.values()))
        )
        if value is not None:
            cells[key] = value / 10000 if ratio else value
    if wanted(request["shape"]) == ["total"] and len(cells) == 1:  # the only number there is
        cells = {"total": next(iter(cells.values()))}
    return view(request, cells)


def months_of(parts: Any, scale: int) -> dict[str, int]:
    if not isinstance(parts, dict) or not all(re.fullmatch(r"\d{4}-\d{2}", str(m)) for m in parts):
        raise ValueError("row_changes needs {YYYY-MM: amount} for each transaction")
    return {str(m): engines._int(v, scale) for m, v in parts.items()}
