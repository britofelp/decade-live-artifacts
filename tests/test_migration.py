"""The columns added to llm_calls: old stores get them when opened, and a store in the old format
never stops new months from reaching the page."""

import contextlib
import io
import json
import os
import sqlite3
from contextlib import closing
from unittest import mock

import pytest

from cashflow.paths import under
import test_ui_review
from builders import FIX, quiet_main
from test_judgment import CUTS

from cashflow.decide import decisions as dec
from cashflow.ingest.sync import open_store

NEW = [name for name, _ in dec.CALL_COLUMNS]
MODEL = "fake:" + os.path.join(FIX, "model_replies.json")


def columns(conn):
    return [r[1] for r in conn.execute("PRAGMA table_info(llm_calls)")]


def to_old_format(path):
    """Rebuild llm_calls as it was before the migration, with the same rows."""
    with closing(sqlite3.connect(path)) as c:
        old = [name for name in columns(c) if name not in NEW]
        for op in ("update", "delete"):
            c.execute("DROP TRIGGER IF EXISTS llm_calls_no_" + op)
        c.execute("ALTER TABLE llm_calls RENAME TO newer")
        c.executescript(dec.SCHEMA)
        c.execute("INSERT INTO llm_calls SELECT %s FROM newer" % ", ".join(old))  # noqa: S608 - fixed names
        c.execute("DROP TABLE newer")
        c.commit()
        assert columns(c) == old


def rows(path, cols="*"):
    with closing(sqlite3.connect(path)) as c:
        return c.execute("SELECT %s FROM llm_calls ORDER BY id" % cols).fetchall()  # noqa: S608 - fixed names


@pytest.fixture
def cli(tmp_path):
    """Runs the command line on the synthetic export; returns the store's path."""

    def call(*args):
        base = ["--user", "9", "--export-dir", FIX, "--runs-root", str(tmp_path), "--model", MODEL]
        assert quiet_main([*base, *args])[0] == 0
        return under(str(tmp_path)).work(9)

    return call


def test_opening_an_old_store_adds_the_columns_and_changes_no_row(cli):
    store = cli("--cut", CUTS[0])
    to_old_format(store)
    before = rows(store)
    assert before
    assert cli("--cut", CUTS[0]) == store  # nothing new: no call is made
    nulls = (None,) * len(NEW)
    assert rows(store) == [r + nulls for r in before]
    with closing(sqlite3.connect(store)) as c:
        for sql in ("UPDATE llm_calls SET ms=1", "DELETE FROM llm_calls"):
            with pytest.raises(sqlite3.DatabaseError, match="append-only"):
                c.execute(sql)


def test_migrating_twice_does_nothing_and_matches_a_new_store(cli):
    store = cli("--cut", CUTS[0])
    to_old_format(store)
    with closing(sqlite3.connect(store)) as old, closing(open_store(":memory:")) as new:
        dec.init(old)
        dec.init(old)
        dec.init(new)
        assert columns(old) == columns(new)
        assert columns(new)[-len(NEW) :] == NEW


def test_migrating_a_store_without_the_table_is_harmless():
    with closing(sqlite3.connect(":memory:")) as c:
        dec.migrate(c)
        assert columns(c) == []


def test_new_calls_store_their_time_and_tokens(cli):
    store = cli("--cut", CUTS[0])
    stored = rows(store, "ms, claude_ms, tokens_new, tokens_in")
    assert stored
    for ms, claude_ms, tokens_new, tokens_in in stored:
        assert ms >= 0
        assert (claude_ms, tokens_new) == (None, tokens_in)


def test_warm_check_works_from_an_old_store(cli):
    store = cli("--cut", CUTS[0])
    cli("--cut", CUTS[1])
    to_old_format(store)
    cli("--warm-check", "--cut", CUTS[1])


