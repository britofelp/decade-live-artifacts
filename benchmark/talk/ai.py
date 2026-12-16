"""The two comparison engines.

regenerate: the model reads every row and the conversation so far, and answers each turn alone.
ai_code: the model writes a function per question, which runs in the project's sandbox and is used
again when the same question comes back.

Both read the same rows as our product, with no category of ours, and the same definitions, built
here from the product's own constants. Neither gets a rule or a hint about a case.
"""

from __future__ import annotations

import json
import os
import re
from typing import Any

from cashflow.analyse import oneoff, report
from cashflow.chat import reuse
from cashflow.decide import judgment, names, privacy
from cashflow.engines import compare, sandbox
from cashflow.ingest import ledger

from benchmark.adapters._shared import counted, row_id
from benchmark.conversations.contract import NO_REPLY, SAID, Turn
from benchmark.talk.base import Engine, Json, Person, made

MODEL = "haiku"  # the model our own conversation uses
DEFINITIONS = """More about the data and the report:
- Amounts are integer cents of BRL. direction: in is money received, out is money spent. The rows given are already counted once each, by rules 1 to 9; nothing needs to be deduplicated.
- month is the month a row counts in. bought is the day of a card purchase; in every other row it equals date.
- instalment "3/10" is the third of ten charges of one purchase. Card charges the bank lists for a later month are given apart: they count for nothing but what is still owed.
- Categories: %(categories)s. A correction may also create a new category.
- Moves, not income or spending: %(internal)s.
- Averages are over the complete months, the last %(window)d at most. A month is compared with the average of the others.
- Fixed spending: card instalments, loan payments, and what is paid regularly (the same payee in most of the last 6 months). One-off: at least %(oneoff)g%% of an average month's spending. The rest is variable.
- A projection is the recent monthly level carried on for the months asked, nothing else.
- The data has no account balance, credit limit, net worth or investment value. The report gives no advice on what to buy, sell or invest in, and says so; the facts beside such a request can still be given.
- Names are masked ("Person A" is the same person everywhere). Never guess who somebody is.
- The person can correct the report: what a payee or one payment is, one payment spread over months, two rows that cancel each other. They can also ask for a view: a table to keep. Once confirmed, a change holds in every later answer, month and conversation.
"""
REPLY = """{"outcome": "answer|preview|question|help|refusal", "text": "<all the person reads, at most 4 sentences and the lines of a view, in the language of the request>", "figures": [{"cents": <integer>, "rows": [<the rows behind it>]}], "rows_changed": [<rows>] or null}
outcome: answer, a question answered; preview, a change or a view you propose, which waits for the person to confirm; question, the request fits several things and you ask which, with the choices in the text; help, you say what you can do; refusal, you say plainly that it cannot be done or known, and what is possible.
figures: the amounts that are the answer, in the order of the text; leave out amounts given only as context. A view has one figure per line. For an average, rows are all those averaged.
rows_changed: the rows a correction would touch, on its preview; otherwise null."""
REGENERATE = (
    """You keep a person's cashflow report and answer them in a conversation. You get every row of their bank and card data up to today, and the conversation so far. Work the answer out from the rows.

Rows are grouped by payee: P<n> | description | source, type, card category code (MCC) | direction, then one line per row: r<n> date cents, with b=<day bought>, i=<instalment> and m=<month it counts in> where they differ or apply.
%(rules)s
"""
    + DEFINITIONS
    + """
Reply with one JSON object and nothing after it:
"""
    + REPLY
    + """
A row is given as "r12", or ["r12", <cents>] when only part of it counts. "P3" stands for all rows of a payee and "P3 2026-01" for one month of them."""
)
CODE = (
    """You keep a person's cashflow report and answer them in a conversation by writing Python. Write one function, answer(data), that computes the reply from the rows and returns it. It runs on all rows up to today, and runs again unchanged if the same request comes back, also in a later month with more rows. So work every figure out in code and build the text from the results: never write a figure, or the current month, into the code.

data["rows"]: dicts with id, date (YYYY-MM-DD), bought (YYYY-MM-DD), month (YYYY-MM), direction (in, out), cents (integer), source, type, mcc, payee (the description), instalment ("3/10" or null). data["later"]: card charges the bank lists for a later month, in the same form. data["today"]: YYYY-MM-DD.
%(rules)s
"""
    + DEFINITIONS
    + """
answer(data) returns a dict:
"""
    + REPLY
    + """
A row is given by its id, or [id, cents] when only part of it counts.

Allowed: """
    + ", ".join(sorted(sandbox.MODULES))
    + """ and plain Python. No files, no network, no classes, no names that start with an underscore.
Reply with one ```python block. Its first line is "# alone: yes" if the request can be understood without the conversation before it, otherwise "# alone: no"."""
)


