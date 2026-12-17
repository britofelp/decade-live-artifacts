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

**Results:** `docs/evaluation.md`. The second run of `ours` and `resolve_once` is at the end of this doc.

**The shared budget file.** Two writers at once could lose a count or crash on a half-written file; a test with six processes showed it, and the file is now locked while it changes. After every round the runner checked that the shared total had grown by at least its own calls. It had, every time. Other work used the same file during the runs, so this is a lower bound, not proof that nothing was lost.

## Why ours scored as it did on requests (first run)
Written before the second run, from the saved replies and stores of the first; no model was called. Functions are those of commit `440c83b`; `TEXT_SYSTEM` is the text that tells the model which operations exist.

| Request | Outcome | Cause | Where |
|---|---|---|---|
| a11, count one cashback as other income | refused, should be done | **Capability.** The model is shown payees with a number of rows, never amounts or dates, so it could not tell which of five entries was meant | `prototype/corrections.py`, `_propose` |
| a14, the mortgage goes to housing | done, lost in December | **Real bug** (below) | `prototype/judgment.py`, `decision_key` and `party_key` |
| c01, one payee to services | done, holds | – | |
| c02, one amount to one person is rent | done, holds | – | |
| c03, spread a yearly tax | refused, should be done | **Name lookup.** A lower-case word after a preposition ("in 12 parts") was taken for a name | `prototype/names.py`, `mentions` |
| c04, two transfers cancel out | done, holds | – | |
| c05, spending on the dog | done, lost in March and April | **Model misread it.** It set an end month nobody asked for | `prototype/corrections.py`, `view_params` and `_summary` |
| c06, weekends against weekdays | refused, should be done | **Capability.** A view groups by month, category, payee or type only | `prototype/corrections.py`, `view_params` |
| c07, 10 to 20 February | refused, should be done | **Capability.** A view's period is in whole months | `prototype/corrections.py`, `view_params` |
| c08, leave work spending out | refused, should be done | **Name lookup.** A verb with a capital at the start of a sentence was taken for a name | `prototype/names.py`, `mentions` |
| c09, share of salary at one payee | done, lost in April | **Capability.** A share can only be of all income, not of salary | `prototype/corrections.py`, `TEXT_SYSTEM`, `prototype/analysis.py`, `view` |
| c10 first, "that payment was wrong" | refused, should ask | **Capability.** Ours can ask only which payee is meant. It said what was unclear, but as a refusal | `prototype/corrections.py`, `TEXT_SYSTEM` and `_propose` |
| c10 second, "it was a house repair" | refused, should be done | **Name lookup** | `prototype/names.py`, `mentions` |
| c11 first, a payee is groceries | done | – | |
| c11 second, "on second thought" | refused, should be done | **Name lookup**, first word of the sentence | `prototype/names.py`, `mentions` |
| c12, how much is beer | refused, rightly | Right, for a thin reason: the model looked for rows with the word "beer" and found none. With such a row it would have shown a figure | `prototype/corrections.py`, `_preview` |
| c13, set a refund against its purchase | refused, should be done | **Capability.** No operation ties a refund to the month of its purchase | `prototype/corrections.py`, `TEXT_SYSTEM` |

Refusals that were wrong: 4 name lookup, 5 capability. None is a fault of a case or of the scoring. The nearest is the first request of c10, where a refusal that explains itself counts the same as a bare one.

### The four later checks that failed
"A correction holds in later months" is the product's main claim. **In none of the four was a stored correction lost, changed or overruled.** Twelve checks, eight held. The four come from three requests:

| Check | What happened | Verdict |
|---|---|---|
| c05 in March, c05 in April | The model stored the view with "to February". The code repeated it faithfully. March and April never appear | **Wrong from the start.** It looked right in February because February was the last month. The preview made it worse: it says "recalculated every month" and does not mention the end month (`corrections.py`, `_summary`). That sentence is untrue here, so it is also a **bug in our preview** |
| c09 in April | The share was of all income, which includes some yield, not of salary. April shows 14.8%; of salary it is 14.86% | **Wrong from the start, and hidden by rounding.** The earlier months passed because both shares round to the same figure. The title says "salary", and the preview does not say what it divided by |
| a14 in December | The bank worded the December payment differently ("instalment", with a contract number). These payments carry no counterparty id, so our code knows the payee only by the words of the description. The new words made a new payee, with the old category | **Real bug in our code: the correction did not reach a payment it should have.** `judgment.py`, `decision_key` makes the key from the words, and `party_key` matches corrections by it. `resolve_once` shares the code and lost the same check |

