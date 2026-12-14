"""CLI: sync one user's cut(s) from the in-process mock transmitter, rebuild the ledger, write outputs.

  python3 prototype/run.py --user 1 --cut 2026-01-31
  python3 prototype/run.py --user 1 --all-cuts              # monthly cuts across the export window (D-003)
  python3 prototype/run.py --user 1 --warm-check --cut 2026-02-28

Outputs (git-ignored, D-008):
  runs/u<N>/store.sqlite                raw landing store + sync_log + derived ledger tables
  runs/u<N>/mock_counters.json          the mock transmitter's monthly call counters (its own state)
  runs/u<N>/cut-<date>/ledger.json      canonical JSON (sorted keys); no timestamps
  runs/u<N>/cut-<date>/index.html       static view (views.py)
  runs/u<N>/cut-<date>/ledger_meta.json build time and wall time (the only timestamps)
  runs/u<N>/ledger.jsonl                one record per run: totals, new rows, model calls, tokens, cost, wall time
Warm check: copies the raw rows and sync log of cuts < k from the main store into
runs/u<N>/warm-check/cut-<k>/store.sqlite (a scratch copy, rebuilt each check), runs cut k twice on it
(run-1, run-2) against a fresh mock, and compares ledger.json and index.html byte-for-byte.
"""
import argparse
import datetime
import hashlib
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from ledger import build  # noqa: E402
from ofb_mock.server import Transmitter, start  # noqa: E402
from sync import http_get, open_store, sync_cut  # noqa: E402
from util import canonical, month_end, month_ends, parse_day  # noqa: E402
from views import render  # noqa: E402

ROOT = os.path.dirname(HERE)
COST_NOTE = "no model calls in increment 1; prices.py arrives with the first model call"


def find_export(data_root, n):
    """openfinance-<n>/connection_raw_snapshot/<type>/<uuid>/<uuid>/ (paths hold ':', walked with listdir)."""
    cur = os.path.join(data_root, "openfinance-%d" % n, "connection_raw_snapshot")
    for _ in range(3):
        subs = sorted(x for x in os.listdir(cur) if os.path.isdir(os.path.join(cur, x)))
        if len(subs) != 1:
            raise SystemExit("expected exactly one subdirectory under the user export")
        cur = os.path.join(cur, subs[0])
    return cur


def set_as_of(base, cut):
    st, body, _ = http_get_put(base + "/__mock/as-of?date=" + cut)
    if st != 200:
        raise SystemExit("mock refused the as-of date")


def http_get_put(url):
    import urllib.request
    req = urllib.request.Request(url, method="PUT")
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with opener.open(req, timeout=10) as r:
        return r.status, r.read(), dict(r.headers)


