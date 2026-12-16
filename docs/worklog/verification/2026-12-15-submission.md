# Verification: the final submission
- Phase: verification
- Date: 2026-12-15
- Verdict: **PASS WITH ISSUES**, pending fixes. 0 blockers, 6 majors. Five majors were fixed the same day and no reviewer has confirmed them yet. The sixth, the video, waits for the owner.
- Scope: the README, the video script, the three analyses, the prototype and its tests, and the docs they cite, at commit f9b49f3.
- Depends on: `../00-case-brief.md`, `../decisions.md`, `../build/2026-12-14-increment-2-judgment.md`, `../build/2026-12-14-increment-3-analyses.md`
- Agents and rounds: `oh-my-claudecode:verifier` and `oh-my-claudecode:critic`, one round. The verifier said `EXIT: yes`, the critic `EXIT: no`. This page was written by the executor that made the fixes, from their two reports; it does not approve them.

## Answer
The system runs from a fresh clone, every free command in the README works, and the three reports regenerate byte for byte with 0 model calls [inference: verifier run, 2026-12-15]. The problems were in what the numbers were said to mean. The README gave 28.2% unknown for U2, but 96.5% of U2's money has no explanation once moves between the person's own accounts are left out [data: docs/research/scripts/final_review_checks.py]. The "new transactions" figure and the cold-check sentence also misled. One code bug counted an instalment plan twice at two earlier cuts; the committed analyses were not affected. The video is still missing (D3).

## Findings
"Fixed" means changed and tested by the executor. The next step for each fixed item is the same: `/decade-verify submission`, so that a reviewer confirms it.

