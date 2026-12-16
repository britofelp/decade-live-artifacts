"""The readable pages of a campaign: one per property, and a summary with one table per property.
No overall score. They are the only part that sees the expected answers.

A turn counts as right when `judge` says so: the scoring is the case author's, not ours.
"""

from __future__ import annotations

import glob
import importlib
import json
import os
from collections.abc import Callable, Iterable
from typing import Any

from benchmark.conversations.cases import KINDS, PROPERTIES
from benchmark.talk.base import FAILED, NOT_SUPPORTED

Json = dict[str, Any]
ENGINES = ("ours", "regenerate", "ai_code", "resolve_once", "rules_only")
Judge = Callable[[Any, list[Json]], "list[bool | None]"]  # case, replies -> each turn right or not
NOTE = {NOT_SUPPORTED: "not supported", FAILED: "no usable reply"}


def scoring() -> Judge | None:
    """benchmark/conversations/scoring.py: turns(case, replies) -> [True, False or None]."""
    try:
        return importlib.import_module("benchmark.conversations.scoring").turns  # type: ignore[no-any-return]
    except (ImportError, AttributeError):
        return None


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
    """What an engine gave, in a table cell."""
    if reply["outcome"] in NOTE:
        return NOTE[reply["outcome"]]
    amounts = [money(f["cents"]) for f in reply["figures"]]
    more = " and %d more" % (len(amounts) - 2) if len(amounts) > 2 else ""
    return reply["outcome"] + (": " + ", ".join(amounts[:2]) + more if amounts else "")


def gist(reply: Json, figures: Iterable[Any]) -> Any:
    """What two wordings are compared on: the outcome and which expected amounts it gave; with none
    of them, all it gave."""
    given = [f["cents"] for f in reply["figures"]]
    hit = tuple(f.cents for f in figures if f.cents in given)
    return reply["outcome"], hit or tuple(sorted(given))


def share(some: list[bool]) -> str:
    return "%d of %d" % (sum(some), len(some)) if some else "-"


def usd(some: list[float]) -> str:
    return "US$%.4f" % (sum(some) / len(some)) if some else "-"


class Campaign:
    def __init__(self, folder: str, cases: list[Any], judge: Judge | None) -> None:
        self.cases = {c.id: c for c in cases}
        self.played: dict[tuple[str, int, str], list[Json]] = {}
        self.right: dict[tuple[str, int, str], list[bool | None]] = {}
        for engine in ENGINES:
            for run, case, replies in results(folder, engine):
                if case in self.cases:
                    key = engine, run, case
                    self.played[key] = replies
                    self.right[key] = (
                        judge(self.cases[case], replies) if judge else [None] * len(replies)
                    )
        self.runs = sorted({run for _, run, _ in self.played})

    def turns(self, engine: str, prop: str, kind: str | None = None) -> Iterable[Any]:
        """(key, number from 0, expected turn, reply, right or None), leaving out what the engine
        cannot take."""
        for key, replies in self.played.items():
            case = self.cases[key[2]]
            if key[0] != engine or case.property != prop or kind not in (None, case.kind):
                continue
            for n, (t, r) in enumerate(zip(case.turns, replies)):
                if r["outcome"] != NOT_SUPPORTED:
                    yield key, n, t, r, self.right[key][n]

    def correct(self, engine: str, prop: str, kind: str) -> str:
        judged = [ok for _, _, _, _, ok in self.turns(engine, prop, kind) if ok is not None]
        cannot = sum(
            r["outcome"] == NOT_SUPPORTED
            for key, replies in self.played.items()
            if key[0] == engine
            and self.cases[key[2]].property == prop
            and self.cases[key[2]].kind == kind
            for r in replies
        )
        return share(judged) + (" (%d not supported)" % cannot if cannot else "")

    def groups(self, prop: str) -> dict[str, list[tuple[str, int, Any]]]:
        """{group of wordings: [(case id, turn number from 0, expected turn)]}"""
        out: dict[str, list[tuple[str, int, Any]]] = {}
        for case in self.cases.values():
            if case.property == prop:
                for n, t in enumerate(case.turns):
                    if t.group:
                        out.setdefault(t.group, []).append((case.id, n, t))
        return out

    def same(self, engine: str, run: int, wordings: list[tuple[str, int, Any]]) -> bool | None:
        """Whether every wording came to the same result. None: it cannot take them all."""
        got = [
            (self.played[engine, run, case][n], t)
            for case, n, t in wordings
            if (engine, run, case) in self.played
        ]
        if len(got) < 2 or any(r["outcome"] == NOT_SUPPORTED for r, _ in got):
            return None
        if any(r["outcome"] == FAILED for r, _ in got):
            return False
        return len({gist(r, t.figures) for r, t in got}) == 1

    def agreement(self, engine: str, prop: str) -> str:
        found = [self.same(engine, run, w) for w in self.groups(prop).values() for run in self.runs]
        return share([x for x in found if x is not None])

    def costs(self, engine: str, prop: str) -> tuple[list[float], list[float]]:
        """US$ of the first ask, and of the later asks compared with it."""
        first, later = [], []
        for key, _, t, r, _ in self.turns(engine, prop):
            if t.cost_against is None:
                continue
            before = self.played[key][t.cost_against - 1]
            if before["outcome"] != NOT_SUPPORTED:
                first.append(before["usage"]["cost_usd"])
                later.append(r["usage"]["cost_usd"])
        return first, later


