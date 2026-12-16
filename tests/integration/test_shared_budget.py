"""Several processes share one budget file: the owner's page and a benchmark run, for example."""

from __future__ import annotations

import json
import multiprocessing
from pathlib import Path
from unittest import mock

from cashflow import llm

EACH, PROCESSES = 40, 6


def spend(path: str, limit: int) -> None:
    client = llm.ClaudeCodeClient(path, max_calls=limit, max_cost=1e9)
    with mock.patch.object(
        client, "_send", return_value={"ok": True, "cost_usd": 0.25, "tokens_in": 3}
    ):
        for _ in range(EACH):
            try:
                client.call("haiku", "", "")
            except llm.BudgetExceeded:
                return


def together(path: Path, limit: int) -> dict[str, float]:
    context = multiprocessing.get_context("spawn")
    workers = [context.Process(target=spend, args=(str(path), limit)) for _ in range(PROCESSES)]
    for w in workers:
        w.start()
    for w in workers:
        w.join()
        assert w.exitcode == 0
    spent: dict[str, float] = json.loads(path.read_text(encoding="utf-8"))
    return spent


def test_no_count_is_lost_when_processes_write_at_once(tmp_path: Path) -> None:
    n = EACH * PROCESSES
    spent = together(tmp_path / "b.json", 10_000)
    assert spent == {"calls": n, "cost_usd": n * 0.25, "tokens_in": n * 3, "tokens_out": 0}


def test_processes_together_stop_exactly_at_the_limit(tmp_path: Path) -> None:
    assert together(tmp_path / "b.json", 100)["calls"] == 100
