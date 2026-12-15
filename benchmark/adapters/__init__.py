"""Adapters by name.

`--engine perfect` is a fake from fakes.py. `--engine rules` loads benchmark/adapters/rules.py, which must define
ENGINE, a class with name, uses_model and step(Step) -> output (see contract.py).
"""

from __future__ import annotations

import importlib
import os
import re
import sys
from typing import Any

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(
    0, os.path.join(ROOT, "prototype")
)  # the adapters in this folder wrap the project's engines


def load(name: str) -> Any:
    from benchmark.adapters.fakes import ENGINES

    if name in ENGINES:
        return ENGINES[name]()
    if not re.fullmatch(r"[a-z][a-z0-9_]*", name):
        raise SystemExit("an engine name has only a-z, 0-9 and _: " + name)
    try:
        module = importlib.import_module("benchmark.adapters." + name)
    except ModuleNotFoundError as error:
        if error.name != "benchmark.adapters." + name:
            raise
        raise SystemExit("no engine %s: add benchmark/adapters/%s.py" % (name, name)) from None
    return module.ENGINE()
