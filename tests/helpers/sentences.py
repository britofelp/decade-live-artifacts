"""The sentences of both languages, the code that uses them, and values to write in each format."""

from __future__ import annotations

import glob
import os

from tests.helpers.builders import ROOT

from cashflow.web import texts

CODE = os.path.join(ROOT, "cashflow")


PT, EN = texts.TEXTS["pt"], texts.TEXTS["en"]


def read(name):
    """A file of the code, by its name alone: only the mock bank repeats one."""
    (path,) = [
        p for p in glob.glob(os.path.join(CODE, "**", name), recursive=True) if "ofb_mock" not in p
    ]
    with open(path, encoding="utf-8") as f:
        return f.read()


CASES = {
    "money": [0, 1, -5, 198605, -198605, 123456789],
    "axis": [0, 99900, 100000, 250000, 2000000, 120000000, -350000],
    "usd": [0, 0.0004, 0.075, 1.5, 1234.5],
    "pct": [0, 0.035, 0.12345, 0.2105, 1, -0.0351],
    "pct0": [0, 0.004, 0.005, 0.355, 1],
    "month_long": ["2026-08", "2025-03"],
    "month_short": ["2026-08", "2026-05"],
    "month_name": ["2026-02", "2026-12"],
    "date": ["2026-01-31", "2026-12-09"],
    "day": ["2026-08-12", "2026-02-01"],
    "seconds": [4, 1234.4],
}
