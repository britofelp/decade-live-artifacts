"""rebuild.py: the count comes before any call, stored answers are reused, and the limit holds. Synthetic, fake model."""

import hashlib
import json
import os

import pytest
from test_judgment import CUTS

from cashflow import rebuild
from cashflow.paths import under

OK = "The table below gives the figures for this section."
BAD = "Net was R$987654.32."  # not one of the facts: the number check refuses it
NEED = 7  # paragraphs the model writes about the synthetic person, as in test_report


@pytest.fixture
def world(env):
    for c in CUTS:
        env.cut(c)
    folders = under(env.root)
    os.makedirs(os.path.dirname(folders.main(7)))
    os.replace(folders.work(7), folders.main(7))
    env.prompts.clear()
    return env


@pytest.fixture
def go(world, tmp_path, capsys):
    """go(limit, replies) -> (exit code, printout). Without replies it only counts."""

    def run(limit, replies=None):
        argv = ["--limit", str(limit), "--users", "7", "--runs-root", world.root]
        argv += ["--export-dir", world.dir]
        if replies is not None:
            fixture = tmp_path / "replies.json"
            fixture.write_text(json.dumps({"raw": replies, "default": "unknown"}), encoding="utf-8")
            argv += ["--model", "fake:%s" % fixture]
        capsys.readouterr()
        return rebuild.main(argv), capsys.readouterr().out

    return run


def files(root):
    out = {}
    for d, _, names in os.walk(root):
        for n in names:
            with open(os.path.join(d, n), "rb") as f:
                out[os.path.relpath(os.path.join(d, n), root)] = hashlib.sha256(
                    f.read()
                ).hexdigest()
    return out


def world_files(folders):
    """The main store, the bank's counters and the outputs, without the backups."""
    out = {d: files(os.path.join(folders.storage, d)) for d in ("main", "mock")}
    out["outputs"] = files(folders.outputs)
    return {(d, n): h for d, found in out.items() for n, h in found.items()}


def backups(world):
    return [d for d in os.listdir(under(world.root).storage) if d.startswith("backup-")]


def test_counting_makes_no_call_and_changes_no_file(world, go):
    before = files(world.root)
    rc, out = go(NEED)
    assert rc == 0
    assert "Model calls needed: %d; at most %d" % (NEED, 2 * NEED) in out
    assert world.prompts == []
    assert files(world.root) == before


def test_over_the_limit_stops_before_any_call_with_the_backup_made(world, go):
    before = world_files(under(world.root))
    rc, out = go(NEED - 1, [OK] * 20)
    assert rc == 3
    assert "STOPPED before any call" in out
    assert world.prompts == []
    assert world_files(under(world.root)) == before
    (b,) = backups(world)
    assert set(world_files(under(os.path.join(world.root, "storage", b)))) == set(before)


def test_the_rebuild_makes_the_calls_it_counted_and_a_second_one_needs_none(world, go):
    decisions = rebuild.counts(under(world.root), 7)
    rc, out = go(NEED, [OK] * NEED)
    assert rc == 0, out
    assert len(world.prompts) == NEED
    assert "Done: %d model calls" % NEED in out
    assert rebuild.counts(under(world.root), 7) == decisions  # every stored decision reused
    rc, out = go(0, [])
    assert rc == 0, out
    assert "Model calls needed: 0" in out
    assert len(world.prompts) == NEED


def test_a_refused_reply_counts_against_the_limit_and_paid_paragraphs_are_kept(world, go):
    rc, out = go(NEED, [BAD] + [OK] * 20)
    assert rc == 3
    assert "the limit of %d calls is reached" % NEED in out
    assert len(world.prompts) == NEED
    _, out = go(NEED)
    assert "Model calls needed: 1;" in out