def run_cut(conn, base, user, cut, out_root, mode, jsonl_path):
    """Sync + rebuild + write outputs for one cut. Returns (record, ledger_bytes, html_bytes)."""
    t0 = time.perf_counter()
    set_as_of(base, cut)
    summary = sync_cut(conn, base, cut)
    led = build(conn, cut)
    led["user"] = user
    ledger_bytes = canonical(led)
    html_bytes = render(conn, user, cut, led).encode("utf-8")
    wall = round(time.perf_counter() - t0, 3)
    d = os.path.join(out_root, "cut-%s" % cut)
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, "ledger.json"), "wb") as f:
        f.write(ledger_bytes)
    with open(os.path.join(d, "index.html"), "wb") as f:
        f.write(html_bytes)
    caps = {}
    for ep, cap, used in conn.execute(
            "SELECT endpoint, MAX(cap), MAX(used_in_month) FROM sync_log WHERE sync_run=? GROUP BY endpoint"
            " ORDER BY endpoint", (summary["sync_run"],)):
        caps[ep] = {"cap": cap, "max_used_in_month": used}
    c = led["counts"]
    rec = {
        "user": user, "cut": cut, "mode": mode,
        "transactions_total": c["transactions_total"], "new_since_previous_cut": c["new_since_previous_cut"],
        "pending": c["pending"], "replaced": c["replaced_by_id"] + c["replaced_linked"], "matured": c["matured"],
        "mirrors": c["mirrors"], "totals": led["totals"],
        "restated_closed_months": led["restated_closed_months"], "fx_missing_brl": c["fx_missing_brl"],
        "bill_only_fx_check": c["bill_only_fx_check"], "suspected_card_duplicates": c["suspected_card_duplicates"],
        "model_calls": {"haiku": 0, "sonnet": 0, "opus": 0}, "tokens_in": 0, "tokens_out": 0, "cost_usd": 0.0, "cost_note": COST_NOTE,
        "wall_time_s": wall, "sync": summary, "calls_vs_caps": caps,
        "ledger_sha256": hashlib.sha256(ledger_bytes).hexdigest(),
        "html_sha256": hashlib.sha256(html_bytes).hexdigest(),
    }
    with open(os.path.join(d, "ledger_meta.json"), "w", encoding="utf-8") as f:
        json.dump({"built_at_utc": datetime.datetime.utcnow().replace(microsecond=0).isoformat() + "Z",
                   "wall_time_s": wall, "mode": mode, "sync": summary}, f, sort_keys=True, indent=1)
    with open(jsonl_path, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, sort_keys=True) + "\n")
    return rec, ledger_bytes, html_bytes


def cuts_for(base):
    st, body, _ = http_get(base + "/__mock/window")
    w = json.loads(body)
    return [d.isoformat() for d in month_ends(parse_day(w["first"]), parse_day(w["last"]))]


def prev_cut(cut):
    d = parse_day(cut)
    return month_end(d.replace(day=1) - datetime.timedelta(days=1)).isoformat()


def print_rec(r):
    print("cut %s  mode %-11s tx %5d  new %5d  pending %3d  replaced %3d  matured %3d  mirrors %s  calls %d (+%d pages)"
          "  model calls 0  cost $0.00  wall %.2fs"
          % (r["cut"], r["mode"], r["transactions_total"], r["new_since_previous_cut"], r["pending"], r["replaced"],
             r["matured"], json.dumps(r["mirrors"], sort_keys=True), r["sync"]["calls"], r["sync"]["pages"],
             r["wall_time_s"]))


