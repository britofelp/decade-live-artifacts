"""CLI: sync one user's cut(s) from the in-process mock bank, rebuild the ledger, write outputs.

Every command starts with  python3 -m cashflow --user 1
  --cut 2026-01-31
  --all-cuts                       monthly cuts across the export window
  --all-cuts --model claude        real calls; the default, none, never spends
  --warm-check --cut 2026-02-28 [--model claude]
  --cold-check --cut 2026-08-31 --model claude
  --correct reclassify --cut 2026-04-30 --payee "<name>" --type PIX --label rent
  --model claude --correct-text "o PIX mensal pra <name> é meu aluguel"      proposes
  --confirm 3                      stores proposal 3; --discard 3 drops it
  --trace --view 5                 the rows behind the view of correction 5
  --trace --label groceries --month 2026-03                (or --tx <ledger key>)
  --cut 2026-08-31 --trace --label rent --no-demo          as the report: no demo corrections
  --report --cut 2026-08-31 [--model claude]               the analysis, prose cached (report.py)

The store of person N is storage/work/u<N>.sqlite, copied from storage/main/ the first time: raw
landing store, sync_log, decisions, derived ledger tables. Where everything is kept: paths.py.

Outputs (git-ignored), under outputs/u<N>/:
  cut-<date>/ledger.json      canonical JSON (sorted keys); no timestamps
  cut-<date>/analysis.json    category x month, unknown share, and the decision behind every row
  cut-<date>/index.html       static view (views.py)
  cut-<date>/ledger_meta.json build time and wall time (the only timestamps)
  metrics.json                flips, cost vs change, unknown share, warm and cold determinism
  ledger.jsonl                one record per run: totals, new rows, model calls, tokens, cost, times

Real calls stop at 4,300 or US$15 in all, as counted in storage/model_budget.json.

Warm check: copies the raw rows and sync log of cuts < k from the main store into
outputs/u<N>/warm-check/cut-<k>/store.sqlite (a scratch copy, rebuilt each check), runs cut k
twice on it (run-1, run-2) against a fresh mock, and compares ledger.json, analysis.json and
index.html byte-for-byte. Run-1 may call the model for keys new at k; run-2 must make 0
calls, as counted by the model client. Cold check: runs cut k twice from an empty store and
reports how many labels differ.
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import os
import re
import shutil
import sqlite3
import sys
import time
from typing import Any, TypedDict

from cashflow import paths
from cashflow.analyse import metrics, oneoff, report
from cashflow.analyse.analysis import Share, analyse, trace
from cashflow.analyse.views import render
from cashflow.decide import corrections
from cashflow.decide import decisions as dec
from cashflow.decide import judgment as jd
from cashflow.decide import privacy as pv
from cashflow.ingest.ledger import DuplicateCounts, Restatement, Totals, build
from cashflow.ingest.ofb_mock.server import Transmitter, start
from cashflow.ingest.sync import SyncSummary, http_get, open_store, sync_cut
from cashflow.llm import (
    COST_NOTE,
    BudgetExceeded,
    ClaudeCodeClient,
    Client,
    FakeClient,
    Stats,
)
from cashflow.telemetry import Recorder, RunRecord
from cashflow.util import canonical, month_end, month_ends, parse_day

# the parts of index.html that depend on the history of runs, not on the data
DECISION_LOG = "<h2>Decision log"
NEVER_ASKED = r"<tr><td>of which no model was available.*?</tr>"
STATE = {
    "raw_responses": "cut<?",
    "sync_log": "cut<?",
    "llm_calls": "cut<?",
    "corrections": "cut<=?",
    "decisions": "cut<?",
    "pseudonyms": "cut<?",
}  # what exists when cut k starts


class CutRecord(TypedDict):
    """One line of ledger.jsonl."""

    user: str
    cut: str
    mode: str
    transactions_total: int
    new_since_previous_cut: int
    pending: int
    replaced: int
    matured: int
    mirrors: dict[str, int]
    totals: Totals
    restated_closed_months: list[Restatement]
    fx_missing_brl: int
    bill_only_fx_check: dict[str, int]
    card_cross_id_duplicates: DuplicateCounts
    model_calls: dict[str, int]
    tokens_in: int
    tokens_out: int
    cost_usd: float
    cost_note: str
    keys_total: int
    new_keys: int
    new_keys_to_model: int
    unknown: Share
    purpose_not_stated: Share
    wall_time_s: float
    sync: SyncSummary
    calls_vs_caps: dict[str, dict[str, int | None]]
    ledger_sha256: str
    analysis_sha256: str
    html_sha256: str
    telemetry: RunRecord


def find_export(data_root: str, n: int) -> str:
    """openfinance-<n>/connection_raw_snapshot/<type>/<uuid>/<uuid>/ (paths hold ':', walked with
    listdir)."""
    cur = os.path.join(data_root, "openfinance-%d" % n, "connection_raw_snapshot")
    for _ in range(3):
        subs = sorted(x for x in os.listdir(cur) if os.path.isdir(os.path.join(cur, x)))
        if len(subs) != 1:
            raise SystemExit("expected exactly one subdirectory under the user export")
        cur = os.path.join(cur, subs[0])
    return cur


def set_as_of(base: str, cut: str) -> None:
    st, body, _ = http_get_put(base + "/__mock/as-of?date=" + cut)
    if st != 200:
        raise SystemExit("mock refused the as-of date")


def http_get_put(url: str) -> tuple[int, bytes, dict[str, str]]:
    import urllib.request

    req = urllib.request.Request(url, method="PUT")  # noqa: S310 - the local mock only
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with opener.open(req, timeout=10) as r:
        return r.status, r.read(), dict(r.headers)


def run_cut(
    conn: sqlite3.Connection,
    base: str,
    user: str,
    cut: str,
    out_root: str,
    mode: str,
    jsonl_path: str,
    client: Client | None = None,
    pending: jd.Pending | None = None,
) -> tuple[CutRecord, bytes, bytes]:
    """Sync + rebuild + write outputs for one cut. Returns (record, ledger_bytes, html_bytes)."""
    t0 = time.perf_counter()
    # goes to ledger.jsonl only, never to a compared output
    timed = Recorder(client.records if client else ())
    with timed.stage("sync") as s:
        set_as_of(base, cut)
        summary = sync_cut(conn, base, cut)
        s.rows = summary["raw_rows"]
    with timed.stage("ledger") as s:
        led = build(conn, cut)
        s.rows = led["counts"]["transactions_total"]
    led["user"] = user
    ledger_bytes = canonical(led)
    dec.init(conn)
    before = client.snapshot() if client else None
    known = {r[0] for r in conn.execute("SELECT DISTINCT key FROM decisions")}
    with timed.stage("decisions") as s:
        rows = jd.resolve(conn, cut, client, pending)
        s.rows = len(rows)
    with timed.stage("analysis") as s:
        an = analyse(conn, rows, led)
        analysis_bytes = canonical(an)
        html_bytes = render(conn, user, cut, led, an, rows).encode("utf-8")
        s.rows = len(rows)
    spent: Stats = {"calls": {}, "tokens_in": 0, "tokens_out": 0, "cost_usd": 0.0}
    if client and before:  # measured by the client wrapper, the only way to reach a model
        now = client.snapshot()
        spent = {
            "calls": {m: n - before["calls"].get(m, 0) for m, n in now["calls"].items()},
            "tokens_in": now["tokens_in"] - before["tokens_in"],
            "tokens_out": now["tokens_out"] - before["tokens_out"],
            "cost_usd": now["cost_usd"] - before["cost_usd"],
        }
    keys = {e["dkey"] for e in rows}
    model_keys = {
        r[0] for r in conn.execute("SELECT key FROM decisions WHERE llm_call IS NOT NULL")
    }
    wall = round(time.perf_counter() - t0, 3)
    d = os.path.join(out_root, "cut-%s" % cut)
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, "ledger.json"), "wb") as f:
        f.write(ledger_bytes)
    with open(os.path.join(d, "index.html"), "wb") as f:
        f.write(html_bytes)
    with open(os.path.join(d, "analysis.json"), "wb") as f:
        f.write(analysis_bytes)
    caps = {}
    for ep, cap, used in conn.execute(
        "SELECT endpoint, MAX(cap), MAX(used_in_month) FROM sync_log WHERE sync_run=? GROUP BY "
        "endpoint ORDER BY endpoint",
        (summary["sync_run"],),
    ):
        caps[ep] = {"cap": cap, "max_used_in_month": used}
    c = led["counts"]
    rec: CutRecord = {
        "user": user,
        "cut": cut,
        "mode": mode,
        "transactions_total": c["transactions_total"],
        "new_since_previous_cut": c["new_since_previous_cut"],
        "pending": c["pending"],
        "replaced": c["replaced_by_id"] + c["replaced_linked"],
        "matured": c["matured"],
        "mirrors": c["mirrors"],
        "totals": led["totals"],
        "restated_closed_months": led["restated_closed_months"],
        "fx_missing_brl": c["fx_missing_brl"],
        "bill_only_fx_check": c["bill_only_fx_check"],
        "card_cross_id_duplicates": c["card_cross_id_duplicates"],
        "model_calls": {m: spent["calls"].get(m, 0) for m in ("haiku", "sonnet", "opus")},
        "tokens_in": spent["tokens_in"],
        "tokens_out": spent["tokens_out"],
        "cost_usd": round(spent["cost_usd"], 6),
        "cost_note": COST_NOTE,
        "keys_total": len(keys),
        "new_keys": len(keys - known),
        "new_keys_to_model": len((keys - known) & model_keys),
        "unknown": an["unknown"],
        "purpose_not_stated": an["purpose_not_stated"],
        "wall_time_s": wall,
        "sync": summary,
        "calls_vs_caps": caps,
        "ledger_sha256": hashlib.sha256(ledger_bytes).hexdigest(),
        "analysis_sha256": hashlib.sha256(analysis_bytes).hexdigest(),
        "html_sha256": hashlib.sha256(html_bytes).hexdigest(),
        "telemetry": timed.run(),
    }
    with open(os.path.join(d, "ledger_meta.json"), "w", encoding="utf-8") as f:
        json.dump(
            {
                "built_at_utc": datetime.datetime.now(datetime.timezone.utc)
                .replace(microsecond=0, tzinfo=None)
                .isoformat()
                + "Z",
                "wall_time_s": wall,
                "mode": mode,
                "sync": summary,
            },
            f,
            sort_keys=True,
            indent=1,
        )
    with open(jsonl_path, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, sort_keys=True) + "\n")
    return rec, ledger_bytes, html_bytes


def cuts_for(base: str) -> list[str]:
    st, body, _ = http_get(base + "/__mock/window")
    w = json.loads(body)
    return [d.isoformat() for d in month_ends(parse_day(w["first"]), parse_day(w["last"]))]


def prev_cut(cut: str) -> str:
    d = parse_day(cut)
    return month_end(d.replace(day=1) - datetime.timedelta(days=1)).isoformat()


def print_rec(r: CutRecord) -> None:
    print(
        "cut %s  mode %-11s tx %5d  new %5d  pending %3d  replaced %3d  matured %3d  mirrors %s  "
        "calls %d (+%d pages)"
        "  new keys %d  model calls %d  cost $%.4f  unknown %.1f%%/%.1f%%  wall %.2fs"
        % (
            r["cut"],
            r["mode"],
            r["transactions_total"],
            r["new_since_previous_cut"],
            r["pending"],
            r["replaced"],
            r["matured"],
            json.dumps(r["mirrors"], sort_keys=True),
            r["sync"]["calls"],
            r["sync"]["pages"],
            r["new_keys"],
            sum(r["model_calls"].values()),
            r["cost_usd"],
            100 * r["unknown"]["rows_share"],
            100 * r["unknown"]["value_share"],
            r["wall_time_s"],
        )
    )


def print_gaps(pending: jd.Pending, old: list[dec.Decision]) -> int:
    """Say what the model did not judge. -> the exit code: 3 at the limit, 4 if a call failed."""
    if old:
        print(
            "%d stored decision%s only record an unusable model reply and will be judged again by "
            "the next run with a model: %s"
            % (len(old), "" if len(old) == 1 else "s", ", ".join("#%d" % d["id"] for d in old))
        )
    if not pending.keys:
        return 0
    n = len(set(pending.keys))
    s = "" if n == 1 else "s"
    print(
        "NOT JUDGED: %d payee%s or kind%s of transaction have no answer from the model (%s). "
        "Nothing was stored for them: they count as unknown, and the next run with a model asks "
        "again." % (n, s, s, pending.why or "the replies were not valid")
    )
    if pending.limit:
        print("STOPPED asking: %s" % pending.limit)
        return 3
    return 4


def print_answer(r: dict[str, Any]) -> None:
    """The answer of corrections.propose / confirm / discard, for the terminal."""
    if r["status"] == "refused":
        print("refused, nothing stored: %s" % r["reason"])
    elif r["status"] == "which_one":
        print(r["question"])
        for c in r["candidates"]:
            print(
                "  %s: %s rows, in %s, out %s, last %s"
                % (c["choice"], c["rows"], c["total_in"], c["total_out"], c["last_date"])
            )
        print('Nothing was sent. Run it again with --choose "%s"' % r["candidates"][0]["choice"])
    elif r["status"] in ("proposed", "changed"):
        if r["status"] == "changed":
            print(
                "other corrections were stored since this preview: nothing was applied. This is "
                "how it looks now:"
            )
        print("proposal #%d (%s): %s" % (r["id"], r["kind"], r["summary"]))
        for c in r["preview"]["categories"]:
            print("  %s %s: %s -> %s" % (c["direction"], c["label"], c["before"], c["after"]))
        for g in (r["preview"]["view"] or {"groups": []})["groups"]:
            print(
                "  %s: %s%s"
                % (g["group"], g["value"], " (%s%%)" % g["share"] if "share" in g else "")
            )
        print("Store it with --confirm %d, or drop it with --discard %d" % (r["id"], r["id"]))
    else:
        print(r.get("summary") or "proposal #%d %s" % (r["id"], r["status"]))


def against_main(main_dir: str, run_dir: str) -> str:
    """The check's first run against the files the main store wrote for the same cut. The check
    starts from the month before and records the cut's decisions again, so the numbers of those
    records, and the calls listed, are not the main store's. They are left out, and it is said."""

    def read(d: str, name: str) -> str:
        with open(os.path.join(d, name), encoding="utf-8") as f:
            return f.read()

    def figures(d: str) -> list[object]:
        an = json.loads(read(d, "analysis.json"))
        rows = [[r["row"], r["label"], r["month"], r["cents"]] for r in an["rows"]]
        return [an["months"], an["categories"], rows]

    def word(same: bool) -> str:
        return "identical" if same else "DIFFERENT"

    pages = [read(d, "index.html") for d in (main_dir, run_dir)]
    log = "identical"
    if pages[0] != pages[1]:
        log = "differs only in record numbers, the call log and which rows no model has seen"
        tops = [re.sub(NEVER_ASKED, "", p.split(DECISION_LOG)[0]) for p in pages]
        if tops[0] != tops[1]:
            log = "DIFFERENT"
    return "ledger.json %s, labels and totals %s, index.html %s" % (
        word(read(main_dir, "ledger.json") == read(run_dir, "ledger.json")),
        word(figures(main_dir) == figures(run_dir)),
        log,
    )


