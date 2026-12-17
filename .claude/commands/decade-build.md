---
description: Build phase (Execução + Teste) — executor builds one increment of the prototype with its measurement harness, test-engineer tests it, then critic + verifier review
argument-hint: <increment, e.g. "walking skeleton: ingest + monthly cuts + ledger for U1" or "R4 correction replay">
---

# /decade-build

Increment: **$ARGUMENTS**

If empty, ask with AskUserQuestion, offering the next unbuilt step of the latest plan in `docs/worklog/plans/` or, if there is none, the walking skeleton.

Follow `docs/worklog/process/review-protocol.md` end to end. What is specific to this phase:

## Precondition

- Builds on **accepted** decisions: D-002 (running prototype, 3 analyses), D-003 (monthly cuts), D-004 (Claude cascade), D-005 (measure cost), D-006 (data position), D-008 (outputs git-ignored, masked copies). List the ones the increment uses.
- **Don't wait for D-001** (core approach, proposed). Build the approach-independent parts first: ingest, monthly cuts, dedupe, ledger. Where the increment depends on the approach, follow the latest analysis doc and mark the code and the build doc `assumes D-001 (proposed)`; if Felipe changes it, the plan says what to rebuild.
- One increment per run, small enough to verify in one review. If the argument is bigger, split it and say so.

## Setup (first run only; record the commands in the build doc)

- Python venv in `.venv` (git-ignored), `pip install anthropic`. Scripts in the venv run without `-I` (it would drop the venv's site-packages); the privacy and citation scripts keep `-I`.
- `ANTHROPIC_API_KEY` from the environment only. The prototype checks it at start and fails with a clear message if missing; tests never need it.
- **Prices** for the ledger's dollar cost: one table in `cashflow/prices.py`, copied from Anthropic's pricing page with the date and a `[src: url]`, used for every run.

## Specialists

1. **Builder:** `oh-my-claudecode:executor` (`model: opus` for the core pipeline). Writes code in `cashflow/`, tests in `tests/`. Brief: the increment, the accepted decisions, the data traps in `docs/worklog/03-data-reality.md` that it touches, the measurement contract stage due (below), and the privacy rule. stdlib + `anthropic` only unless Felipe approves a dependency.
2. **Tester:** `oh-my-claudecode:test-engineer`, after the builder. Tests run **without network or API key**: a fake model client returns replies from `tests/fixtures/*.json`, which are **synthetic** (hand-written transactions and replies, never copied from `data/`), so they can be committed. One check per contract item due at this stage. Reports the exact command and output.
3. **Debugger:** `oh-my-claudecode:debugger`, only when a test or run fails and the cause isn't obvious.

## Measurement contract (fixes M2 in `docs/worklog/verification/2026-12-09-process.md`)

The brief grades these (P1, P2, R3, R4, D1, D4, D-005), so they're built **with** the pipeline, in stages tied to the `CLAUDE.md` milestones. An increment is reviewed against the stages due by its date; a later-stage item missing early is not a finding.

| Stage (due) | Item | Definition (mechanical) |
|---|---|---|
| Skeleton (12-12) | **Ledger** | One record per run in `outputs/`: user, cut, transactions total and new since the previous cut, model calls by tier, tokens in/out, dollar cost (from `prices.py`), wall time. |
| Skeleton (12-12) | **Warm determinism** (pass/fail) | Run cut *k* from the stored state of cut *k−1*, **persist its decisions**, then run cut *k* again from that persisted state. Both outputs must be **byte-identical**, and the second run must make **0 model calls**. Any diff or call fails. |
| 12-13 | **Cold determinism** (measured rate) | Run cut *k* twice from empty state. Report differing labels / total labels. A number for the README (D1), not pass/fail: it shows what the stored decisions protect against. |
| 12-13 | **Flip count** | A flip = same transaction id in cuts *k* and *k+1*, no correction applied in between, no new transaction sharing its decision key, and a different label. Count per cut pair. Target 0; each flip is listed. |
| 12-13 | **Cost vs change** | Table per run: new transactions, model calls, dollar cost, total history size. Shows (or refutes) D-005: cost tracks what changed, not history size. |
| 12-13 | **Unknown share** (R3) | Share of transactions and of value labelled `unknown` / low-confidence per run. |
| 12-14 | **Corrections hold** (R4, D4) | For each of the four R4 example corrections, pick the user whose data has a matching case (if none, a synthetic one, stated); apply it once at cut *k*; check it still holds at *k+1…k+3* and that no settled conclusion changed silently. |

## Data and keys

- Model calls go to Anthropic only (D-004, D-006). Send only the fields a decision needs, and log which fields were sent.
- Real runs read `data/` read-only and write to `outputs/` (git-ignored). Submitted analyses are masked copies: person names become "Person A", merchants keep their names (D-008).

## Review loop specifics

- **Claude-only** (critic + verifier, D-007).
- `oh-my-claudecode:verifier` re-runs the tests and one real run on one cut, compares the ledger and the warm-determinism result with what the build doc claims. A mismatch is a blocker.
- `oh-my-claudecode:critic` reviews the code against the brief IDs it claims (P1–P4, R1–R5), the data traps, and the contract items **due at this stage**; a missing due item is a major.

## Output

`docs/worklog/build/YYYY-MM-DD-<slug>.md` per the protocol template (Phase: build): what was built, the commands to set up, run and test it, the ledger numbers from the verifier's run, what is stubbed, and the next increment. Paths taken or rejected → `docs/worklog/video-log.md`. Update `docs/README.md`.
