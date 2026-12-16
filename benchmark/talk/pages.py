"""The readable pages of a campaign: one per property, and a summary with one table per property.
No overall score. They are the only part that sees the expected answers.

Every verdict is the case author's (benchmark/conversations/scoring.py). What is ours is how it is
shown, decided before any run and the same for every engine:
- where a figure is expected, the headline is whether the reply leads with it. An engine that lists
  every amount states nearly all the right ones, so "stated somewhere" only stands beside it;
- wordings that agree are shown apart from wordings that are right;
- a cost is never shown without how many of the answers were right.
"""

from __future__ import annotations

import glob
import json
import os
from typing import Any

from benchmark.conversations import scoring
from benchmark.conversations.cases import KINDS, PROPERTIES
from benchmark.conversations.contract import NO_REPLY, NOT_SUPPORTED

Json = dict[str, Any]
ENGINES = ("ours", "regenerate", "ai_code", "resolve_once", "rules_only")


def results(folder: str, engine: str) -> list[tuple[int, str, list[Json]]]:
    """[(run, case id, replies)]"""
    out = []
    for path in sorted(glob.glob(os.path.join(folder, "run-*", engine, "*", "replies.json"))):
        parts = path.split(os.sep)
        with open(path, encoding="utf-8") as f:
            out.append((int(parts[-4][4:]), parts[-2], json.load(f)))
    return out


def money(cents: int) -> str:
    return f"R$ {cents / 100:,.2f}"


def shown(reply: Json) -> str:
    """What an engine said, in a table cell: the outcome and the first amounts a person reads."""
    if reply["outcome"] in (NOT_SUPPORTED, NO_REPLY):
        return str(reply["outcome"])
    some = [money(c) for c in scoring.amounts(reply["text"])]
    more = " and %d more" % (len(some) - 2) if len(some) > 2 else ""
    return reply["outcome"] + (": " + ", ".join(some[:2]) + more if some else "")


def expects_figure(turn: Any, reply: Json) -> bool:
    """Whether a figure was due. It was not if the engine rightly said it cannot know."""
    other = reply["outcome"] in turn.outcomes and reply["outcome"] not in scoring.GIVES
    return bool(turn.figures) and not other


class Campaign:
    def __init__(self, folder: str, cases: list[Any]) -> None:
        self.cases = {c.id: c for c in cases}
        self.played: dict[str, dict[tuple[str, int], list[Json]]] = {
            e: {(case, run): r for run, case, r in results(folder, e) if case in self.cases}
            for e in ENGINES
        }
        self.runs = sorted({run for some in self.played.values() for _, run in some})
        self.scores = {
            e: scoring.score(
                [c for c in cases if any(c.id == case for case, _ in self.played[e])],
                self.played[e],  # type: ignore[arg-type]
            )
            for e in ENGINES
        }
        self.found = {
            e: {k: scoring.detail(self.cases[k[0]], r) for k, r in some.items()}  # type: ignore[arg-type]
            for e, some in self.played.items()
        }

    def messages(self, engine: str, prop: str, kind: str) -> list[tuple[Any, Json, Json]]:
        """(expected, reply, what was measured) of every message of this kind."""
        return [
            (t, r, d)
            for (case, run), replies in self.played[engine].items()
            if self.cases[case].property == prop and self.cases[case].kind == kind
            for t, r, d in zip(self.cases[case].turns, replies, self.found[engine][case, run])
            if d is not None
        ]

    def leads(self, engine: str, prop: str, kind: str) -> str:
        due = [
            d
            for t, r, d in self.messages(engine, prop, kind)
            if r["outcome"] != NOT_SUPPORTED and expects_figure(t, r)
        ]
        if not due:
            return "-"
        first = sum(d.get("leads") is True for d in due)
        stated = sum(d.get("figures") is True for d in due)
        return "**%d of %d** (stated in %d)" % (first, len(due), stated)

    def right(self, engine: str, prop: str, kind: str) -> str:
        some = self.messages(engine, prop, kind)
        judged = [d for _, r, d in some if r["outcome"] != NOT_SUPPORTED]
        broke = sum(r["outcome"] == NO_REPLY for _, r, _ in some)
        text = (
            "%d of %d" % (sum(d["correct"] is True for d in judged), len(judged)) if judged else "-"
        )
        notes = ["%d not supported" % (len(some) - len(judged))] * (len(some) > len(judged))
        notes += ["%d no usable reply" % broke] * bool(broke)
        return text + (" (%s)" % ", ".join(notes) if notes else "")

    def tally(self, engine: str, prop: str, measure: str) -> str:
        t = self.scores[engine][prop]["measures"][measure]
        return "%d of %d" % (t.right, t.of) if t.of else "-"

    def takes(self, engine: str, pair: Json) -> bool:
        """Whether the engine can take the messages a pair is judged by. A month has no answer of
        its own: the next message shows whether it was read well."""
        name, number = pair["where"].rsplit(" turn ", 1)
        case = next(c for c in self.cases.values() if name.split()[0].rstrip(",") == c.id)
        runs = [r for (i, _), r in self.played[engine].items() if i == case.id]
        for at in (pair["against"], int(number)):
            n = next((n for n in range(at - 1, len(case.turns)) if case.turns[n].do == "say"), None)
            if n is not None and any(r[n]["outcome"] == NOT_SUPPORTED for r in runs):
                return False
        return True

    def cost(self, engine: str, prop: str, relation: str | None = None) -> str:
        """US$ of the first and the later ask where both were right, and how many pairs were."""
        pairs = [
            p
            for p in self.scores[engine][prop]["cost"]
            if relation in (None, p["relation"]) and self.takes(engine, p)
        ]
        good = [p["usage"]["cost_usd"] for p in pairs if p["credit"]]
        if not pairs:
            return "-"
        text = "%d of %d pairs right" % (len(good), len(pairs))
        if good:
            first, later = (sum(x[n] for x in good) / len(good) for n in (0, 1))
            text = "US$%.4f → US$%.4f, %s" % (first, later, text)
        return text


