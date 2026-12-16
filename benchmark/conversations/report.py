"""Turns a score into a page: counts beside every percentage, and what was not measured said as such."""

from __future__ import annotations

from typing import Any

from benchmark.conversations.cases import PROPERTIES
from benchmark.conversations.contract import NO_REPLY, NOT_SUPPORTED, RELATIONS, USAGE
from benchmark.conversations.scoring import MEASURES, Tally


def _tally(t: Tally) -> str:
    text = "%d of %d (%.0f%%)" % (t.right, t.of, 100 * t.right / t.of) if t.of else "not measured"
    return text + (", %d gave nothing to judge" % t.unsaid if t.unsaid else "")


def _value(value: Any) -> str:
    return (
        "not reported"
        if value is None
        else "%.4f" % value
        if isinstance(value, float)
        else str(value)
    )


def page(result: dict[str, Any], engine: str) -> str:
    out = ["# Conversations: " + engine, "", "No overall score: each line is its own question.", ""]
    for part in PROPERTIES:
        got = result[part]
        out += [
            "## " + part,
            "",
            "Turns run: %d. Not run: %d. Not supported: %d. No usable reply: %d."
            % (got["turns"], got["not_run"], len(got[NOT_SUPPORTED]), len(got[NO_REPLY])),
            "",
            "| measure | right | what it asks |",
            "|---|---|---|",
        ]
        out += [
            "| %s | %s | %s |" % (name, _tally(got["measures"][name]), asks)
            for name, asks in MEASURES.items()
            if got["measures"][name].of or got["measures"][name].unsaid
        ]
        lost = [(name, where) for name in MEASURES for where in got["measures"][name].lost]
        if lost or got[NO_REPLY]:
            out += (
                ["", "Lost:", ""]
                + ["- %s: %s" % pair for pair in lost]
                + ["- no usable reply: " + e for e in got[NO_REPLY]]
            )
        out.append("")
    out += [
        "## Cost, first ask against later ask",
        "",
        "Only pairs where both answers were right get credit for being cheaper.",
        "",
        "| where | relation | both right | calls | tokens in | tokens out | US$ | seconds |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for relation in RELATIONS:
        for pair in (p for p in result["all"]["cost"] if p["relation"] == relation):
            cells = ["%s -> %s" % tuple(_value(v) for v in pair["usage"][m]) for m in USAGE]
            label = relation + (", " + pair["note"] if pair["note"] else "")
            right = (
                "yes"
                if pair["credit"]
                else "no, no credit"
                if False in (pair["first_right"], pair["later_right"])
                else "not known"
            )
            out.append(
                "| %s, against turn %d | %s | %s | %s |"
                % (pair["where"], pair["against"], label, right, " | ".join(cells))
            )
    out += [
        "",
        "## Usage in all",
        "",
        "| | sum | turns reporting it | turns at zero | turns not reporting |",
        "|---|---|---|---|---|",
    ]
    out += [
        "| %s | %s | %d | %d | %d |"
        % (
            m,
            _value(u["sum"]) if u["reported"] else "not reported",
            u["reported"],
            u["zero"],
            u["missing"],
        )
        for m, u in result["all"]["usage"].items()
    ]
    return "\n".join(out) + "\n"