class TestNewMonthsReachThePage(test_ui_review.Review):
    """The page's copy and the main store may be migrated at different times, in either order."""

    ran = CUTS[:3]

    def arrives(self, *old):
        ref = self.question(CUTS[1], person=True)["ref"]
        self.relabel("housing")
        self.yes(self.app.answer(7, CUTS[1], ref, "é meu aluguel"))  # one call of the person's own
        self.cut(CUTS[3])
        for path in old:
            to_old_format(path)
        with open(self.store, "rb") as f:
            main = f.read()
        page = self.app.page(7, None)
        self.assertEqual((page["cut"], page["notice"], page["changes"]), (CUTS[3], None, 1))
        with open(self.store, "rb") as f:
            self.assertEqual(f.read(), main)  # the page never writes to the main store
        copy = rows(self.app._path(7), "cut, prompt")
        # every call of the main store once, plus the person's own
        self.assertEqual(len(copy), len(rows(self.store)) + 1)

    def test_old_copy_and_migrated_main_store(self):
        self.arrives(self.app._path(7))

    def test_migrated_copy_and_old_main_store(self):
        self.arrives(self.store)

    def test_both_old(self):
        self.arrives(self.app._path(7), self.store)

    def test_undo_brings_calls_back_between_old_stores(self):
        ref = self.question(CUTS[1], person=True)["ref"]
        self.app.answer(7, CUTS[1], ref, "Moradia")
        self.app.restore(7)
        view = {"op": "view", "title": "Gastos", "filter": {"direction": "out"}}
        self.claude.reply = dict(view, group_by="month", measure="sum")
        self.app.ask(7, CUTS[2], "gastos por mês")  # one call, no change
        for path in (self.app._path(7), self.app._snapshots(7)[0], self.store):
            if os.path.exists(path):
                to_old_format(path)
        self.app.page(7, None)
        self.app.restore(7, True)
        self.assertEqual(self.app.page(7, None)["changes"], 1)
        # every call of the main store once, plus that one
        self.assertEqual(len(rows(self.app._path(7))), len(rows(self.store)) + 1)

    def test_a_mismatch_is_said_not_swallowed(self):
        self.app.page(7, None)
        self.cut(CUTS[3])
        to_old_format(self.app._path(7))
        err = io.StringIO()
        broken = sqlite3.OperationalError(
            "table llm_calls has 13 columns but 19 values were supplied"
        )
        bring = mock.patch.object(test_ui_review.ui.ud, "bring", side_effect=broken)
        with bring, contextlib.redirect_stderr(err):
            page = self.app.page(7, None)
        self.assertEqual(page["cut"], CUTS[2])
        self.assertIn("meses novos", page["notice"])
        self.assertIn("13 columns", page["notice"])
        self.assertIn("13 columns", err.getvalue())
        page = self.app.page(7, None)  # tried again on the next load
        self.assertEqual((page["cut"], page["notice"]), (CUTS[3], None))

    def test_a_run_that_is_writing_is_waited_for_in_silence(self):
        self.app.page(7, None)
        self.cut(CUTS[3])
        busy = sqlite3.OperationalError("database is locked")
        with mock.patch.object(test_ui_review.ui.ud, "bring", side_effect=busy):
            page = self.app.page(7, None)
        self.assertEqual((page["cut"], page["notice"]), (CUTS[2], None))


def test_stage_times_are_in_the_run_log_only(cli, tmp_path):
    cli("--cut", CUTS[0])
    cli("--report", "--cut", CUTS[0], "--model", "none")
    line = json.loads((tmp_path / "outputs" / "u9" / "ledger.jsonl").read_text().splitlines()[-1])
    stages = line["telemetry"]["stages"]
    assert [s["stage"] for s in stages] == ["sync", "ledger", "decisions", "analysis"]
    assert all(s["ok"] and s["rows"] > 0 for s in stages)
    assert len(line["telemetry"]["calls"]) == sum(line["model_calls"].values()) > 0
    assert stages[2]["calls"] == line["telemetry"]["calls"]
    report = json.loads((tmp_path / "outputs" / "u9" / "telemetry.jsonl").read_text())
    assert [s["stage"] for s in report["stages"]] == ["report"]
    for path in (tmp_path / "outputs" / "u9").rglob("*"):
        if path.suffix in (".json", ".html", ".md") or path.name == "runs.jsonl":
            assert "telemetry" not in path.read_text(encoding="utf-8"), path.name