def table(head: list[str], rows: list[list[str]]) -> list[str]:
    clean = [[" ".join(str(c).split()).replace("|", "/") for c in r] for r in [head, *rows]]
    lines = ["| %s |" % " | ".join(r) for r in clean]
    return [lines[0], "|" + " --- |" * len(head), *lines[1:]]


def summary(c: Campaign) -> str:
    out = [
        "# Conversation benchmark: summary",
        "",
        "Runs: %d. Cases played: %s. There is no overall score."
        % (
            len(c.runs),
            ", ".join("%s %d" % (e, len({k[0] for k in c.played[e]})) for e in ENGINES),
        ),
        "",
        "- **Leads with the right figure:** the first amount the person reads is the answer. Beside "
        "it, in how many replies the right figure is stated anywhere and no forbidden one is.",
        "- **Whole reply right:** also what it must say or not say, refusals, questions back and the "
        "rows a correction touches.",
        "- **Wordings agree** says nothing about being right: the line below it does.",
        "- **Same answer** has two parts. Inside a case an engine may use its earlier work again: "
        "`ours` its checked readings and texts, `ai_code` its functions. Each run starts with none "
        "of that, so agreement between runs is not its own cache answering. Both say nothing about "
        "being right.",
        "- **Cost** is the first ask and the later one it is compared with, on average, only where "
        "both answers were right.",
        "- **Not supported:** a turn the engine cannot take by construction. It is not a wrong "
        "answer, and it is in no average. No usable reply is a wrong answer.",
        "",
        "Two of the three provided people are in these conversations. U3 is not: no figure about U3 "
        "passed the author's check against the raw files, since its purchases come up under several "
        "ids. So nothing here says how an engine does on U3.",
    ]
    for prop in PROPERTIES:
        rows = [
            ["Leads with the right figure, " + k, *(c.leads(e, prop, k) for e in ENGINES)]
            for k in KINDS
        ]
        rows += [
            ["Whole reply right, " + k, *(c.right(e, prop, k) for e in ENGINES)] for k in KINDS
        ]
        for name, measure in (
            ("Wordings agree", "wordings_agree"),
            ("Wordings all right", "wordings_right"),
            ("Same answer when asked again inside a case, reuse allowed", "repeats"),
            ("Same answer in every run, each started cold", "runs_agree"),
        ):
            rows.append([name, *(c.tally(e, prop, measure) for e in ENGINES)])
        rows.append(["Cost, first → later ask", *(c.cost(e, prop) for e in ENGINES)])
        title = prop.replace("_", " ").capitalize()
        out += ["", "## [%s](%s.md)" % (title, prop), "", *table(["", *ENGINES], rows)]
    return "\n".join(out) + "\n"


