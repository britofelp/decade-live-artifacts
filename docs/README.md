# Docs index

Read in this order: brief → decisions → open questions → latest doc per phase.

## Deliverables
- `../README.md`: what the system does, how to run it, what was measured, how it would be evaluated (D1, D4)
- `video-script.md`: script for the video, with timings and what to show (D3)
- `architecture.md`: how it works in ten minutes: the parts, what each run does, the database, tracing a figure, what Claude sees
- `engines.md`: five approaches from fixed rules to pure AI: what each is good and bad at, why ours, and what ours gives up

## Foundations
- `00-case-brief.md`: the case, condensed, with requirement IDs (P1–P4, R1–R5, D1–D4)
- `01-brainstorm-state.md`: frozen copy of the whiteboard brainstorm (unreviewed), with corrections flagged
- `02-prior-art.md`: systems and papers for the same problem, with a seed bibliography (unreviewed)
- `03-data-reality.md`: what the real exports do to our assumptions (preliminary, to be reproduced)
- `04-method-evidence.md`: why the review process is built this way (unreviewed)
- `video-log.md`: paths taken and rejected, the video's backbone
- `decisions.md`: the only place decisions live
- `open-questions.md`: questions with proposed answers
- `process/review-protocol.md`: the loop every command runs
- `process/scripts/privacy_gate.py`: must pass before anything goes to an external model
- `process/scripts/check_citations.py`: checks that cited URLs resolve
- `process/allowlist.txt`: names and terms the privacy gate lets through

## Research (`research/`, scripts in `research/scripts/`)
- `research/2026-12-11-q008-count-once.md`: Q-008, counting bill payments, exchanges and loan payments once (bill payment = one `bill.payments[]` entry; card `PAGAMENTO` is a purchase; CC ∪ BT by ID; FX once per operation). Status in the doc
- `research/2026-12-11-q016-sync-model.md`: Q-016, how Open Finance receivers sync and keep data (incremental sync into an own store; monthly call caps; no data webhooks found). Status in the doc

## Analysis (`analysis/`)
_none yet_

## Plans (`plans/`)
_none yet_

## Build (`build/`, code in `../prototype/`)
- `build/2026-12-11-increment-1-skeleton.md`: walking skeleton on U1 (mock OFB server → raw store → count-once ledger → HTML), warm determinism. Status in the doc
- `build/2026-12-14-increment-2-judgment.md`: U2 and U3 run, cross-id CC/BT dedupe, judgment layer (rules → Haiku → Sonnet, append-only decisions), corrections, privacy allowlist; warm/cold determinism, flips, cost vs change, restatements. Status: reviewed
- `build/2026-12-14-increment-3-analyses.md`: D2 report (`--report`): numbers from code with trace ids, cached prose checked against the numbers, masked analyses in `../analyses/`; privacy gate and customer_data scan. Status: reviewed-with-unresolved
- `build/2026-12-15-increment-4-corrections.md`: corrections in plain language that accept names, and custom views in a fixed language; what is sent, the real requests, limits. Status: draft
- `build/2026-12-15-increment-4-ui.md`: the local page (`cashflow/web/server.py`): seven views, traces, answers, plain-language requests and custom views that hold in later months. Status: draft
- `build/2026-12-15-increment-5-engines.md`: the brief's three directions, rules only and ours on the same rows: cost, stability, sums, and five requests over three months. Ours loses to code written by the model on requests. Status: draft
- `build/2026-12-15-increment-6-benchmark.md`: the benchmark run: the protocol written before it, the log, and an adapter fault that was corrected. Status: draft
- `evaluation.md`: five engines on 42 cases with locked answers. Ours loses on requests, and is level with `resolve_once` on categories. No overall score. Status: draft
- `../benchmark/README.md`: the same five engines against 42 cases whose answers were locked first; how to run it, what each engine cannot give, and what a real run costs
- `build/2026-12-15-telemetry-wiring.md`: timing and token records: the migration of old stores, the call sites, and what the page does when a copy fails. Status: draft
- `build/2026-12-15-increment-7-pages.md`: three pages: an opening chat, the product at `/app`, and the engines compared at `/explore` with every figure checked against the files. The benchmark's results are in `../benchmark/results/`, and one small live test can be run. Status: draft
- `build/2026-12-15-increment-9-language.md`: a PT | EN selector on the three pages; one file of sentences per language, the same figures in both; the conversation answers in the language of the question. Status: draft
- `build/2026-12-15-increment-10-chat.md`: three bugs the benchmark found; day ranges, asking back, a view of the answer before, and what the chat can do. Status: draft
- `build/package-move-plan.md`: the move of the code into `cashflow/`: new places, imports, old paths in strings and caches, sizes of what gets committed, order of commits and checks. Nothing moved yet. Status: draft

## Verification (`verification/`)
- `verification/2026-12-15-submission.md`: the final submission, PASS WITH ISSUES pending fixes (6 majors; 5 fixed and not yet confirmed, the video still to be recorded)
- `verification/2026-12-09-process.md`: the process itself, PASS WITH ISSUES (8 majors: no build or measurement step, exit rules, privacy rule and gate)