def table(head: list[str], rows: list[list[str]]) -> list[str]:
    clean = [[" ".join(str(c).split()).replace("|", "/") for c in r] for r in [head, *rows]]
    lines = ["| %s |" % " | ".join(r) for r in clean]
    return [lines[0], "|" + " --- |" * len(head), *lines[1:]]


def summary(c: Campaign, judged: bool) -> str:
    out = [
        "# Conversation benchmark: summary",
        "",
        "Runs: %d. Cases: %d. There is no overall score." % (len(c.runs), len(c.cases)),
        "",
        "Right is counted per turn. A turn an engine cannot take by construction is shown as not "
        "supported: it is not a wrong answer, and it is in no average. No usable reply is a wrong answer.",
    ]
    if not judged:
        out += ["", "**Not scored yet:** the case author's scoring is not in this version."]
    for prop in PROPERTIES:
        rows = [["Right, %s" % k, *(c.correct(e, prop, k) for e in ENGINES)] for k in KINDS]
        rows.append(["Wordings that agree", *(c.agreement(e, prop) for e in ENGINES)])
        pairs = [c.costs(e, prop) for e in ENGINES]
        rows.append(["Cost of the first ask", *(usd(a) for a, _ in pairs)])
        rows.append(["Cost of the later ask", *(usd(b) for _, b in pairs)])
        title = prop.replace("_", " ").capitalize()
        out += ["", "## [%s](%s.md)" % (title, prop), "", *table(["", *ENGINES], rows)]
    return "\n".join(out) + "\n"


def of_property(c: Campaign, prop: str) -> str:
    out = ["# %s" % prop.replace("_", " ").capitalize()]
    mark = {True: "right", False: "wrong", None: "not scored"}
    groups = c.groups(prop)
    for name, wordings in groups.items():
        out += ["", "## Wordings: %s" % name]
        for run in c.runs:
            rows = []
            for case, n, t in wordings:
                cells = []
                for e in ENGINES:
                    got = c.played.get((e, run, case))
                    if not got:
                        cells.append("not run")
                    elif got[n]["outcome"] == NOT_SUPPORTED:
                        cells.append(shown(got[n]))
                    else:
                        cells.append("%s (%s)" % (shown(got[n]), mark[c.right[e, run, case][n]]))
                rows.append([t.text, *cells])
            say = {True: "all agree", False: "differ", None: "-"}
            rows.append(["**Same result**", *(say[c.same(e, run, wordings)] for e in ENGINES)])
            out += ["", "Run %d" % run, "", *table(["Wording", *ENGINES], rows)]
    for case in c.cases.values():
        if case.property != prop:
            continue
        out += [
            "",
            "## %s: %s" % (case.id, case.title),
            "",
            "%s. %s" % (case.kind.capitalize(), case.why),
        ]
        for run in c.runs:
            rows = []
            for n, t in enumerate(case.turns):
                cells = []
                for e in ENGINES:
                    got = c.played.get((e, run, case.id))
                    if not got or got[n]["outcome"] == NOT_SUPPORTED:
                        cells.append(shown(got[n]) if got else "not run")
                        continue
                    use = got[n]["usage"]
                    cells.append(
                        "%s (%s; %d calls, US$%.4f, %.0f s)"
                        % (
                            shown(got[n]),
                            mark[c.right[e, run, case.id][n]],
                            use["calls"],
                            use["cost_usd"],
                            use["seconds"],
                        )
                    )
                said = (
                    t.text
                    or {"confirm": "(confirms)", "month": "(a month arrives: %s)" % t.today}[t.do]
                )
                rows.append([str(n + 1), said, *cells])
            out += ["", "Run %d" % run, "", *table(["", "The person", *ENGINES], rows)]
    return "\n".join(out) + "\n"


def write_all(folder: str, cases: list[Any], judge: Judge | None = None) -> list[str]:
    judge = judge or scoring()
    c = Campaign(folder, cases, judge)
    texts = {"summary": summary(c, judge is not None), **{p: of_property(c, p) for p in PROPERTIES}}
    paths = []
    os.makedirs(os.path.join(folder, "pages"), exist_ok=True)
    for name, text in texts.items():
        paths.append(os.path.join(folder, "pages", name + ".md"))
        with open(paths[-1], "w", encoding="utf-8") as f:
            f.write(text)
    return paths
