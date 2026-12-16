"""Where files are kept: normal runs never change the main store, and migrate.py copies an old runs/ without losing
anything. Synthetic, no model."""
import os
import shutil
from pathlib import Path

import pytest
from builders import FIX, quiet_main
from test_rebuild import files

from cashflow import migrate
from cashflow.paths import under
from cashflow.web import server as ui

CUT = "2026-03-31"


@pytest.fixture
def made(tmp_path):
    """(arguments, folders) after one run of person 9, whose store was then made the main one."""
    folders = under(str(tmp_path))
    args = ["--user", "9", "--export-dir", FIX, "--runs-root", str(tmp_path)]
    assert quiet_main(args + ["--cut", "2026-01-31"])[0] == 0
    os.makedirs(os.path.dirname(folders.main(9)))
    os.replace(folders.work(9), folders.main(9))
    return args, folders


def test_a_normal_run_works_on_a_copy_of_the_main_store(made):
    args, folders = made
    before = files(os.path.join(folders.storage, "main"))
    assert folders.newest(9) == folders.main(9)
    assert quiet_main(args + ["--cut", CUT])[0] == 0
    assert quiet_main(args + ["--cut", CUT, "--correct", "reclassify", "--mcc", "5812", "--label", "eating_out"])[0] == 0
    assert files(os.path.join(folders.storage, "main")) == before
    assert folders.newest(9) == folders.work(9)


def test_the_page_opens_on_the_main_store_alone_and_gets_the_months_run_later(made):
    args, folders = made
    app = ui.App(folders, "/nonexistent", FIX)
    assert app.users() == [9]
    assert app.page(9, None)["cut"] == "2026-01-31"
    assert not os.path.exists(folders.work(9))
    assert quiet_main(args + ["--cut", "2026-02-28"])[0] == 0
    assert "2026-02-28" in app.page(9, None)["cuts"]


OLD = {
    "u1/store.sqlite": "storage/main/u1.sqlite", "u1/mock_counters.json": "storage/mock/u1.json",
    "u1/cut-2026-01-31/ledger.json": "outputs/u1/cut-2026-01-31/ledger.json",
    "u1/warm-check/cut-2026-01-31/store.sqlite": "outputs/u1/warm-check/cut-2026-01-31/store.sqlite",
    "ui/u1/store.sqlite": "storage/page/u1/store.sqlite", "ui/u1/snapshot-1.sqlite": "storage/page/u1/snapshot-1.sqlite",
    "model_budget.json": "storage/model_budget.json", "corrections-check/u1/store.sqlite": "outputs/corrections-check/u1/store.sqlite",
    "benchmark/ours/a.json": "outputs/benchmark/ours/a.json",
    "model_budget.json.lock": None, "u1-increment1/store.sqlite": None, "backup-2026/u1/store.sqlite": None,
}


@pytest.fixture
def old(tmp_path):
    for name in OLD:
        path = tmp_path / "runs" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("old " + name)
    return tmp_path


def move(root, *more):
    return migrate.main(["--runs", str(root / "runs"), "--runs-root", str(root / "new"), *more])


def test_a_dry_run_changes_nothing(old, capsys):
    before = files(str(old))
    assert move(old, "--dry-run") == 0
    assert files(str(old)) == before
    assert "nothing was changed" in capsys.readouterr().out


def test_every_file_lands_in_its_place_and_the_old_ones_stay(old):
    before = files(str(old / "runs"))
    assert move(old) == 0
    assert files(str(old / "runs")) == before
    assert files(str(old / "new")) == {v: before[k] for k, v in OLD.items() if v}
    assert move(old) == 0  # again: everything is already there


def test_nothing_already_there_is_overwritten(old, capsys):
    page, main = old / "new/storage/page/u1/store.sqlite", old / "new/storage/main/u1.sqlite"
    for path in (page, main):
        path.parent.mkdir(parents=True)
        path.write_text("newer")
    assert move(old) == 1
    assert page.read_text() == main.read_text() == "newer"
    out = capsys.readouterr().out
    assert "DIFFERENT, the one already there was kept: %s" % page in out
    assert "rebuilt store stays: %s" % main in out


def test_the_rebuilt_copy_gives_the_runs_and_the_old_folder_gives_the_page(old):
    shutil.copytree(old / "runs", old / "rebuilt")
    for name in ("u1/cut-2026-01-31/ledger.json", "ui/u1/store.sqlite"):
        (old / "rebuilt" / name).write_text("rebuilt")
    assert move(old, "--rebuilt", str(old / "rebuilt")) == 0
    assert (old / "new/outputs/u1/cut-2026-01-31/ledger.json").read_text() == "rebuilt"
    assert (old / "new/storage/page/u1/store.sqlite").read_text() == "old ui/u1/store.sqlite"


def test_a_store_in_use_stops_it(old):
    Path(str(old / "runs/ui/u1/store.sqlite") + "-journal").write_text("x")
    with pytest.raises(SystemExit, match="stop the page first"):
        move(old)
    assert not (old / "new").exists()
