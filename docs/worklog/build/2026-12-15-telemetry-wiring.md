# Telemetry: wiring and the `llm_calls` migration (2026-12-15)

**Status: applied** on `build/increment-8-integration`, except `engines.py`, which keeps its own `seconds` next to the new fields. What differs from the plan below:

- The migration is `decisions.migrate`, called by `decisions.init`. It takes the write lock and looks again before adding columns, in case another process is doing the same.
- `ui.py` also migrates its copy each time it opens it, and both copies before an undo carries calls over.
- `ui.py` now treats only a locked database as "a run is writing". Any other database error is shown on the page and printed, and the next load tries again.
- `ui_data.py` decides which calls are the person's own by the original 13 columns. The page opens the main store read-only, so it may lack the new ones; comparing every column would have copied all its calls a second time.
- A client that reports no times stores NULL.

Tests: `prototype/tests/test_migration.py`. The plan as written:

`prototype/telemetry.py` and `llm.py` are done: every reply of `Client.call` carries its times and token split, and `client.records` keeps one record per call. This page lists the changes for files that were being edited on other branches. Line numbers are from 2026-12-15; search for the quoted code.

## Rule

Times go to `runs/<user>/ledger.jsonl`, benchmark files and the new `llm_calls` columns only. Never to `ledger.json`, `analysis.json`, `index.html`, the report, `runs.jsonl` of the report, or `prose_cache`. `tests/test_telemetry.py` runs two cuts and a report on two different clocks and compares all of these.

## 1. Migration of `llm_calls`

In `decisions.py`. Leave `CREATE TABLE llm_calls` as it is: then new and old stores get the columns the same way, in the same order.

```python
LLM_CALL_COLUMNS = (("ms", "REAL"), ("claude_ms", "INTEGER"), ("api_ms", "INTEGER"), ("tokens_new", "INTEGER"),
                    ("tokens_cache_write", "INTEGER"), ("tokens_cache_read", "INTEGER"))


def init(conn):
    conn.executescript(SCHEMA)
    have = {r[1] for r in conn.execute("PRAGMA table_info(llm_calls)")}
    for name, kind in LLM_CALL_COLUMNS:
        if name not in have:
            conn.execute("ALTER TABLE llm_calls ADD COLUMN %s %s" % (name, kind))
```

All six are nullable. Calls made before the migration keep NULL: their times were never measured.

Tried on copies of the three main stores (with a scratch script, not kept in the repo): all rows of `llm_calls`, `decisions`, `corrections`, `pseudonyms` and `raw_responses` unchanged, triggers unchanged, UPDATE and DELETE still refused, a second `init` does nothing, same column order as a new store.

**The first command that opens a main store changes its file hash once**, even a `--report`. Compare hashes before it, then take a new baseline.

## 2. Order: migrate both stores before a copy

Some code copies `llm_calls` by position (`SELECT *`, then `INSERT ... VALUES (?,?,..)`). If only one side has the new columns, SQLite refuses: "table llm_calls has 13 columns but 19 values were supplied".

| Where | Do this |
|---|---|
| `run.py` `warm_check`, the loop over `STATE` | Nothing: it already calls `dec.init` on both stores first. Keep that order. |
| `ui.py`, where months run later are added (`new = report.without(src, ..)`) | Call `dec.init(ui)` and `dec.init(new)` before `ud.bring(ui, new)`. `src` is open read-only and can't be migrated; `new` is its in-memory copy and can. |
| `ui_data.py` `propose` (`SELECT * FROM llm_calls WHERE id>?`) | Call `dec.init(store)` before the in-memory copy `ws` is made. |
| `ui.py` `_save`, and the other `backup()` copies | Nothing: a backup takes the columns with it. |

**The `ui.py` row fails silently if missed.** Its `except sqlite3.OperationalError` means "a run is writing", so a column mismatch would be skipped on every page load and new months would never arrive. Add a test: an unmigrated UI copy and a migrated main store, and the reverse.

## 3. Where a call is stored

Add the six columns and `r["ms"], r["claude_ms"], r["api_ms"], r["tokens_new"], r["tokens_cache_write"], r["tokens_cache_read"]` to each `INSERT INTO llm_calls`:

- `judgment.py`, after `r = client.call(tier, SYSTEM, prompt)`
- `corrections.py`, in `propose`
- `questions.py` (chat branch), after `x = client.call("haiku", ..)`

`report.py` stores no call: leave `prose_cache` alone, its calls are in `client.records`. `views.py` names its columns, so the page does not change.

## 4. Stages

`run.py`, `run_cut`: create `rec_t = Recorder(client.records if client else ())` at the top, then

| Stage | Around | `stage.rows` |
|---|---|---|
| `sync` | `set_as_of`, `sync_cut` | `summary["raw_rows"]` |
| `ledger` | `build` | `led["counts"]["transactions_total"]` |
| `decisions` | `dec.init`, `jd.resolve` | `len(rows)` |
| `analysis` | `analyse`, `canonical(an)`, `render` | `len(rows)` |

Add `"telemetry": rec_t.run()` to the record appended to `ledger.jsonl`. It must not reach `led` or `an`. `metrics.py` picks fields by name, so `metrics.json` does not change.

`run.py`, the `--report` branch: `with recorder.stage("report")` around `report.write`, and append the run record to `ledger.jsonl`'s folder as `telemetry.jsonl`, not to the report's own `runs.jsonl`. `ledger.jsonl` holds cuts only; `metrics.write` reads every line as one.

`engines.py` (engines branch): the stored `seconds` can become `r["ms"]`. For a benchmark, use one `Recorder` per run and `summary(runs)`; pass `Rate(value, "YYYY-MM-DD")` only with a rate someone looked up. The test client that gives only `tokens_in` works as it is, with an unknown split.

## 5. Expected conflict in `llm.py`

The engines branch adds a `timeout=TIMEOUT_S` argument to `ClaudeCodeClient.__init__` and uses `self.timeout` in `subprocess.run`. This branch typed, formatted and extended the same lines. Take this branch's file, then add:

- `timeout: float = TIMEOUT_S` as the last argument of `__init__`, and `self.timeout = timeout`
- `timeout=self.timeout` in `subprocess.run`

## Limits

- A call that times out has a time but no cost or tokens from Claude Code: cost is stored as 0, as before, so the true cost may be higher.
- `claude_ms` and `api_ms` are the `duration_ms` and `duration_api_ms` fields of Claude Code's JSON reply, read from two saved replies. If a later version drops them, they become NULL.