def warm_check(
    args: argparse.Namespace,
    export: str,
    out_root: str,
    user: str,
    main_conn: sqlite3.Connection,
    main_base: str,
    client: Client | None = None,
) -> int:
    k = args.cut
    p = prev_cut(k)
    cuts = cuts_for(main_base)
    have = {r[0] for r in main_conn.execute("SELECT DISTINCT cut FROM sync_log")}
    if (
        p >= cuts[0] and p not in have
    ):  # bootstrap: build the state of k-1 incrementally in the main store
        for c in [c for c in cuts if c <= p and c not in have]:
            print_rec(
                run_cut(
                    main_conn,
                    main_base,
                    user,
                    c,
                    out_root,
                    "bootstrap",
                    os.path.join(out_root, "ledger.jsonl"),
                    client,
                )[0]
            )
    pending = jd.Pending()
    wdir = os.path.join(out_root, "warm-check", "cut-%s" % k)
    os.makedirs(wdir, exist_ok=True)
    spath = os.path.join(wdir, "store.sqlite")
    if os.path.exists(spath):
        os.remove(spath)  # scratch copy, rebuilt from the main store each check
    conn = open_store(spath)
    dec.init(conn)
    dec.init(main_conn)
    for table, cond in STATE.items():
        for row in main_conn.execute("SELECT * FROM %s WHERE %s ORDER BY id" % (table, cond), (k,)):  # noqa: S608 - names from STATE
            conn.execute("INSERT INTO %s VALUES (%s)" % (table, ",".join("?" * len(row))), row)  # noqa: S608 - names from STATE
    conn.commit()
    srv, base = start(Transmitter(export))
    try:
        jl = os.path.join(wdir, "ledger.jsonl")
        n0 = conn.execute("SELECT COUNT(*) FROM raw_responses").fetchone()[0]
        r1, l1, h1 = run_cut(
            conn, base, user, k, os.path.join(wdir, "run-1"), "warm-1", jl, client, pending
        )
        n1 = conn.execute("SELECT COUNT(*) FROM raw_responses").fetchone()[0]
        r2, l2, h2 = run_cut(
            conn, base, user, k, os.path.join(wdir, "run-2"), "warm-2", jl, client, pending
        )
        n2 = conn.execute("SELECT COUNT(*) FROM raw_responses").fetchone()[0]
    finally:
        srv.shutdown()
        srv.server_close()
        conn.close()
    print_rec(r1)
    print_rec(r2)
    same_l, same_h = l1 == l2, h1 == h2
    same_a = r1["analysis_sha256"] == r2["analysis_sha256"]
    c1, c2 = (sum(r["model_calls"].values()) for r in (r1, r2))
    main_dir = os.path.join(out_root, "cut-%s" % k)
    vs_main = "n/a (no all-cuts output for this cut)"
    if os.path.exists(os.path.join(main_dir, "ledger.json")):
        vs_main = against_main(main_dir, os.path.join(wdir, "run-1", "cut-%s" % k))
    print("warm check cut %s from state of %s" % (k, p))
    print(
        "  raw rows: state %d, after run-1 %d (+%d), after run-2 %d (+%d)"
        % (n0, n1, n1 - n0, n2, n2 - n1)
    )
    print(
        "  ledger.json run-1 vs run-2: %s (sha256 %s)"
        % ("identical" if same_l else "DIFFERENT", r1["ledger_sha256"][:16])
    )
    print(
        "  index.html  run-1 vs run-2: %s (sha256 %s)"
        % ("identical" if same_h else "DIFFERENT", r1["html_sha256"][:16])
    )
    print("  analysis.json run-1 vs run-2: %s" % ("identical" if same_a else "DIFFERENT"))
    print("  run-1 vs main all-cuts output: %s" % vs_main)
    print("  model calls: %d (run-1 %d, run-2 %d)" % (c1 + c2, c1, c2))
    ok = same_l and same_h and same_a and c2 == 0
    model = args.model.split(":")[
        0
    ]  # one result per model (none, fake, claude); a check never overwrites another's
    with open(os.path.join(wdir, "result-%s.json" % model), "w", encoding="utf-8") as f:
        json.dump(
            {
                "cut": k,
                "pass": ok,
                "identical": same_l and same_h and same_a,
                "calls_run_1": c1,
                "calls_run_2": c2,
                "calls_counted_by": "client" if client else "none (model off)",
                "model": model,
            },
            f,
            sort_keys=True,
        )
    print("WARM CHECK %s" % ("PASS" if ok else "FAIL"))
    return print_gaps(pending, []) or (0 if ok else 1)


