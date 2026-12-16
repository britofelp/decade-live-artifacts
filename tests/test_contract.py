"""Contract items for the walking skeleton: ledger.jsonl record, warm-check that can fail, customer_data never opened.
Synthetic fixtures only; localhost only; no model calls."""
import json
import os
import shutil
import sqlite3
from pathlib import Path

import pytest

from cashflow.paths import under
from builders import FIX, quiet_main

from cashflow import cli as run
from cashflow.decide import privacy as pv
from cashflow.ingest.ofb_mock.server import Transmitter

C1, C2 = "2026-01-31", "2026-02-28"


class Cli:
    """The command line for synthetic user 9, writing under one temporary folder."""

    def __init__(self, runs_root, export=FIX):
        self.args = ["--user", "9", "--export-dir", str(export), "--runs-root", str(runs_root)]
        self.root = Path(under(str(runs_root)).output(9))
        self.store = under(str(runs_root)).work(9)

    def __call__(self, *argv):
        return quiet_main(self.args + list(argv))

    def recs(self):
        return [json.loads(x) for x in (self.root / "ledger.jsonl").read_text(encoding="utf-8").splitlines()]

    def query(self, sql):
        conn = sqlite3.connect(self.store)
        rows = conn.execute(sql).fetchall()
        conn.close()
        return rows


@pytest.fixture
def cli(tmp_path):
    return Cli(tmp_path)


def test_record_has_every_contract_field(cli):
    assert cli("--cut", C1)[0] == 0
    (r,) = cli.recs()
    for k in ("user", "cut", "totals", "new_since_previous_cut", "model_calls", "tokens_in", "tokens_out", "cost_usd",
              "wall_time_s", "transactions_total", "ledger_sha256", "sync"):
        assert k in r
    assert (r["user"], r["cut"]) == ("U9", C1)


def test_model_calls_reported_by_tier_with_zero_tokens_and_cost(cli):
    cli("--cut", C1)
    (r,) = cli.recs()
    assert r["model_calls"] == {"haiku": 0, "sonnet": 0, "opus": 0}
    assert (r["tokens_in"], r["tokens_out"], r["cost_usd"]) == (0, 0, 0.0)


def test_wall_time_is_a_positive_number(cli):
    cli("--cut", C1)
    (r,) = cli.recs()
    assert isinstance(r["wall_time_s"], float)
    assert r["wall_time_s"] > 0


def test_new_since_previous_cut_counts_first_seen_rows_only(cli):
    cli("--cut", C1)
    cli("--cut", C2)
    r1, r2 = cli.recs()
    assert r1["new_since_previous_cut"] == r1["transactions_total"]  # first cut: everything is new
    assert r2["transactions_total"] - r1["transactions_total"] == r2["new_since_previous_cut"]
    assert r2["new_since_previous_cut"] < r2["transactions_total"]


def test_totals_in_record_match_ledger_json_on_disk(cli):
    cli("--cut", C1)
    (r,) = cli.recs()
    led = json.loads((cli.root / ("cut-%s" % C1) / "ledger.json").read_text(encoding="utf-8"))
    assert r["totals"] == led["totals"]


def test_one_record_appended_per_run(cli):
    cli("--cut", C1)
    cli("--cut", C1)
    assert len(cli.recs()) == 2


# A check that cannot fail is no check: break each property and expect exit 1.


@pytest.fixture
def synced(cli):
    """The command line after a first run at C1."""
    assert cli("--cut", C1)[0] == 0
    return cli


def test_passes_on_the_unmodified_pipeline(synced):
    rc, out = synced("--warm-check", "--cut", C2)
    assert rc == 0
    assert "WARM CHECK PASS" in out


def test_fails_when_html_differs_between_runs(synced, monkeypatch):
    real = run.render
    calls = []

    def flaky(*a):
        calls.append(1)
        return real(*a) + ("<!-- %d -->" % len(calls))

    monkeypatch.setattr(run, "render", flaky)
    rc, out = synced("--warm-check", "--cut", C2)
    assert rc == 1
    assert "index.html  run-1 vs run-2: DIFFERENT" in out
    assert "WARM CHECK FAIL" in out


