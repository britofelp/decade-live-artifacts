"""Where files are kept. Every command and the page ask here; nothing else builds these names.

storage/   main/u<N>.sqlite    the committed store of person N; only rebuild.py changes it
           work/u<N>.sqlite    what normal runs use, copied from main/ the first time
           page/u<N>/          the page's own copies: answers, views and chat
           mock/u<N>.json      the mock bank's call counters, which are its state
           model_budget.json   running total of real calls and their cost
outputs/   u<N>/ ...           what a run writes: ledgers, reports, checks, measurements
"""

from __future__ import annotations

import argparse
import os
import re
from typing import NamedTuple

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data", "openfinance")


class Folders(NamedTuple):
    storage: str
    outputs: str

    def main(self, n: int) -> str:
        return os.path.join(self.storage, "main", "u%d.sqlite" % n)

    def work(self, n: int) -> str:
        return os.path.join(self.storage, "work", "u%d.sqlite" % n)

    def newest(self, n: int) -> str:
        """What the page reads: the working store if a normal run made one, else the main one."""
        return self.work(n) if os.path.exists(self.work(n)) else self.main(n)

    def mock(self, n: int) -> str:
        return os.path.join(self.storage, "mock", "u%d.json" % n)

    def output(self, n: int) -> str:
        return os.path.join(self.outputs, "u%d" % n)

    @property
    def page(self) -> str:
        return os.path.join(self.storage, "page")

    @property
    def budget(self) -> str:
        return os.path.join(self.storage, "model_budget.json")

    def users(self) -> set[int]:
        names: list[str] = []
        for d in ("main", "work"):
            path = os.path.join(self.storage, d)
            names += os.listdir(path) if os.path.isdir(path) else []
        return {int(m.group(1)) for m in (re.match(r"^u(\d+)\.sqlite$", f) for f in names) if m}


def under(root: str) -> Folders:
    return Folders(os.path.join(root, "storage"), os.path.join(root, "outputs"))


HERE = under(ROOT)


def add_options(ap: argparse.ArgumentParser) -> None:
    ap.add_argument("--storage", help="folder of the stores (default: storage/)")
    ap.add_argument("--outputs", help="folder of what runs write (default: outputs/)")
    ap.add_argument("--runs-root", help="short for --storage X/storage --outputs X/outputs")


def chosen(args: argparse.Namespace) -> Folders:
    both = under(args.runs_root or ROOT)
    return Folders(args.storage or both.storage, args.outputs or both.outputs)
