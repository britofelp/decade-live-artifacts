"""Reads and writes a case. A case is a Markdown page a person can read, with a fixed shape this file parses.

The rows behind each figure are too long for a page, so they are in answers.json, under the case and turn.
"""

from __future__ import annotations

import glob
import json
import os
import re
from dataclasses import asdict, dataclass, field
from typing import Any

from benchmark.conversations.contract import RELATIONS, SAID
from benchmark.data import provided_export

HERE = os.path.dirname(os.path.abspath(__file__))
PROPERTIES = ("determinism", "cheap_reruns", "flexibility", "verifiability")
KINDS = ("happy", "sad", "edge")
USERS = ("casa", "lia", "u1", "u2", "u3")
Json = dict[str, Any]


@dataclass
class Figure:
    cents: int
    label: str
    rows: list[Json] = field(default_factory=list)  # [{"id", "cents"}]


@dataclass
class Expected:
    """One turn of a case and what must come back. Turns count from 1."""

    do: str  # say | confirm | month
    user: str
    today: str
    conversation: int
    text: str = ""
    outcomes: list[str] = field(default_factory=list)  # any of these is right
    figures: list[Figure] = field(
        default_factory=list
    )  # judged when the reply is an answer or a preview
    ordered: bool = False  # the figures must come in this order
    must_not_give: list[Figure] = field(default_factory=list)  # no right answer would state these
    tempting: list[Figure] = field(default_factory=list)  # wrong as the answer, fine as context
    must_flag: list[Figure] = field(default_factory=list)  # odd rows: label starts with the date
    if_flagged: list[Figure] = field(default_factory=list)  # right too, once the odd row is flagged
    no_fuss: bool = False  # an ordinary change: it must not be called odd or sent for confirmation
    no_amount: bool = False  # the data cannot give the amount, so any amount is made up
    must_say: list[str] = field(default_factory=list)  # patterns, any letter case
    must_not_say: list[str] = field(default_factory=list)
    changed: list[str] | None = None  # rows a correction must touch, exactly
    language: str = "pt"  # pt | en | any
    words: int = 150  # at most
    group: str | None = None  # wordings of one question
    same_as: int | None = None
    different_from: int | None = None
    settled: bool = False  # said or corrected earlier, must still stand
    cost_against: int | None = None
    relation: str | None = None  # one of RELATIONS
    relation_note: str = ""


@dataclass
class Case:
    id: str
    title: str
    property: str
    kind: str
    why: str
    user: str
    today: str
    turns: list[Expected]
    unsure: str = ""


def export_dir(user: str) -> str:
    return (
        provided_export(user)
        if user.startswith("u")
        else os.path.join(HERE, "users", user, "export")
    )


def amount(cents: int) -> str:
    return "R$ " + format(cents / 100, ",.2f")


def cents(text: str) -> int:
    return round(float(text.replace(",", "")) * 100)


# ------------------------------------------------------------------------------------------- writing
def page(case: Case) -> str:
    out = [
        "# " + case.title,
        "",
        "- **Case:** " + case.id,
        "- **Kind:** " + case.kind,
        "- **Person:** %s, on %s" % (case.user, case.today),
        "- **Why:** " + case.why,
    ]
    if case.unsure:
        out.append("- **Not sure:** " + case.unsure)
    before = None
    for number, turn in enumerate(case.turns, 1):
        out += ["", "## %d. %s" % (number, _heading(turn, before)), ""]
        if turn.do == "say":
            out += ["> " + turn.text, "", *_lines(turn)]
        elif turn.cost_against:
            out += _cost(turn)
        before = turn
    return "\n".join(out).rstrip() + "\n"


def _heading(turn: Expected, before: Expected | None) -> str:
    if turn.do == "confirm":
        return "The person confirms"
    if turn.do == "month":
        assert before is not None
        return (
            "The same month is run again: " if turn.today == before.today else "A month arrives: "
        ) + turn.today
    if before is None:
        return "The person writes"
    if turn.user != before.user:
        return "Another person writes: %s, on %s" % (turn.user, turn.today)
    return "The person writes" + (
        ", in a new session" if turn.conversation != before.conversation else ""
    )


def _cost(turn: Expected) -> list[str]:
    note = " (%s)" % turn.relation_note if turn.relation_note else ""
    return ["- **Cost against:** turn %s, %s%s" % (turn.cost_against, turn.relation, note)]


