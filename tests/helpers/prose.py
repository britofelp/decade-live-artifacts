"""A client that answers from a list, and the cache its sentences go to."""

from __future__ import annotations

import sqlite3

import pytest

from cashflow.analyse import report


class Stub:
    """A client that answers from a list; ok=False when the text is None."""

    def __init__(self, texts):
        self.texts, self.calls = list(texts), []

    def call(self, model, system, prompt):
        self.calls.append((model, system, prompt))
        t = self.texts.pop(0)
        return {
            "ok": t is not None,
            "text": t or "",
            "model_id": model,
            "tokens_in": 1,
            "tokens_out": 1,
            "cost_usd": 0.0,
        }


@pytest.fixture
def conn():
    conn = sqlite3.connect(":memory:")
    yield conn
    conn.close()


def cached(conn):
    conn.executescript(report.SCHEMA)
    return conn.execute("SELECT COUNT(*) FROM prose_cache").fetchone()[0]
