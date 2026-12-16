# Working notes

How this was built, in the order it happened: research, build notes, reviews, and every path taken or rejected. They were written while working and are kept as written, so most describe the state on their date. For how it works now, read [the documents one level up](../README.md).

## Paths in these notes

The files moved on 2026-12-16. Commands in older notes are as they were run then.

| In the notes | Now |
|---|---|
| `python3 prototype/run.py` | `python3 -m cashflow` |
| `python3 prototype/ui.py` | `python3 -m cashflow.web.server` |
| `python3 prototype/rebuild.py`, `engines.py` | `python3 -m cashflow.rebuild`, `python3 -m cashflow.engines.compare` |
| `prototype/sync.py`, `ledger.py`, `ofb_mock/` | `cashflow/ingest/` |
| `prototype/judgment.py`, `decisions.py`, `corrections.py`, `names.py`, `privacy.py`, `reworded.py` | `cashflow/decide/` |
| `prototype/analysis.py`, `report.py`, `metrics.py`, `views.py`, `oneoff.py` | `cashflow/analyse/` |
| `prototype/engines.py`, `sandbox.py`, `live.py`, `engine_results.json` | `cashflow/engines/` |
| `prototype/chat.py`, `questions.py` and the other modules of the conversation | `cashflow/chat/` |
| `prototype/ui_data.py`, `explore.py`, `texts.py`, the pages | `cashflow/web/` |
| `prototype/tests/` | `tests/`, under [other names](test-names.md) |
| `python3 benchmark/<name>.py` | `python3 -m benchmark.<name>` |
| `docs/build/`, `research/`, `verification/`, `process/`, `spikes/` | `docs/worklog/` |
| `runs/u<N>/store.sqlite` | `storage/main/u<N>.sqlite`, committed; normal runs use `storage/work/` |
| `runs/ui/` | `storage/page/` |
| `runs/model_budget.json` | `storage/model_budget.json` |
| the rest of `runs/` | `outputs/`, not committed |

## Research before building, and the process
- `01-brainstorm-state.md`: frozen copy of the whiteboard brainstorm (unreviewed), with corrections flagged
- `02-prior-art.md`: systems and papers for the same problem, with a seed bibliography (unreviewed)
- `03-data-reality.md`: what the real exports do to our assumptions (preliminary, to be reproduced)
- `04-method-evidence.md`: why the review process is built this way (unreviewed)
- `video-log.md`: paths taken and rejected, the video's backbone
- `open-questions.md`: questions with proposed answers
- `process/review-protocol.md`: the loop every command runs
- `process/scripts/privacy_gate.py`: must pass before anything goes to an external model
- `process/scripts/check_citations.py`: checks that cited URLs resolve
- `process/allowlist.txt`: names and terms the privacy gate lets through

## Research (`research/`, scripts in `research/scripts/`)
- `research/2026-12-11-q008-count-once.md`: Q-008, counting bill payments, exchanges and loan payments once (bill payment = one `bill.payments[]` entry; card `PAGAMENTO` is a purchase; CC ∪ BT by ID; FX once per operation). Status in the doc
- `research/2026-12-11-q016-sync-model.md`: Q-016, how Open Finance receivers sync and keep data (incremental sync into an own store; monthly call caps; no data webhooks found). Status in the doc

## Build (`build/`)
- `build/2026-12-11-increment-1-skeleton.md`: walking skeleton on U1 (mock OFB server → raw store → count-once ledger → HTML), warm determinism. Status in the doc
- `build/2026-12-14-increment-2-judgment.md`: U2 and U3 run, cross-id CC/BT dedupe, judgment layer (rules → Haiku → Sonnet, append-only decisions), corrections, privacy allowlist; warm/cold determinism, flips, cost vs change, restatements. Status: reviewed
- `build/2026-12-14-increment-3-analyses.md`: D2 report (`--report`): numbers from code with trace ids, cached prose checked against the numbers, masked analyses in `../../analyses/`; privacy gate and customer_data scan. Status: reviewed-with-unresolved
- `build/2026-12-15-increment-4-corrections.md`: corrections in plain language that accept names, and custom views in a fixed language; what is sent, the real requests, limits. Status: draft
- `build/2026-12-15-increment-4-ui.md`: the local page (then `prototype/ui.py`): seven views, traces, answers, plain-language requests and custom views that hold in later months. Status: draft
- `build/2026-12-15-increment-5-engines.md`: the brief's three directions, rules only and ours on the same rows: cost, stability, sums, and five requests over three months. Ours loses to code written by the model on requests. Status: draft
- `build/2026-12-15-increment-6-benchmark.md`: the benchmark run: the protocol written before it, the log, and an adapter fault that was corrected. Status: draft
- `build/2026-12-15-telemetry-wiring.md`: timing and token records: the migration of old stores, the call sites, and what the page does when a copy fails. Status: draft
- `build/2026-12-15-increment-7-pages.md`: three pages: an opening chat, the product at `/app`, and the engines compared at `/explore` with every figure checked against the files. The benchmark's results are in `../../benchmark/results/`, and one small live test can be run. Status: draft
- `build/2026-12-15-increment-9-language.md`: a PT | EN selector on the three pages; one file of sentences per language, the same figures in both; the conversation answers in the language of the question. Status: draft
- `build/2026-12-15-increment-10-chat.md`: three bugs the benchmark found; day ranges, asking back, a view of the answer before, and what the chat can do. Status: draft
- `build/package-move-plan.md`: the move of the code into `cashflow/`, the folders `storage/` and `outputs/`, and what is committed. Status: carried out

## Verification (`verification/`)
- `verification/2026-12-15-submission.md`: the final submission, PASS WITH ISSUES pending fixes (6 majors; 5 fixed and not yet confirmed, the video still to be recorded)
- `verification/2026-12-09-process.md`: the process itself, PASS WITH ISSUES (8 majors: no build or measurement step, exit rules, privacy rule and gate)