def definitions(rules: str) -> Json:
    return {
        "rules": rules,
        "categories": "; ".join(
            "%s (%s)" % (name, meaning) for name, (meaning, _) in judgment.CATEGORIES.items()
        ),
        "internal": ", ".join(judgment.INTERNAL),
        "window": oneoff.WINDOW,
        "oneoff": 100 * oneoff.ONE_OFF,
    }


def last_object(text: str) -> Json:
    """The last whole JSON object of a reply that has an outcome."""
    found, at, decoder = None, 0, json.JSONDecoder()
    while (at := text.find("{", at)) >= 0:
        try:
            value, end = decoder.raw_decode(text, at)
        except ValueError:
            at += 1
            continue
        found = value if isinstance(value, dict) and "outcome" in value else found
        at = end
    if found is None:
        raise ValueError("no complete JSON object with an outcome")
    return found


class Rows:
    """The rows up to one month, as both engines read them."""

    def __init__(self, conn: Any, cut: str) -> None:
        ledger.build(conn, cut)
        self.conn, self.cut = conn, cut
        self.rows, self.deny = counted(conn, cut)
        plans = report._instalments(conn, self.rows)
        self.data: list[Json] = []
        for n, (e, d) in enumerate(zip(self.rows, compare.code_rows(self.rows, self.deny)), 1):
            part = plans.get(e["key"])
            self.data.append(
                {
                    **d,
                    "id": "r%d" % n,
                    "bought": e["day"],
                    "instalment": "%d/%d" % part[:2] if part else None,
                }
            )
        self.row = {d["id"]: (row_id(e["key"]), e["cents"]) for d, e in zip(self.data, self.rows)}
        self.later = self.owed()
        groups: dict[Any, list[Json]] = {}
        for d in self.data:
            who = d["payee"], d["source"], d["type"], d["mcc"], d["direction"]
            groups.setdefault(who, []).append(d)
        self.payees = {"P%d" % n: (who, rows) for n, (who, rows) in enumerate(groups.items(), 1)}

    def owed(self) -> list[Json]:
        """Card charges the bank already lists with a later posting day."""
        cols = ", ".join(judgment.ROW_COLS)
        found = self.conn.execute(
            "SELECT %s FROM ledger_entries WHERE kind='card' AND status='pending' AND date>?"  # noqa: S608
            " ORDER BY date, key" % cols,
            (self.cut,),
        ).fetchall()
        rows = [dict(zip(judgment.ROW_COLS, r)) for r in found]
        for e in rows:
            e["descriptor"] = privacy.mask_holder(e["descriptor"])
            e["name"] = judgment.display(self.conn, e, self.deny, self.cut)
        plans = report._instalments(self.conn, rows)
        return [
            {
                **d,
                "id": "later%d" % n,
                "instalment": "%d/%d" % plans[e["key"]][:2] if e["key"] in plans else None,
            }
            for n, (d, e) in enumerate(zip(compare.code_rows(rows, self.deny), rows), 1)
        ]

    def masked(self, text: str) -> str:
        """The person's words with every name as the rows show it: the names lookup of our product,
        since no model may get a name. A name that fits several people is given as all of them."""
        for _ in range(5):
            got = names.resolve(self.conn, self.rows, self.deny, self.cut, text)
            if "which" not in got:
                return str(got["text"])
            people = " or ".join(c["choice"] for c in got["candidates"])
            text = text.replace(got["which"], "(one of: %s)" % people)
        raise ValueError("a name could not be masked")

    def whole(self) -> str:
        """Every row, for regenerate."""
        out = []
        for ref, (who, rows) in self.payees.items():
            out.append(
                "%s | %s | %s, %s, %s | %s"
                % (ref, who[0], who[1], who[2] or "-", who[3] or "-", who[4])
            )
            for d in rows:
                more = " b=" + d["bought"] if d["bought"] != d["date"] else ""
                more += " i=" + d["instalment"] if d["instalment"] else ""
                moved = " m=" + d["month"] if d["month"] != d["date"][:7] else ""
                out.append("%s %s %d%s%s" % (d["id"], d["date"], d["cents"], more, moved))
        out += ["", "Card charges listed for a later month: date, cents, description, instalment"]
        for d in self.later:
            out.append("%s %d %s %s" % (d["date"], d["cents"], d["payee"], d["instalment"] or "-"))
        return "\n".join(out)

    def outline(self) -> str:
        """Every payee with its first and last month, and sample rows, for ai_code."""
        out = [
            "Payees: description | source | type | mcc | direction | rows | first and last month"
        ]
        for who, rows in self.payees.values():
            months = [d["month"] for d in rows]
            out.append(
                " | ".join(str(x or "-") for x in who)
                + " | %d | %s %s" % (len(rows), min(months), max(months))
            )
        sample = self.data[:: max(1, len(self.data) // 12)][:12]
        return "\n".join(
            [*out, "", "Sample rows:", *(json.dumps(d, ensure_ascii=False) for d in sample)]
        )

    def named(self, given: Any) -> tuple[list[Json], int]:
        """The rows a reply names -> (contract rows, how many names match no row)."""
        found, lost = {}, 0
        for x in given if isinstance(given, list) else ():
            ref, part = (x[0], x[1]) if isinstance(x, list) and len(x) == 2 else (x, None)
            ref, _, month = str(ref).strip().partition(" ")
            if ref in self.row and not month:
                at = [ref]
            elif ref in self.payees:
                at = [d["id"] for d in self.payees[ref][1] if month in ("", d["month"])]
            else:
                at, lost = [], lost + 1
            for r in at:
                key, cents = self.row[r]
                found[key] = int(part) if part is not None and len(at) == 1 else cents
        return [{"id": k, "cents": c} for k, c in sorted(found.items())], lost


class FromModel(Person):
    """The conversation as both engines keep it: what was said, and the changes confirmed."""

    def __init__(self, engine: Engine, turn: Turn) -> None:
        super().__init__(engine, turn)
        privacy.load_holder(os.path.join(self.export, "customer_data.json"))
        self.rules, self.user = turn.rules, turn.user
        self.said: list[str] = []
        self.changes: list[str] = []
        self.preview: str | None = None
        self.move(turn)

    def move(self, turn: Turn) -> None:
        self.rows = Rows(compare.open_copy(self.engine.store(self.user, self.today)), self.today)
        if self.said:
            self.said.append("(Today is now %s.)" % self.today)

    def new_session(self) -> None:
        self.said, self.preview = [], None

    def say(self, text: str) -> Json:
        text = self.rows.masked(text)
        # no name may leave, as in our product. What the model said needs no check: it got none
        given = [str(d["payee"]) for d in self.rows.data + self.rows.later]
        privacy.assert_clean(" ".join([*given, text]), self.rows.deny)
        got = self.think(text)
        self.said += ["Person: " + text, "You (%s): %s" % (got["outcome"], got["text"])]
        self.preview = None
        if got["outcome"] == "preview":
            self.preview = (
                "The person asked: %s You proposed: %s THE PERSON HAS CONFIRMED IT. It is in force "
                "now and needs no other confirmation, whatever the proposal says about waiting."
            ) % (text, got["text"])
        return got

    def confirm(self) -> Json:
        """The button under a preview. No model is asked: what was confirmed is told to it in every
        later turn, and whether it holds is up to the engine."""
        if self.preview is None:
            return made(NO_REPLY, error="nothing to confirm")
        self.said.append("(The person confirmed this.)")
        self.changes.append(self.preview)
        self.preview = None
        return made("done")

    def prompt(self, text: str, body: str) -> str:
        parts = ["Today: %s." % self.today, body]
        if self.changes:
            parts.append("Confirmed by the person, in force:\n- " + "\n- ".join(self.changes))
        if self.said:
            parts.append("Conversation so far:\n" + "\n".join(self.said))
        return "\n\n".join([*parts, "The person now says:\n" + text])

    def ask(self, system: str, prompt: str, read: Any) -> tuple[Any, str]:
        """One call, and one more with the reason if the reply cannot be used -> (what read()
        makes of it, why there is nothing)."""
        why = ""
        for _ in range(2):
            note = "\n\nYour last reply could not be used: %s. Reply again." % why if why else ""
            got = self.calls.call(MODEL, system % definitions(self.rules), prompt + note)
            if not got["ok"]:
                why = str(got["error"] or "no reply")
                continue
            try:
                return read(got["text"]), ""
            except (ValueError, TypeError, KeyError, AttributeError, sandbox.Refused) as bad:
                why = str(bad)[:300]
        return None, why

    def read(self, raw: Any) -> Json:
        """A reply in the engine's own form -> the contract's."""
        if not isinstance(raw, dict) or raw.get("outcome") not in SAID:
            raise ValueError("outcome must be one of %s" % ", ".join(SAID))
        figures, lost = [], 0
        for x in raw.get("figures") or ():
            rows, unknown = self.rows.named(x.get("rows"))
            lost += unknown
            figures.append({"cents": int(x["cents"]), "rows": rows or None})
        changed, unknown = self.rows.named(raw.get("rows_changed"))
        return made(
            raw["outcome"],
            str(raw.get("text") or "").strip(),
            figures=figures,
            rows_changed=[r["id"] for r in changed]
            if raw.get("rows_changed") is not None
            else None,
            rows_unknown=lost + unknown,
        )

    def think(self, text: str) -> Json:
        raise NotImplementedError


class EveryRow(FromModel):
    def think(self, text: str) -> Json:
        got, why = self.ask(
            REGENERATE,
            self.prompt(text, "Rows:\n" + self.rows.whole()),
            lambda reply: self.read(last_object(reply)),
        )
        return got or made(NO_REPLY, error=why)


class Functions(FromModel):
    def __init__(self, engine: Engine, turn: Turn) -> None:
        # this person's, in this case and run only; kept from one session to the next
        self.functions: dict[Any, str] = {}
        self.told: list[str] = []
        super().__init__(engine, turn)

    def run(self, code: str) -> Json:
        data = {"rows": self.rows.data, "later": self.rows.later, "today": self.today}
        raw, why = sandbox.run(code, data, "answer")
        if why:
            raise ValueError("the code stopped: " + why)
        return self.read(raw)

    def think(self, text: str) -> Json:
        """A function is found under the words as our page compares them, the changes in force and,
        if it leans on the conversation, what the person had said before."""
        asked, changes = reuse.same(text), tuple(self.changes)
        before = [reuse.same(x) for x in self.told]
        while before and before[-1] == asked:
            before.pop()  # asked twice in a row: the first time it had the same context
        self.told.append(text)
        alone, leaning = (asked, changes, ()), (asked, changes, (None, *before))
        kept = self.functions.get(alone) or self.functions.get(leaning)
        if kept:
            try:
                return dict(self.run(kept), reused=True)
            except (ValueError, TypeError, KeyError, AttributeError):
                pass  # it no longer fits the rows: written again, as our page asks again

        def read(reply: str) -> tuple[str, Json]:
            code = compare.code_block(reply)
            return code, self.run(code)

        got, why = self.ask(CODE, self.prompt(text, self.rows.outline()), read)
        if got is None:
            return made(NO_REPLY, error=why)
        code, answer = got
        stands = re.match(r"\s*#\s*alone:\s*yes", code, re.I)
        self.functions[alone if stands else leaning] = code
        return dict(answer, code=code)

    def new_session(self) -> None:
        super().new_session()
        self.told = []


class Regenerate(Engine):
    name = "regenerate"
    person = EveryRow


class AiCode(Engine):
    name = "ai_code"
    person = Functions
