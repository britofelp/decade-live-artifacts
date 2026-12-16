"""Where files are kept. Every command and the page ask here; nothing else builds these names."""

from __future__ import annotations

import os
import re
from typing import NamedTuple

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data", "openfinance")


class Folders(NamedTuple):
    """storage: what cannot be made again. outputs: what can."""

    storage: str
    outputs: str

    def main(self, n: int) -> str:
        """The store of person n."""
        return os.path.join(self.storage, "u%d" % n, "store.sqlite")

    def mock(self, n: int) -> str:
        """The mock bank's call counters, which are its state."""
        return os.path.join(self.storage, "u%d" % n, "mock_counters.json")

    def output(self, n: int) -> str:
        return os.path.join(self.outputs, "u%d" % n)

    @property
    def page(self) -> str:
        """The page's own copies: answers, views and chat."""
        return os.path.join(self.storage, "ui")

    @property
    def budget(self) -> str:
        """Running total of real calls and their cost."""
        return os.path.join(self.storage, "model_budget.json")

    def users(self) -> set[int]:
        names = os.listdir(self.storage) if os.path.isdir(self.storage) else []
        return {int(m.group(1)) for m in (re.match(r"^u(\d+)$", d) for d in names) if m}


def under(root: str) -> Folders:
    return Folders(root, root)


RUNS = under(os.path.join(ROOT, "runs"))