def cold_check(
    args: argparse.Namespace, export: str, out_root: str, user: str, client: Client | None
) -> int:
    """Cut k twice, each from an empty store. Measures the label variation that stored decisions
    protect against."""
    k = args.cut
    wdir = os.path.join(out_root, "cold-check", "cut-%s" % k)
    shutil.rmtree(wdir, ignore_errors=True)
    labels, recs = [], []
    pending = jd.Pending()
    for n in ("run-1", "run-2"):
        d = os.path.join(wdir, n)
        os.makedirs(d)
        conn = open_store(os.path.join(d, "store.sqlite"))
        srv, base = start(Transmitter(export))
        try:
            recs.append(
                run_cut(
                    conn,
                    base,
                    user,
                    k,
                    d,
                    "cold-" + n,
                    os.path.join(wdir, "ledger.jsonl"),
                    client,
                    pending,
                )[0]
            )
            if pending.keys:
                print("COLD CHECK NOT DONE: no result is written")
                return print_gaps(pending, [])
            with open(os.path.join(d, "cut-%s" % k, "analysis.json"), encoding="utf-8") as f:
                rows = json.load(f)["rows"]
            by_model = {
                r[0] for r in conn.execute("SELECT key FROM decisions WHERE llm_call IS NOT NULL")
            }
            labels.append(
                {
                    r["row"]: (
                        r["key"],
                        r.get("likely") or r["label"],
                        r["cents"],
                        r["key"] in by_model,
                    )
                    for r in rows
                }
            )
        finally:
            srv.shutdown()
            srv.server_close()
            conn.close()
        print_rec(recs[-1])
    a, b = labels
    diff = [r for r in a if a[r][1] != b[r][1]]
    keys = {v[0] for v in a.values()}
    mkeys = {v[0] for v in a.values() if v[3]}
    res = {
        "cut": k,
        "model": args.model,
        "rows": len(a),
        "rows_differing": len(diff),
        "value_share_differing": round(
            sum(a[r][2] for r in diff) / max(1, sum(v[2] for v in a.values())), 4
        ),
        "keys": len(keys),
        "keys_differing": len({a[r][0] for r in diff}),
        "keys_decided_by_model": len(mkeys),
        "label_pairs": sorted({"%s / %s" % (a[r][1], b[r][1]) for r in diff}),
        "calls": [sum(r["model_calls"].values()) for r in recs],
        "cost_usd": [r["cost_usd"] for r in recs],
    }
    with open(os.path.join(wdir, "result.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, sort_keys=True, indent=1)
    print(
        "COLD CHECK rows %d, differing %d; keys %d (model %d), differing %d"
        % (
            res["rows"],
            res["rows_differing"],
            res["keys"],
            res["keys_decided_by_model"],
            res["keys_differing"],
        )
    )
    return 0


def metrics_if_any(out_root: str) -> int:
    if os.path.exists(os.path.join(out_root, "ledger.jsonl")):
        metrics.write(out_root)
    return 0


def check_order(conn: sqlite3.Connection, cut: str) -> None:
    """Cuts run forward in time. Re-running a cut already done is fine; a never-run cut in the past
    is not."""
    done = {r[0] for r in conn.execute("SELECT DISTINCT cut FROM sync_log")}
    if done and cut < max(done) and cut not in done:
        raise SystemExit(
            "cut %s is before the store's latest cut %s and was never run" % (cut, max(done))
        )


def working(folders: paths.Folders, n: int) -> str:
    """The store normal runs use. It is made from the main one, so that one never changes."""
    path, main = folders.work(n), folders.main(n)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if os.path.exists(main) and not os.path.exists(path):
        shutil.copyfile(main, path + ".tmp")
        os.replace(path + ".tmp", path)
    return path


def main(
    argv: list[str] | None = None, client: Client | None = None, store: str | None = None
) -> int:
    """client: use this one instead of the one --model names. store: run on this file instead of the
    working one. rebuild.py uses both, to count and limit calls and to change the main stores."""
    ap = argparse.ArgumentParser(
        description="Mock transmitter -> raw store -> ledger -> decisions -> analysis"
    )
    ap.add_argument("--user", type=int, required=True)
    ap.add_argument("--cut")
    ap.add_argument("--all-cuts", action="store_true")
    ap.add_argument("--warm-check", action="store_true")
    ap.add_argument("--data-root", default=paths.DATA)
    ap.add_argument(
        "--export-dir", help="override the export directory (tests use synthetic fixtures)"
    )
    paths.add_options(ap)
    ap.add_argument(
        "--model",
        default="none",
        help="none (default, never spends), claude, or fake:<fixture.json>",
    )
    ap.add_argument("--cold-check", action="store_true")
    ap.add_argument("--trace", action="store_true")
    ap.add_argument(
        "--no-demo",
        action="store_true",
        help="with --trace: leave out demonstration corrections, as the report does (an in-memory "
        "copy)",
    )
    ap.add_argument(
        "--report",
        action="store_true",
        help="write outputs/u<N>/report/analysis.md and .html for --cut",
    )
    ap.add_argument("--correct", choices=("reclassify", "spread", "cancel", "track"))
    ap.add_argument("--month")
    ap.add_argument("--label")
    ap.add_argument("--payee")
    ap.add_argument("--key")
    ap.add_argument("--tx", action="append")
    ap.add_argument("--mcc")
    ap.add_argument("--type", dest="tx_type")
    ap.add_argument("--direction", choices=("in", "out"))
    ap.add_argument("--min-amount")
    ap.add_argument("--max-amount")
    ap.add_argument("--months", type=int)
    ap.add_argument("--start")
    ap.add_argument("--theme")
    ap.add_argument("--words")
    ap.add_argument("--text", help="the person's own words, stored with the correction")
    ap.add_argument(
        "--correct-text",
        help="a correction or a new view in plain language, names allowed (resolved "
        "locally): the model proposes one typed operation",
    )
    ap.add_argument(
        "--choose",
        action="append",
        help='with --correct-text: the answer to "which one?", e.g. "Person A"',
    )
    ap.add_argument("--discard", type=int, help="drop proposal <id>; nothing is applied")
    ap.add_argument("--view", type=int, help="with --trace: the correction id of a view")
    ap.add_argument(
        "--confirm", type=int, help="store proposal <id> from --correct-text as a typed correction"
    )
    args = ap.parse_args(argv)
    if args.model != "none" and args.model != "claude" and not args.model.startswith("fake:"):
        ap.error("--model is none, claude or fake:<fixture>")
    if args.trace and not (args.label or args.tx or args.view):
        ap.error("--trace needs --label, --tx or --view")
    if not (
        args.cut or args.all_cuts or args.trace or args.correct_text or args.confirm or args.discard
    ):
        ap.error("give --cut DATE or --all-cuts")
    if (args.warm_check or args.cold_check or args.correct or args.report) and not args.cut:
        ap.error("--warm-check, --cold-check, --correct and --report need --cut")
    if args.cut:
        args.cut = parse_day(args.cut).isoformat()
    user = "U%d" % args.user
    export = args.export_dir or find_export(args.data_root, args.user)
    # memory only: never stored, served or sent
    pv.load_holder(os.path.join(export, "customer_data.json"))
    oneoff.load_taken(export)
    folders = paths.chosen(args)
    out_root = folders.output(args.user)
    os.makedirs(out_root, exist_ok=True)
    conn = open_store(store or working(folders, args.user))
    dec.init(conn)
    if client:
        pass
    elif args.model == "claude":
        client = ClaudeCodeClient(folders.budget)
    elif args.model != "none":
        client = FakeClient(args.model[5:])
    if args.correct_text or args.confirm or args.discard:
        try:
            if args.confirm:
                r = corrections.confirm(conn, args.confirm)
            elif args.discard:
                r = corrections.discard(conn, args.discard)
            else:
                cut = args.cut or conn.execute("SELECT MAX(cut) FROM raw_responses").fetchone()[0]
                r = corrections.propose(conn, cut, args.correct_text, client, args.choose or ())
            print_answer(r)
            return 2 if r["status"] == "refused" else 0
        finally:
            conn.close()
    if args.correct:
        try:
            print(corrections.correct(conn, args))
            return 0
        except corrections.CorrectionError as e:
            print("not stored: %s" % e)
            return 2
        finally:
            conn.close()
    if args.trace:
        cut = args.cut or conn.execute("SELECT MAX(cut) FROM sync_log").fetchone()[0]
        if args.no_demo:
            main_conn, conn = conn, report.without(conn, report.demo_ids(conn))
            main_conn.close()
        led = build(conn, cut)
        rows = jd.resolve(conn, cut, None)
        for line in trace(
            conn,
            rows,
            analyse(conn, rows, led),
            args.label,
            args.month,
            (args.tx or [None])[0],
            view=args.view,
        ):
            print(line)
        conn.close()
        return 0
    if args.report:
        try:
            timed = Recorder(client.records if client else ())
            with timed.stage("report"):
                line = report.write(conn, user, args.user, args.cut, out_root, client)
            with open(
                os.path.join(out_root, "telemetry.jsonl"), "a", encoding="utf-8"
            ) as f:  # ledger.jsonl holds cuts only
                f.write(
                    json.dumps(dict(timed.run(), user=user, cut=args.cut), sort_keys=True) + "\n"
                )
            print(line)
            return 0
        except BudgetExceeded as e:
            print("STOPPED: %s" % e)
            return 3
        finally:
            conn.close()
    if args.cold_check:
        conn.close()
        try:
            return cold_check(args, export, out_root, user, client) or metrics_if_any(out_root)
        except BudgetExceeded as e:
            print("STOPPED: %s" % e)
            return 3
    counters = folders.mock(args.user)
    os.makedirs(os.path.dirname(counters), exist_ok=True)
    srv, base = start(Transmitter(export, counters_path=counters))
    try:
        if args.warm_check:
            rc = warm_check(args, export, out_root, user, conn, base, client)
            metrics_if_any(out_root)
            return rc
        cuts = cuts_for(base) if args.all_cuts else [args.cut]
        pending = jd.Pending()
        for c in cuts:
            check_order(conn, c)
            if pending.why and client and client.gives_up:
                client = None  # it does not answer: the later months go on without it
            print_rec(
                run_cut(
                    conn,
                    base,
                    user,
                    c,
                    out_root,
                    "all-cuts" if args.all_cuts else "cut",
                    os.path.join(out_root, "ledger.jsonl"),
                    client,
                    pending,
                )[0]
            )
        metrics_if_any(out_root)
        return print_gaps(pending, jd.invalid_decisions(conn, cuts[-1]))
    except BudgetExceeded as e:
        conn.commit()
        print("STOPPED: %s" % e)
        return 3
    finally:
        srv.shutdown()
        srv.server_close()
        conn.close()


if __name__ == "__main__":
    sys.exit(main())