def test_fails_when_ledger_differs_between_runs(synced, monkeypatch):
    real = run.build
    calls = []

    def flaky(conn, cut):
        calls.append(1)
        led = real(conn, cut)
        led["noise"] = len(calls)
        return led

    monkeypatch.setattr(run, "build", flaky)
    rc, out = synced("--warm-check", "--cut", C2)
    assert rc == 1
    assert "ledger.json run-1 vs run-2: DIFFERENT" in out


def test_fails_when_a_model_call_is_recorded(synced, monkeypatch):
    real = run.run_cut

    def with_model_call(*a, **kw):
        rec, lb, hb = real(*a, **kw)
        rec["model_calls"] = dict(rec["model_calls"], haiku=1)
        return rec, lb, hb

    monkeypatch.setattr(run, "run_cut", with_model_call)
    rc, out = synced("--warm-check", "--cut", C2)
    assert rc == 1
    assert "model calls: 2" in out
    assert "WARM CHECK FAIL" in out


def test_warm_run_does_not_touch_the_main_store(synced):
    count = "SELECT COUNT(*), MAX(id) FROM raw_responses"
    before = synced.query(count)
    synced("--warm-check", "--cut", C2)
    assert before == synced.query(count)


# Customer data is never served, stored or sent.

CUSTOMER_PATHS = ("/open-banking/customers/v2/personal/identifications", "/customer_data", "/__mock/window")


@pytest.fixture
def forget_holder():
    """A run keeps the holder's name and ids in module memory: clear them for the next test."""
    yield
    pv.load_holder(None)


def test_customer_data_is_never_served_stored_or_sent(tmp_path, forget_holder):
    """The run reads it in memory to mask the holder; no output, store or call log holds any of its values."""
    exp, runs = tmp_path / "exp", tmp_path / "runs"
    shutil.copytree(FIX, str(exp))
    (exp / "customer_data.json").write_text(json.dumps(
        {"identifications": {"data": [{"civilName": "SYNTHCUSTOMERSENTINEL",
                                       "documents": {"cpfNumber": "98765432100"}}]}}), encoding="utf-8")
    assert Cli(runs, exp)("--all-cuts")[0] == 0
    files = [p for p in runs.rglob("*") if p.is_file()]
    assert files
    for p in files:
        body = p.read_bytes()
        assert b"SYNTHCUSTOMERSENTINEL" not in body, p.name
        assert b"98765432100" not in body, p.name
        assert b"customer_data" not in body, p.name
    t = Transmitter(str(exp), "2026-01-31")
    assert "customer_data" not in t.data
    for path in CUSTOMER_PATHS:
        _, body, _ = t.handle("GET", path)
        assert b"SYNTHCUSTOMERSENTINEL" not in (body or b"")


def test_mock_server_never_opens_customer_data(tmp_path, monkeypatch):
    for name in os.listdir(FIX):
        shutil.copy(os.path.join(FIX, name), str(tmp_path))
    (tmp_path / "customer_data.json").write_text('{"marker": "SYNTH-CUSTOMER-SENTINEL"}', encoding="utf-8")
    real_open = open
    opened = []

    def spy(file, *a, **kw):
        opened.append(os.path.basename(str(file)))
        return real_open(file, *a, **kw)

    with monkeypatch.context() as m:
        m.setattr("builtins.open", spy)
        t = Transmitter(str(tmp_path), "2026-01-31")
    assert "accounts.json" in opened  # the spy saw the reads
    assert "customer_data.json" not in opened
    for path in CUSTOMER_PATHS:
        _, body, _ = t.handle("GET", path)
        assert b"SYNTH-CUSTOMER-SENTINEL" not in (body or b"")


def test_sync_never_requests_a_customer_endpoint(cli):
    cli("--cut", C1)
    eps = [r[0] for r in cli.query("SELECT DISTINCT endpoint FROM sync_log")]
    paths = [r[0] for r in cli.query("SELECT params FROM raw_responses")]
    assert eps
    assert not [e for e in eps if "customer" in e.lower()]
    assert not [p for p in paths if "customer" in p.lower()]
