# Plan: moving the code into `cashflow/`
- Phase: plan
- Date: 2026-12-15
- Status: accepted by Felipe on 2026-12-15; carried out from 2026-12-16 (see "Updated on 2026-12-16")
- Question / scope: Where does each file go under the approved layout, what breaks when it moves, in what order, and how is each step checked?
- Depends on: D-004, D-006, D-008; the approved layout (reorganization step of the owner's plan)
- Agents: executor (this doc and the move); review rounds: none

## Answer
Seventeen commits, moves apart from edits. No model question and no cache key contains a path, so nothing paid for is lost. Three things need care: the move must wait for the benchmark's paid runs, the running page must be stopped once, and the stored files must be found at their new places before the old ones go.

## Start only when
1. `build/increment-6-adapters` and `build/increment-7-chat-fixes` are merged, and no other branch edits `prototype/`. Git follows a renamed file, but not new imports.
2. The benchmark's paid runs are finished. `benchmark/run.py` (`frozen_code`) ties each one to the last commit that touched `prototype/` or `benchmark/`, and refuses to run with changes there. A move halfway would give one campaign two code versions.
3. The main stores are rebuilt and `analyses/` updated, so the move is compared with final reports.
4. Felipe agrees to stop the page on 8765. It holds open files in `runs/ui/`.

## New places
Files keep their names, so `git log --follow` works and the diff is only imports. Two exceptions are marked.

| Today | New place |
|---|---|
| `prototype/run.py` | `cashflow/cli.py` (renamed) |
| `prototype/rebuild.py`, `llm.py`, `telemetry.py`, `util.py` | `cashflow/` |
| new | `cashflow/__init__.py`, `__main__.py`, and an `__init__.py` in each folder |
| `paths.py` | `cashflow/` |
| `sync.py`, `ledger.py`, `ofb_mock/` | `cashflow/ingest/` |
| `judgment.py`, `decisions.py`, `corrections.py`, `names.py`, `privacy.py`, `reworded.py` | `cashflow/decide/` |
| `analysis.py`, `views.py`, `metrics.py`, `report.py`, `oneoff.py` | `cashflow/analyse/` |
| `engines.py`, `sandbox.py`, `live.py`, `engine_results.json`, `engine_first_prompt.json` | `cashflow/engines/` |
| `ui.py` | `cashflow/web/server.py` (renamed) |
| `chat.py`, `asking.py`, `helping.py`, `pointing.py`, `followup.py`, `intent.py`, `dates.py`, `wording.py`, `picture.py`, `questions.py` | `cashflow/chat/`: a folder of their own, because ten modules now read and answer what the person writes |
| `ui_data.py`, `explore.py`, `texts.py`, `texts/`, `home.html`, `ui.html`, `explore.html`, `page.css`, `page.js` | `cashflow/web/` |
| the `CREATE TABLE` text in six modules | `cashflow/schema.sql` |
| `prototype/tests/` | `tests/` (`tests/fixtures/` included) |
| `benchmark/`, `benchmark/results/` | stays; its own tests stay with it |
| `docs/build/`, `research/`, `verification/`, `process/`, `video-log.md`, `01` to `04-*.md`, `open-questions.md` | `docs/worklog/`, same names |
| `docs/video-script.md` | out of the repository (Felipe's decision) |
| `docs/00-case-brief.md`, `architecture.md`, `engines.md`, `evaluation.md`, `decisions.md`, `README.md` | stay in `docs/` |
| `spikes/` | `docs/worklog/spikes/` (proposal: the approved layout does not name it) |
| `analyses/`, `data/openfinance/` | stay |

### Files that are not in git
| Today | New place |
|---|---|
| `runs/u<N>/store.sqlite` | `storage/main/u<N>.sqlite`, committed; only `rebuild.py` changes it |
| the same, for normal runs | `storage/work/u<N>.sqlite`, ignored; copied from `storage/main/` when missing |
| `runs/ui/u<N>/` | `storage/page/u<N>/`: Felipe's answers, views and chat |
| `runs/model_budget.json` | `storage/model_budget.json`, with its `.lock` |
| `runs/u<N>/mock_counters.json` | `storage/mock/u<N>.json`: the mock bank's call counters are its state |
| the rest of `runs/u<N>/` (`cut-*`, `report`, `cold-check`, `warm-check`, `*.jsonl`, `metrics.json`) | `outputs/u<N>/` |
| `runs/corrections-check/`, `engines/`, `benchmark/`, `live/`, `research/` | `outputs/`, same names |
| `runs/u1-increment1/`, `runs/backup-*/` | the backup, outside the repository |

`.gitignore`: ignore `outputs/` and `storage/*`, then allow `!storage/main/` and, inside it, only `u1.sqlite` to `u3.sqlite`. `outputs/engines/` and `outputs/benchmark/` hold replies that were paid for. They are ignored by git but are not disposable, and the README should say so.

## Imports
- Every `import judgment as jd` becomes `from cashflow.decide import judgment as jd`. The short names stay, so function bodies do not change.
- All `sys.path.insert` lines go, with their `noqa: E402`: `run`, `engines`, `ui`, `ofb_mock/server`, the tests, the benchmark lines that point at `prototype/`, and the scripts under `docs/`.
- **No module may be loaded under two names.** `privacy.HOLDER`, the list of the holder's names, lives in the module. If one file imported `privacy` and another `cashflow.decide.privacy`, the list would be loaded in one and empty in the other, and names would go through unmasked. After the move, a test loads every module and fails if a bare name such as `privacy` is in `sys.modules`.
- **Commands:** `python3 prototype/run.py …` becomes `python3 -m cashflow …`; `rebuild`, `engines` and the page become `-m cashflow.rebuild`, `-m cashflow.engines.engines`, `-m cashflow.web.server`. They run from the repository root with nothing installed.
- **Import cycle:** `corrections` imports `chat`, which imports `ui_data`, which imports `corrections`. It works today and still works in packages with the form above, but it makes `decide` depend on `web`. Breaking it is a separate change, after the move.
- `pyproject.toml`: the ruff exclude list, per-file rules, mypy `files`, `exclude`, `mypy_path`, the module names in its overrides, pytest `testpaths`, and coverage `source` and `omit`. mypy must see packages, or the untyped-module list silently stops matching.
- Benchmark: `adapters/__init__.py` (path and imports), `authoring/check_key.py`, `authoring/ledger_route.py`, and the folder name in `run.py`'s `frozen_code`.

## Paths in code
One file, `cashflow/paths.py`, holds `ROOT`, `DATA`, `MAIN`, `PAGE`, `OUTPUTS`, `BUDGET`.
- `run.ROOT` is one folder above the code today and is imported by `engines`, `ui` and `rebuild`. `explore` computes its own.
- `--runs-root` names one folder for stores and outputs. It becomes `--storage` and `--outputs`. `--runs-root X` can stay as shorthand for `X/storage` and `X/outputs`, which keeps tests and the README's correction demo simple.
- `run_cut`, `warm_check`, `cold_check` and `report.compute` take `out_root` and look beside it. `report` finds `corrections-check` as a sibling folder: it needs the outputs path, not the storage path.
- `ui.App` lists people by folder name `u<N>`. It must list `storage/main/u<N>.sqlite`.
- The scripts under `docs/` find the repository root by counting folders. One more level (`docs/worklog/`) breaks that in the 13 research scripts that do it, `inc7_explore_check.mjs` and `privacy_gate.py`. The gate matters most. With a wrong root it finds no exports and stops, unless it is told to go on without data: then it would not know which values to block.
- Files opened beside the code (`ui`, `texts`, `engines.RESULTS`, `explore`) move with their modules and need no change.

## Old paths inside strings
| Where | What | Do |
|---|---|---|
| `report.py` 463, 975 | the trace command and the "Generated by" line | change; regenerate `analyses/` from the cache |
| `report.py` 783, 869, 872, 879 | evidence notes, `runs/u<N>/…` | change to `outputs/u<N>/…` |
| `analyses/u1` to `u3.md` | 254 uses of `prototype/`, 17 of `runs/` | come from the report, never edited by hand |
| `ui.py` 178, `ui.html` 300 | commands shown to the person | change |
| `engines.py` 911 | the command written into the results file | change the code only |
| `engine_results.json` `/about/command` | the command used on 2026-12-15 | leave: it is a record. `--collect` must not be run to update it, because U1's saved replies no longer match |
| Stored corrections, 8 rows (4, 3, 1) | `corrections.text` starts `demo:` and names `runs/corrections-check/…` | leave: the table is append-only. Only the `demo:` prefix is read |
| `inc7_first_prompt.py` | `git show <commit>:prototype/engines.py` | leave: it reads an old commit |
| `README.md`, `CLAUDE.md`, `.claude/commands/`, docstrings | 19 + 2 + 5 uses of `prototype/`, and `runs/` | change |
| The working notes | commands as they were run | leave; `docs/worklog/README.md` gets the table of old and new places |

### Cached answers
No path goes into any key, so every one is found again.

| Cache | Key | Path in it? |
|---|---|---|
| Paragraphs (`prose_cache`, 21 + 19 + 19 rows) | prompt version, system text, model, section, field definitions, numbers | no: searched every text constant; facts can only be labels, months and numbers |
| Decisions (422 + 276 + 548) | payee hash, type, direction | no |
| Engine replies (`*.call.json`) | file `<engine>/<cut>-<variant>`, then tier, system text and prompt | no: but the folder must move whole |
| Benchmark replies (`calls/*.json`) | model, system text and prompt | no: same condition |

## What gets committed
| | Files | Size | Compressed |
|---|---|---|---|
| `data/openfinance/` | 15 JSON | 11.99 MB | 0.78 MB |
| `storage/main/` as it is today, compacted | 3 | 19.89 MB (7.91 + 4.20 + 7.78) | 2.96 MB |
| `storage/main/` after one rebuild | 3 | about 22 MB | about 3.2 MB |

Today's stores are 20.00 MB, so compacting (`VACUUM INTO`) saves under 1%: the space is the bank's raw answers, not waste. Every table compared equal, row by row, and the integrity check passed. Measured on copies; measure again after the rebuild.

- Two small tool-state files and `.DS_Store` files sit inside `data/`. Delete them first and add the 15 files by name.
- `.gitignore` has both `data/` and `*.json`. Both need an exception. Add `.gitattributes` with `*.sqlite binary`.
- Export folder names contain `:`. Git cannot check them out on Windows. They stay as delivered; the README says Windows needs WSL.
- This replaces part of D-006 and D-008. Felipe records the new decision before the commit. It covers a private repository only: once pushed, the files stay in its history.

## Order of commits
Every commit leaves the tests passing, except 2 and 3, which only make sense with 4.

| # | Commit | Check besides the standard one |
|---|---|---|
| 0 | No commit: stop the page, back up `runs/` outside the repository, record the baseline below | the backup opens and its hashes match |
| 1 | `paths.py` inside `prototype/`; all modules use it, still with the old places | baseline identical, byte for byte |
| 2 | `git mv` code, tests and assets, nothing else | `git show --stat -M` lists 100% renames only |
| 3 | `git mv` `docs/` to `docs/worklog/`, and `spikes/` | same |
| 4 | Imports, `sys.path`, script roots, `pyproject.toml`, `.gitignore` exceptions for JSON, CI | same test count as before; the two-names test; baseline identical; `privacy_gate.py` still refuses a real value |
| 5 | Benchmark imports and `frozen_code` | `lock.py` passes; `perfect` scores full marks; a fake model's scores equal the baseline |
| 6 | Commands and paths in code strings, README, `CLAUDE.md`, `.claude/commands/` | search for `prototype/` finds only the rows marked "leave" |
| 7 | `--storage` and `--outputs`, the new defaults, `storage/work/` created from `storage/main/`, and `.gitignore` for the new folders | full run in an empty folder; a normal run leaves the hashes of `storage/main/` unchanged; then the files move (below) |
| 8 | `analyses/` regenerated with `--model none` | differs from before only in paths; 0 calls; no "template" paragraph that was not there |
| 9 | `schema.sql` | a new store's `sqlite_master` equals the old one; an old 13-column store still migrates |
| 10 | Decision recorded; `data/openfinance/` | hashes equal the owner's files |
| 11 | `storage/main/` | rows equal before compacting; hashes recorded |
| 12 to 15 | Split `ui_data.py` and `ui.html`, only at clear seams | baseline identical; browser check at 1280 and 390 px |
| 16 | The last `unittest` files to pytest, then `Env` removed | old and new tests fail on the same deliberate breaks |
| 17 | `docs/worklog/README.md` and links between documents | every relative link opens |

**Moving the files not in git (with commit 7):** copy to the new places, compare hashes, run every check, and start the page on the copy. The old `runs/` is renamed, not deleted, and stays until Felipe has seen his own answers and chat in the new place.

## Checks
**Standard, every commit:** `uv run pytest -n auto` on 3.9 and 3.13, `ruff check`, `ruff format --check`, `mypy`. Today that is 952 tests. A test that is not collected does not fail, so the count matters as much as the result.

**Baseline, taken at commit 0 on copies of the stores, with the model off:**
1. Every `ledger.json`, `analysis.json` and `index.html` for 39 months, and the three reports. Identical bytes; from commit 6 on, identical once old paths are replaced with new ones.
2. `rebuild.py --limit 0` says 0 calls needed.
3. `/api/page` for each person, the same JSON, from Felipe's page stores (a copy).
4. `node inc7_explore_check.mjs`: today 225 + 225 states, 5,250 figures and texts, 0 problems. It opens `prototype/` and `runs/` by name, so it changes in commits 4 and 7.

**At the end:** a fresh clone, one command, and all three pages open with the model off.

## To undo
Until commit 7, `git revert` is enough. After it, rename `runs/` back as well. Nothing is deleted before Felipe confirms.

## Inconsistencies
- The approved layout commits `storage/main/`, but running a month would write to it. Resolved with `storage/work/` (below). Each rebuild still adds about 210 to 330 raw rows per person, and each committed version about 3 MB to the history.
- A fresh clone has no `outputs/`. The reports there lose the cold-check and "held 3 cuts later" lines, which read `cold-check/` and `corrections-check/` (11 MB for U1 and 36 MB). The committed `analyses/` keep them.

## Settled on 2026-12-15
- Normal runs work on `storage/work/`, which git ignores and which is created from `storage/main/` when missing. The committed databases change only through `rebuild.py`.
- The export folders keep the names they were delivered with. Windows needs WSL to check them out.
- Typing and formatting do not wait for the move: they are done module by module, as each module stops changing on other branches. Files are split only at clear seams, during the move.
- `spikes/` is kept, in the working notes: rejected paths are a deliverable.

## Updated on 2026-12-16
What arrived since the plan was written, and what changed in it:
- Twelve new modules, the opening page and the saved benchmark results have a place in the table above. `cashflow/chat/` is new: the approved layout did not name it.
- The start conditions are met. The stores were rebuilt on a copy (4 calls, US$0.01; only U1 changed). The page on 8765 keeps running from the old checkout until Felipe agrees to switch.
- The standard check is now 3,582 tests, with ruff and mypy over all of `cashflow/`. `cashflow/live.py` starts itself in a second process: it must be started as a module, from the repository root.
- The page reads `storage/work/u<N>.sqlite` when a normal run made one, and `storage/main/u<N>.sqlite` otherwise.
- Files not in git move with `cashflow/migrate.py`: it copies, compares hashes, shows what it would do with `--dry-run`, and never deletes or overwrites.
- Commit 5 went into 4, because the benchmark's tests need the new imports. The video script left in a commit of its own.
- `Env` in `tests/test_judgment.py` stays as a plain class: six files build on it. It no longer uses unittest.
- The three committed stores were compacted with `VACUUM INTO`, and compared with the rebuilt ones table by table. SHA-256:
  - `u1.sqlite`: `f16e817e992c6172e3116f23592eab264643511d6e22e6c6a17ae66995f3428a`
  - `u2.sqlite`: `1cb37695fbb9f57b71a433fe6c94f99e6be5d4c354924d6a26ca65383fe744d1`
  - `u3.sqlite`: `15f0d0cb0a328a058f507e7d658b62f24b63d1cd5eed7d2f0c81040e13c7aa04`
- `CLAUDE.md` and `.claude/commands/` still name the old paths: they are Felipe's instructions, so he approves their change.
- Commits 12 to 15 (file splits) are left out: working code matters more two days before the deadline.
- After the review fixes, the three stores were made again with `python3 -m cashflow.rebuild` and compacted the same way. U3 gained one decision, which replaces an old "invalid model reply". SHA-256 now:
  - `u1.sqlite`: `90d501f698337ffeb555d8f725c693287cd6af481d344746571a7116024f6244`
  - `u2.sqlite`: `a55d48eb2e785543d29ccdbbd792004cc00a3902fbb8cdfd1a7022a9cb0810bb`
  - `u3.sqlite`: `49a3fa0a8266035393f9d696b968885663cebc3cde9087499e22c575a5c4bb09`

## Review log
None.
