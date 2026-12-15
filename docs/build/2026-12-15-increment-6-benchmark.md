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
**Pilot, 2026-12-15.** Two cases, all engines, every case run finished: 26 calls, US$0.19. Calls were as estimated or one fewer. Cost per engine was 0.85 to 1.37 times the estimate. Projection for the whole design: 280 to 365 calls and US$4.80 to US$6.60, under the limits, so the rest was started.

**Change to the order, made before the rest was started.** One round at a time would take about four hours, since one `regenerate` call takes about a minute and a half. So up to six rounds now run at once, one per user (`docs/research/scripts/inc6_campaign_waves.py`). The drawn order, the phases, the limits and the frozen code stay the same, and all engines of a round still run together. The recorded seconds may be higher than on a quiet machine.