### Critic: 13 findings
| # | Severity | Finding | Evidence | Owner phase | Status |
|---|---|---|---|---|---|
| 1 | major | "28.2% unknown" understates how little U2's analysis explains. Leaving out internal moves, unknown plus people with no stated purpose is 21.7% (U1), 96.5% (U2) and 86.4% (U3). | [data: docs/research/scripts/final_review_checks.py] | build | Fixed: report, README, video script |
| 2 | major | The unknown value sits in a few payees, and the report does not say which answer matters most. One payee holds 65.8% of U2's unknown value; answering it takes unknown from 28.2% to 9.7%. | [data: docs/research/scripts/final_review_checks.py] | build | Fixed: table of five answers with commands |
| 3 | major | "315 new transactions" (and 63, 343) counts bank records, with pending, mirrored and duplicate rows. Counted: 92, 35, 219. The totals had the same problem: 3,356, 1,781 and 3,218 are counted. | [data: docs/research/scripts/final_review_checks.py] | build | Fixed: README, video script |
| 4 | major | The cold-check sentence reads as a comparison with the report. It compares two cold runs with each other. Against the report's labels they differ on 10.9% and 4.5% of value (U1), 0.8% and 1.1% (U2), 1.5% and 1.2% (U3). | [data: docs/research/scripts/final_review_checks.py] | build | Fixed: reworded, comparison added |
| 5 | major | An instalment plan whose date moves each month is counted several times. U1 has one, counted twice at 2026-06-30 and 2026-07-31. | [data: docs/research/scripts/final_review_checks.py] | build | Fixed: instalments joined, tests added |
| 6 | major | The video does not exist, and the script has no reason for rejecting model-written code. | [doc: ../video-script.md] | owner (D3) | **Open**: the owner writes the [YOUR WORDS] spots, adds his reason to `video-log.md`, and records |
| 7 | minor | The demo re-ran a month that cost nothing the first time. | [data: runs/u1/metrics.json#cost_vs_change] | build | Fixed: script uses 2025-10-31 (2 calls, US$0.012) |
| 8 | minor | U1's largest category rests on one unstable decision: three transfers to one payee are 86% of transport, and one cold run put them under trips. | [data: docs/research/scripts/final_review_checks.py] | build | Fixed: used as the example behind 6.9% |
| 9 | minor | "Withheld names are the likely main cause" had no measurement. Such rows hold 62.6%, 76.6% and 75.4% of the unknown value. | [data: docs/research/scripts/final_review_checks.py] | build | Fixed: stated as an association |
| 10 | minor | The join of a loan instalment to its loan had no test. | [doc: ../../prototype/report.py] | build | Fixed: 3 tests |
| 11 | minor | The cold-check note named a cause that the code had not detected. | [doc: ../../prototype/report.py] | build | Fixed: counts only |
| 12 | minor | The purge script skipped a folder that is itself `u1`, and its text said two prompts instead of three. | [doc: ../research/scripts/purge_holder_prompts.py] | build | Fixed: dry run scans 6 stores, 0 rows |
| 13 | minor | The docs index had old statuses for increments 2 and 3. | [doc: ../README.md] | build | Fixed |

### Verifier: 6 problems
| # | Severity | Finding | Evidence | Owner phase | Status |
|---|---|---|---|---|---|
| V1 | medium | Loan-instalment and exchange rows trace to "raw response None", against the README's claim that every total reaches the original response. | [inference: verifier trace, 2026-12-15] | build | Fixed: the trace looks the response up; test added |
| V2 | low | U1's person transfers are 10.6% in the README and 10.5% in `metrics.json`. | [data: runs/u1/metrics.json#unknown_share] | build | Fixed: explained in the increment 2 doc (metrics include the demonstration corrections) |
| V3 | low | The increment 2 doc gave the call limit as 200; the code says 300. | [doc: ../../prototype/llm.py] | build | Fixed |
| V4 | low | With no `data/` folder, the run ends in a Python traceback. | [inference: verifier run, 2026-12-15] | build | Open, not scheduled |
| V5 | low | A `--payee` that matches nothing is stored, with "matches 0 rows". | [inference: verifier run, 2026-12-15] | build | Open, not scheduled |
| V6 | unverifiable | The steps that call Claude, and `--correct-text` with `--confirm`, could not be run: the review allowed no model calls. | [inference: review rules] | none | Stands; the only evidence is the recorded runs |

## Requirement coverage
As judged by the critic, before the fixes.

| ID | Status | Note |
|---|---|---|
| P1 | Met | Cost follows new payees |
| P2 | Met | Holds by design; a stored `unknown` is frozen too |
| P3 | Partly | Four kinds of correction. No undo, no split of one payment, no change to the report's structure; disclosed in the README |
| P4 | Met | Totals trace to the stored responses; the paragraph check covers digits only, and the README says so |
| R1 | Met | It runs and takes a position |
| R2 | Met | 13 monthly cuts per user |
| R3 | Partly | The policy is deliberate and visible, but the report did not say what to answer first. Finding 2 addresses this; not yet confirmed |
| R4 | Met | 8 of 8 example corrections held; a script chose them, and the README says so |
| R5 | Met | 13 monthly cuts per user |
| D1 | Met | With findings 1 and 3 fixed |
| D2 | Met | Three analyses; U2's explains little |
| D3 | **Missing** | Script only, until the owner records the video |
| D4 | Met | Clear, and open about the missing accuracy figure |

## The two hardest questions (critic)
1. **"For U2 you explain about 3% of the money that isn't an internal move. Is this an analysis?"** The README now gives the figure, and the report lists the five answers that would settle 94% of the unknown part. Transfers to people remain, and only the person can explain them.
2. **"You freeze the first answer. How do you know it is right, and what makes the system reconsider?"** There is still no accuracy figure. The README now says that only a correction or the same-holder rule changes a stored label, and that a stored `unknown` is never asked again.

## Unresolved
- No reviewer has confirmed the fixes; `/decade-verify submission` is the next command.
- The mixed-model panel that the protocol asks for on the final submission is not part of this review.
- The critic's open question, for the owner: should the share that moved to or from people lead the U2 and U3 summaries? The combined share is now in each summary, in the sentence written by code.