def warm_check(args, export, out_root, user, main_conn, main_base):
    k = args.cut
    p = prev_cut(k)
    cuts = cuts_for(main_base)
    have = {r[0] for r in main_conn.execute("SELECT DISTINCT cut FROM sync_log")}
    if p >= cuts[0] and p not in have:  # bootstrap: build the state of k-1 incrementally in the main store
        for c in [c for c in cuts if c <= p and c not in have]:
            print_rec(run_cut(main_conn, main_base, user, c, out_root, "bootstrap", os.path.join(out_root, "ledger.jsonl"))[0])
    wdir = os.path.join(out_root, "warm-check", "cut-%s" % k)
    os.makedirs(wdir, exist_ok=True)
    spath = os.path.join(wdir, "store.sqlite")
    if os.path.exists(spath):
        os.remove(spath)  # scratch copy, rebuilt from the main store each check
    conn = open_store(spath)
    cols = "id, cut, sync_run, endpoint, resource, params, fetched_seq, http_status, sha256, body"
    for row in main_conn.execute("SELECT %s FROM raw_responses WHERE cut<? ORDER BY id" % cols, (k,)):
        conn.execute("INSERT INTO raw_responses (%s) VALUES (?,?,?,?,?,?,?,?,?,?)" % cols, row)
    lcols = "cut, sync_run, endpoint, resource, window_from, window_to, calls, pages, cap, used_in_month, status"
    for row in main_conn.execute("SELECT %s FROM sync_log WHERE cut<? ORDER BY id" % lcols, (k,)):
        conn.execute("INSERT INTO sync_log (%s) VALUES (?,?,?,?,?,?,?,?,?,?,?)" % lcols, row)
    conn.commit()
    srv, base = start(Transmitter(export))
    try:
        jl = os.path.join(wdir, "ledger.jsonl")
        n0 = conn.execute("SELECT COUNT(*) FROM raw_responses").fetchone()[0]
        r1, l1, h1 = run_cut(conn, base, user, k, os.path.join(wdir, "run-1"), "warm-1", jl)
        n1 = conn.execute("SELECT COUNT(*) FROM raw_responses").fetchone()[0]
        r2, l2, h2 = run_cut(conn, base, user, k, os.path.join(wdir, "run-2"), "warm-2", jl)
        n2 = conn.execute("SELECT COUNT(*) FROM raw_responses").fetchone()[0]
    finally:
        srv.shutdown()
        srv.server_close()
        conn.close()
    print_rec(r1)
    print_rec(r2)
    same_l, same_h = l1 == l2, h1 == h2
    calls = sum(sum(r["model_calls"].values()) for r in (r1, r2))
    main_dir = os.path.join(out_root, "cut-%s" % k)
    vs_main = "n/a (no all-cuts output for this cut)"
    if os.path.exists(os.path.join(main_dir, "ledger.json")):
        with open(os.path.join(main_dir, "ledger.json"), "rb") as f:
            ml = f.read()
        with open(os.path.join(main_dir, "index.html"), "rb") as f:
            mh = f.read()
        vs_main = "ledger.json %s, index.html %s" % ("identical" if ml == l1 else "DIFFERENT",
                                                     "identical" if mh == h1 else "DIFFERENT")
    print("warm check cut %s from state of %s" % (k, p))
    print("  raw rows: state %d, after run-1 %d (+%d), after run-2 %d (+%d)" % (n0, n1, n1 - n0, n2, n2 - n1))
    print("  ledger.json run-1 vs run-2: %s (sha256 %s)" % ("identical" if same_l else "DIFFERENT", r1["ledger_sha256"][:16]))
    print("  index.html  run-1 vs run-2: %s (sha256 %s)" % ("identical" if same_h else "DIFFERENT", r1["html_sha256"][:16]))
    print("  run-1 vs main all-cuts output: %s" % vs_main)
    print("  model calls: %d" % calls)
    ok = same_l and same_h and calls == 0
    print("WARM CHECK %s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description="Increment 1: mock transmitter -> raw store -> ledger -> HTML")
    ap.add_argument("--user", type=int, required=True)
    ap.add_argument("--cut")
    ap.add_argument("--all-cuts", action="store_true")
    ap.add_argument("--warm-check", action="store_true")
    ap.add_argument("--data-root", default=os.path.join(ROOT, "data", "openfinance"))
    ap.add_argument("--export-dir", help="override the export directory (tests use synthetic fixtures)")
    ap.add_argument("--runs-root", default=os.path.join(ROOT, "runs"))
    args = ap.parse_args(argv)
    if not (args.cut or args.all_cuts):
        ap.error("give --cut DATE or --all-cuts")
    if args.warm_check and not args.cut:
        ap.error("--warm-check needs --cut")
    if args.cut:
        args.cut = parse_day(args.cut).isoformat()
    user = "U%d" % args.user
    export = args.export_dir or find_export(args.data_root, args.user)
    out_root = os.path.join(args.runs_root, "u%d" % args.user)
    os.makedirs(out_root, exist_ok=True)
    conn = open_store(os.path.join(out_root, "store.sqlite"))
    srv, base = start(Transmitter(export, counters_path=os.path.join(out_root, "mock_counters.json")))
    try:
        if args.warm_check:
            return warm_check(args, export, out_root, user, conn, base)
        cuts = cuts_for(base) if args.all_cuts else [args.cut]
        for c in cuts:
            print_rec(run_cut(conn, base, user, c, out_root, "all-cuts" if args.all_cuts else "cut",
                              os.path.join(out_root, "ledger.jsonl"))[0])
        return 0
    finally:
        srv.shutdown()
        srv.server_close()
        conn.close()


if __name__ == "__main__":
    sys.exit(main())