So the claim needs a limit. **A correction holds for as long as the bank names the payee the same way, or gives an id.** If the bank rewords a payment without an id, the correction stops reaching it, and nothing tells the person. Both bugs, and the one found in the second run, were fixed later (`921dea1`; see `build/2026-12-15-increment-10-chat.md`). Ranges of days and asking back were added after the measurement too. The benchmark has not been run again, so every result in this doc is of the version before.

## Second run of ours and `resolve_once`, with the corrected name lookup
Commit `742c4b8` merges `ab8f594`. All 15 request cases ran again for both engines, from the request onwards: 52 calls, US$0.06, every case finished. Results are in `runs/benchmark-second/`; the first ones stay where they were. To print the tables: `inc6_benchmark_tables.py <that folder>`.

**What in the merge can reach these two engines**
- `prototype/names.py`, the lookup: a first word with a capital is no longer a name on its own; a preposition counts only if it is one that introduces a payee; more everyday words are known. Of the four words that stopped a request, two were at the start of a sentence and two followed a word ("in", "was") that does not introduce a payee.
- `prototype/corrections.py`: a name that matches nobody is masked. Without the chat's question mode, the request is still refused before any call, as before.
- **Not the prompt.** The new text about questions is added only in the chat's question mode, which the benchmark does not use. Checked on the saved calls with `python3 docs/research/scripts/inc6_claims.py runs`: 13 of the 17 requests sent the same question to the letter in both runs, and the other 4 had sent nothing before.
- `judgment.py`, `analysis.py`, `decisions.py`, `ledger.py` and `privacy.py` did not change, so sums and categories of the other cases cannot have moved.

**What changed for ours**

| Request | First run | Second run | Why |
|---|---|---|---|
| c03, spread a yearly tax | refused, name lookup | said done, but wrong | **Real bug.** The model read it right: 12 parts from January. The code never places a part before the month of payment, so it started in February (`prototype/analysis.py`, `placed`), while the preview said January |
| c05, spending on the dog | done, lost twice | done, holds | **Chance.** The same question; the model chose to follow a theme instead of a view with an end month |
| c08, leave work spending out | refused, name lookup | refused | **Capability.** No operation takes spending out of the totals, except two payments that cancel out |
| c10 second, "it was a house repair" | refused, name lookup | refused | **Capability.** The model does not see amounts or dates, as in a11 |
| c11 second, "on second thought" | refused, name lookup | done, holds | The correction |

The other 12 requests came out the same. `resolve_once` changed in one, c11 second, for the same reason.

**Later checks:** 12 of 14 held. The two that failed are the same as before: a14 (bank reworded a payment) and c09 (share of all income).

## What `/explore` needs in order to show this
The reader is done on this branch (`prototype/explore.py`). `benchmark()` now also returns `beside`: for each engine, `sonnet`, `before_wording_fix` (AI engines) and `after_names_fix` (`ours`, `resolve_once`), each in the same shape as an entry of `engines`. The main figures are unchanged. The page, `explore.html`, is being translated on `build/increment-9-language`, so it was left alone. That branch must:
1. Merge this one. In `explore.py`, keep its own sentences, and take `BESIDE`, `engine_results()` and the new body of the loop in `benchmark()`.
2. Show `beside.<engine>.sonnet` next to the Haiku figures of the invented months only, marked "one run".
3. For requests, show both results of each engine side by side: `engines` is the current one for the AI engines and the **first** one for ours and `resolve_once`; `beside` holds the other. Never add them up.
4. Show `results.about.request_wording` above the request results of increment 5, in both languages.