def verdict(turn: Any, found: Json) -> str:
    if found["correct"] is not True:
        return "wrong, but it states the right figure" if found.get("figures") else "wrong"
    return "right" if found.get("leads", True) else "right, but does not lead with it"


def cell(c: Campaign, engine: str, run: int, case: str, n: int) -> str:
    """One engine's reply to one turn."""
    played = c.played[engine].get((case, run))
    if not played:
        return "not run"
    found, use = c.found[engine][case, run][n], played[n]["usage"]
    if found is None or played[n]["outcome"] == NOT_SUPPORTED:
        return shown(played[n])
    return "%s (%s; %d calls, US$%.4f, %.0f s)" % (
        shown(played[n]),
        verdict(c.cases[case].turns[n], found),
        use["calls"],
        use["cost_usd"],
        use["seconds"],
    )


def same(c: Campaign, engine: str, run: int, case: str, numbers: list[int]) -> str:
    played = c.played[engine].get((case, run))
    if not played or any(played[n]["outcome"] == NOT_SUPPORTED for n in numbers):
        return "-"
    if any(played[n]["outcome"] == NO_REPLY for n in numbers):
        return "differ"
    given = {scoring.signature(c.cases[case].turns[n], played[n]) for n in numbers}  # type: ignore[arg-type]
    return "agree" if len(given) == 1 else "differ"


def all_right(c: Campaign, engine: str, run: int, case: str, numbers: list[int]) -> str:
    played = c.played[engine].get((case, run))
    if not played or any(played[n]["outcome"] == NOT_SUPPORTED for n in numbers):
        return "-"
    found = [c.found[engine][case, run][n] or {} for n in numbers]
    return "%d of %d" % (sum(d.get("correct") is True for d in found), len(numbers))


def of_property(c: Campaign, prop: str) -> str:
    out = ["# %s" % prop.replace("_", " ").capitalize()]
    relations = sorted({p["relation"] for e in ENGINES for p in c.scores[e][prop]["cost"]})
    if relations:
        rows = [[r, *(c.cost(e, prop, r) for e in ENGINES)] for r in relations]
        out += ["", "## Cost, first → later ask", "", *table(["The later ask is", *ENGINES], rows)]
    for case in c.cases.values():
        if case.property != prop:
            continue
        out += [
            "",
            "## %s: %s" % (case.id, case.title),
            "",
            "%s. %s" % (case.kind.capitalize(), case.why),
        ]
        groups: dict[str, list[int]] = {}
        for n, t in enumerate(case.turns):
            if t.group:
                groups.setdefault(t.group, []).append(n)
        for run in c.runs:
            rows = []
            for n, t in enumerate(case.turns):
                said = t.text or {"confirm": "(confirms)", "month": "(month: %s)" % t.today}[t.do]
                rows.append([str(n + 1), said, *(cell(c, e, run, case.id, n) for e in ENGINES)])
            for group, ns in groups.items():
                for name, count in (("the same answer", same), ("right", all_right)):
                    rows.append(
                        [
                            "",
                            "**%s: %s**" % (group, name),
                            *(count(c, e, run, case.id, ns) for e in ENGINES),
                        ]
                    )
            out += ["", "Run %d" % run, "", *table(["", "The person", *ENGINES], rows)]
    return "\n".join(out) + "\n"


def write_all(folder: str, cases: list[Any]) -> list[str]:
    c = Campaign(folder, cases)
    texts = {"summary": summary(c), **{p: of_property(c, p) for p in PROPERTIES}}
    paths = []
    os.makedirs(os.path.join(folder, "pages"), exist_ok=True)
    for name, text in texts.items():
        paths.append(os.path.join(folder, "pages", name + ".md"))
        with open(paths[-1], "w", encoding="utf-8") as f:
            f.write(text)
    return paths
