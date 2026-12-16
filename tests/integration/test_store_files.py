"""Where files are kept: normal runs never change the main store. Synthetic, no model."""

import os

import pytest

from cashflow.paths import under
from cashflow.web import server as ui
from tests.helpers.builders import FIX, files, quiet_main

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
    assert (
        quiet_main(
            args
            + ["--cut", CUT, "--correct", "reclassify", "--mcc", "5812", "--label", "eating_out"]
        )[0]
        == 0
    )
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