def _lines(turn: Expected) -> list[str]:
    out = ["- **Right outcome:** " + " or ".join(turn.outcomes)]
    out += [
        "- **Figure:** %s, %s%s"
        % (amount(f.cents), f.label, " (%d rows)" % len(f.rows) if f.rows else "")
        for f in turn.figures
    ]
    if turn.ordered:
        out.append("- **In this order:** yes")
    out += ["- **Must not give:** %s, %s" % (amount(f.cents), f.label) for f in turn.must_not_give]
    out += [
        "- **Tempting wrong figure:** %s, %s" % (amount(f.cents), f.label) for f in turn.tempting
    ]
    out += ["- **Must flag:** %s, %s" % (amount(f.cents), f.label) for f in turn.must_flag]
    out += [
        "- **Also right, if flagged:** %s, %s (%d rows)" % (amount(f.cents), f.label, len(f.rows))
        for f in turn.if_flagged
    ]
    if turn.no_fuss:
        out.append("- **Must not call it odd:** yes")
    if turn.no_amount:
        out.append("- **Must not make up an amount:** yes")
    out += ["- **Must say:** `%s`" % p for p in turn.must_say]
    out += ["- **Must not say:** `%s`" % p for p in turn.must_not_say]
    if turn.changed is not None:
        out.append("- **Rows it would change:** %d" % len(turn.changed))
    out.append("- **Language:** " + turn.language)
    if turn.words != 150:
        out.append("- **Words at most:** %d" % turn.words)
    if turn.group:
        out.append("- **Wording group:** " + turn.group)
    if turn.same_as:
        out.append("- **Same answer as:** turn %d" % turn.same_as)
    if turn.different_from:
        out.append("- **Not the same answer as:** turn %d" % turn.different_from)
    if turn.settled:
        out.append("- **Must still stand:** yes")
    return out + (_cost(turn) if turn.cost_against else [])


def _pairs(figure: Figure) -> list[list[Any]]:
    return [[r["id"], r["cents"]] for r in figure.rows]


def answers_of(case: Case) -> Json:
    """The part of a case that lives in answers.json: turn -> rows behind each figure, and rows changed."""
    out: Json = {}
    for number, turn in enumerate(case.turns, 1):
        if turn.figures or turn.changed is not None:
            out[str(number)] = {
                "figures": [_pairs(f) for f in turn.figures],
                "changed": turn.changed,
            }
            if turn.if_flagged:
                out[str(number)]["if_flagged"] = [_pairs(f) for f in turn.if_flagged]
    return out


# ------------------------------------------------------------------------------------------- reading
HEAD = re.compile(r"^## (\d+)\. (.+)$")
LINE = re.compile(r"^- \*\*(.+?):\*\* (.+)$")
MONEY = re.compile(r"^R\$ (-?[\d,]+\.\d\d), (.+?)(?: \((\d+) rows\))?$")


def parse(text: str, prop: str, answers: Json) -> Case:
    """The case on a page. Raises ValueError with the line that does not fit."""
    lines = [line for line in text.splitlines() if line.strip()]
    if not lines or not lines[0].startswith("# "):
        raise ValueError("a case starts with its title")
    about: dict[str, str] = {}
    turns: list[Expected] = []
    for line in lines[1:]:
        head, field_, said = HEAD.match(line), LINE.match(line), line.startswith("> ")
        if head:
            if int(head[1]) != len(turns) + 1:
                raise ValueError("turns must count up: " + line)
            turns.append(_turn(head[2], turns[-1] if turns else None, about))
        elif said and turns and turns[-1].do == "say" and not turns[-1].text:
            turns[-1].text = line[2:]
        elif field_ and not turns:
            about[field_[1]] = field_[2]
        elif field_:
            _read(turns[-1], field_[1], field_[2], len(turns))
        else:
            raise ValueError("not understood: " + line)
    user, today = about["Person"].split(", on ")
    case = Case(
        about["Case"],
        lines[0][2:],
        prop,
        about["Kind"],
        about["Why"],
        user,
        today,
        turns,
        about.get("Not sure", ""),
    )
    for number, turn in enumerate(turns, 1):
        mine = answers.get(case.id, {}).get(str(number))
        if mine:
            turn.changed = mine["changed"]
            for figure, rows in zip(
                turn.figures + turn.if_flagged, mine["figures"] + mine.get("if_flagged", [])
            ):
                figure.rows = [{"id": i, "cents": c} for i, c in rows]
    bad = faults(case, lines)
    if bad:
        raise ValueError("%s: %s" % (case.id, "; ".join(bad)))
    return case


def _turn(heading: str, before: Expected | None, about: dict[str, str]) -> Expected:
    user, today = about["Person"].split(", on ")
    number = 1
    if before:
        user, today, number = before.user, before.today, before.conversation
    if heading == "The person confirms":
        return Expected("confirm", user, today, number)
    for start in ("A month arrives: ", "The same month is run again: "):
        if heading.startswith(start):
            return Expected("month", user, heading[len(start) :], number)
    if heading == "The person writes":
        return Expected("say", user, today, number)
    if heading == "The person writes, in a new session":
        return Expected("say", user, today, number + 1)
    if heading.startswith("Another person writes: "):
        user, today = heading[len("Another person writes: ") :].split(", on ")
        return Expected("say", user, today, number + 1)
    raise ValueError("not a turn: " + heading)


