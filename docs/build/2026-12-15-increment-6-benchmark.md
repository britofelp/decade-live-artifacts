# Build increment 6: the benchmark run, and the rules it follows
- Phase: build
- Date: 2026-12-15
- Status: draft
- Question / scope: What does each of the five engines get right, wrong and leave open on 42 cases with locked answers, and what does it cost?
- Depends on: D-001, D-004, D-006, D-013; `benchmark/README.md`
- Agents: executor (adapters, runner, this doc); the cases, answers and scoring are another agent's, written before any engine ran; review rounds: none yet

## Run protocol
Written and committed before the first paid call. The commit that adds this section also freezes the engines, prompts, cases and scoring. Its hash is in the `code` field of every step and every result, and the runner refuses a paid run while anything in `prototype/` or `benchmark/` is uncommitted.

**Engines and models**

| Engine | Model | Runs of the invented users' months (13 cases, b) | Runs of everything else (29 cases, a and c) |
|---|---|---|---|
| `regenerate` | Haiku | 3 | 1 |
| `ai_code` | Haiku | 3 | 1 |
| `resolve_once` | Haiku, and Sonnet where Haiku is unsure | 3 | 1 |
| `ours` | Haiku, and Sonnet where Haiku is unsure | 3 | 1 |
| `rules_only` | none | 1 | 1 |
| `regenerate`, `ai_code` | Sonnet | 1 | 0 |

- The exact model ids are recorded with every step. `haiku` and `sonnet` are the names Claude Code takes.
- `ours` and `resolve_once` are run as they are today, with the known fault in the name lookup. A corrected version is run later on the affected cases, and both results are published.

**Order.** A round is one case in one run, for all engines at the same time. The next round starts when all have finished. So if a limit is reached, every engine has been asked the same cases. The case order was drawn once with a fixed seed (`campaign.py`), after two pilot cases: run 1 of all cases, then runs 2 and 3 of the invented months, then Sonnet. The pilot's results are part of run 1.

**Limits.** At most 480 calls and US$8.00 for the whole benchmark, inside the project's shared limit of 900 calls and US$12.00. If the pilot projects more than that, nothing else is run.

**Retry rule, the same for every engine.** A question whose reply is missing, timed out (15 minutes) or unusable is asked once more. There is no third try. Unusable means that code cannot read the reply or it breaks the engine's own format; nobody looks at whether it is right. The two AI engines are also told what was wrong with the first reply, as their prompts always did; the other two repeat the same question.

**Rules, the same for every engine.** All read the same rows from the same ledger, which follows the benchmark's written counting rules. The AI engines also get those rules in writing, word for word the same in both. For the other three the rules are in the code.

**What counts as failed.** A case run has failed if the engine has no usable answer after the retry, stops with an error, or gives an answer outside the contract. It stays failed. Its remaining steps are not run, and the number of checks it left unanswered is reported next to the engine's figures. Cases that open with the same steps share them, so one failed month can fail several cases.

**What is not a result.** A step stopped by a limit, or because the model could not be reached, is "not run" and may be run later.

**Nothing is run again because its result looks bad.** A case is run again only if the adapter, not the engine, was at fault. Then the adapter is fixed, only that engine's affected cases are run again, the old replies and results are kept, and it is listed below.

**Scoring** is plain code and starts after the runs. No model judges an answer.

## Run log
**Pilot, 2026-12-15.** Two cases, all engines, every case run finished: 26 calls, US$0.19. Calls were as estimated or one fewer. Cost per engine was 0.85 to 1.37 times the estimate. Projection for the whole design: 280 to 365 calls and US$4.80 to US$6.60, under the limits, so the full design was started.

**Change to the order, made before the full design was started.** One round at a time would take about four hours, since one `regenerate` call takes about a minute and a half. So up to six rounds now run at once, one per user (`docs/research/scripts/inc6_campaign_waves.py`). The drawn order, the phases, the limits and the frozen code stay the same, and all engines of a round still run together. The recorded seconds may be higher than on a quiet machine.

**First pass, 2026-12-15.** All 81 rounds finished in under an hour: 271 calls, US$2.09. No case run failed, no call timed out and nothing was retried for a bad result. Writing the run summary crashed twice in the Sonnet rounds, when two processes wrote it at once; the results had already been saved, and the last rounds were then run one at a time.

**Adapter fault found when the results were read: the sentence above the requests.** The adapter for both AI engines introduced the requests with "each valid from the day it was given". The engines read that as "leave earlier rows alone", and said so in their replies (one wrote, in Portuguese, that the change counts from 28 February). The people asking never said that, and our own engine was never told it. The sentence was ours, written for the adapter, and it cost the AI engines points. It now says "in the order given, all still in force", which sets no start date.

What was run again: all 15 cases with a request, for both AI engines, from the request onwards, whether the first result was right or wrong. Nothing else. The first replies and results are kept in `runs/benchmark-replaced/`, and both sets of results are in `docs/evaluation.md`. The other engines never saw the sentence.

**Seen and left as it is: no purchase date.** The rows the AI engines get show the day a card purchase was posted, not the day it was made. Cases c06 and c07 ask about the purchase date, so the AI engines could not answer them. Adding the date would change every prompt and so every result.

**Second pass of those cases, 2026-12-15.** 65 calls, US$0.48. All finished. `regenerate` went from 3 to 10 requests done out of 17, and `ai_code` from 6 to 12. For the whole benchmark: 336 calls and US$2.57, of the 480 and US$8.00 allowed.

**Results:** `docs/evaluation.md`. Still to come: `ours` and `resolve_once` on the request cases with the corrected name lookup, published next to these.

**The shared budget file.** Two writers at once could lose a count or crash on a half-written file; a test with six processes showed it, and the file is now locked while it changes. After every round the runner checked that the shared total had grown by at least its own calls. It had, every time. Other work used the same file during the runs, so this is a lower bound, not proof that nothing was lost.
