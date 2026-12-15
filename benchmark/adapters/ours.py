"""This project's pipeline: each payee decided once, typed corrections replayed by code."""

from __future__ import annotations

from benchmark.adapters._pipeline import Pipeline


class ENGINE(Pipeline):
    name = "ours"
    reserve = 0.02