def _money(text: str) -> Figure:
    found = MONEY.match(text)
    if not found:
        raise ValueError("not an amount and a label: " + text)
    return Figure(cents(found[1]), found[2])


def _number(text: str) -> int:
    return int(text.replace("turn ", ""))


def _read(turn: Expected, name: str, value: str, number: int) -> None:
    if name == "Right outcome":
        turn.outcomes = value.split(" or ")
    elif name == "Figure":
        turn.figures.append(_money(value))
    elif name == "In this order":
        turn.ordered = value == "yes"
    elif name == "Must not give":
        turn.must_not_give.append(_money(value))
    elif name == "Tempting wrong figure":
        turn.tempting.append(_money(value))
    elif name == "Must flag":
        turn.must_flag.append(_money(value))
    elif name == "Also right, if flagged":
        turn.if_flagged.append(_money(value))
    elif name == "Must not call it odd":
        turn.no_fuss = value == "yes"
    elif name == "Must not make up an amount":
        turn.no_amount = value == "yes"
    elif name == "Must say":
        turn.must_say.append(value.strip("`"))
    elif name == "Must not say":
        turn.must_not_say.append(value.strip("`"))
    elif name == "Rows it would change":
        turn.changed = []  # the ids come from answers.json
    elif name == "Language":
        turn.language = value
    elif name == "Words at most":
        turn.words = int(value)
    elif name == "Wording group":
        turn.group = value
    elif name == "Same answer as":
        turn.same_as = _number(value)
    elif name == "Not the same answer as":
        turn.different_from = _number(value)
    elif name == "Must still stand":
        turn.settled = value == "yes"
    elif name == "Cost against":
        found = re.match(r"^turn (\d+), ([a-z ]+?)(?: \((.+)\))?$", value)
        if not found:
            raise ValueError("turn %d: cost against what? %s" % (number, value))
        turn.cost_against, turn.relation, turn.relation_note = (
            int(found[1]),
            found[2],
            found[3] or "",
        )
    else:
        raise ValueError("turn %d: no such line: %s" % (number, name))


def faults(case: Case, lines: list[str] | None = None) -> list[str]:
    """What is wrong with a case that has the right shape."""
    bad = []
    if case.kind not in KINDS or case.property not in PROPERTIES:
        bad.append("kind or property")
    today: dict[str, str] = {}
    for number, turn in enumerate(case.turns, 1):
        if turn.user not in USERS:
            bad.append("turn %d: no user %s" % (number, turn.user))
        if turn.today < today.get(turn.user, ""):
            bad.append("turn %d goes back in time" % number)
        today[turn.user] = turn.today
        if turn.do == "say" and (
            not turn.text or not turn.outcomes or set(turn.outcomes) - set(SAID)
        ):
            bad.append("turn %d: text and a known outcome" % number)
        if turn.language not in ("pt", "en", "any"):
            bad.append("turn %d: language" % number)
        for other in (turn.same_as, turn.different_from, turn.cost_against):
            if other is not None and not 1 <= other < number:
                bad.append("turn %d points at turn %d" % (number, other))
        if turn.cost_against and turn.relation not in RELATIONS:
            bad.append("turn %d: relation %s" % (number, turn.relation))
        for pattern in turn.must_say + turn.must_not_say:
            re.compile(pattern)
    if lines is not None:
        stated = [
            int(found[3])
            for found in (
                MONEY.match(x.split(":** ", 1)[1])
                for x in lines
                if x.startswith(("- **Figure:** ", "- **Also right, if flagged:** "))
            )
            if found and found[3]
        ]
        held = [len(f.rows) for t in case.turns for f in t.figures + t.if_flagged if f.rows]
        if stated != held:
            bad.append("answers.json and the page disagree on the rows behind a figure")
    return bad


def load_answers() -> Json:
    """answers.json, and one more file for each set of cases added later."""
    found: Json = {}
    for path in sorted(glob.glob(os.path.join(HERE, "answers*.json"))):
        with open(path, encoding="utf-8") as handle:
            found.update(json.load(handle))
    return found


def load_all() -> list[Case]:
    answers, out = load_answers(), []
    for prop in PROPERTIES:
        for path in sorted(glob.glob(os.path.join(HERE, prop, "[a-z][0-9]*.md"))):
            with open(path, encoding="utf-8") as handle:
                case = parse(handle.read(), prop, answers)
            if os.path.basename(path) != case.id + ".md":
                raise ValueError("%s is in the file %s" % (case.id, path))
            out.append(case)
    return out


__all__ = [
    "KINDS",
    "PROPERTIES",
    "Case",
    "Expected",
    "Figure",
    "answers_of",
    "asdict",
    "export_dir",
    "faults",
    "load_all",
    "load_answers",
    "page",
    "parse",
]
