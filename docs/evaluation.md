# Evaluation: five engines on 42 cases with locked answers
- Phase: verify
- Date: 2026-12-15
- Status: draft
- Question / scope: What does each engine get right, wrong and leave open, and what does it cost? First result; a second run of `ours` with a corrected name lookup follows.
- Depends on: `build/2026-12-15-increment-6-benchmark.md` (protocol, written before the runs), `../benchmark/README.md`
- Agents: executor (adapters, runs, this doc); the cases, answers and scoring are another agent's; review rounds: none yet

## What was measured
42 cases: 16 on the three provided users, 13 on months of three invented users, and 13 that ask for a change or a figure. The answers were written and locked before any engine ran. Plain code scores them; no model judges anything. There is no overall score.

The invented months ran three times with each engine that uses a model, and everything else once. Both AI engines (`regenerate`, `ai_code`) used Haiku. They also ran the invented months once on Sonnet. `ours` and `resolve_once` use Haiku, and Sonnet where Haiku is unsure. In all: 336 calls and US$2.57. Every case run finished, and no call timed out [data: runs/benchmark, runs/benchmark-replaced; script: docs/research/scripts/inc6_benchmark_tables.py].

**In short**
- **Requests: ours loses.** It carried out 7 of 17. Code written by the model carried out 12, and the model redoing everything 10.
- **Ours never said it had done something it had not.** It refused 9 requests it should have carried out. But 4 of its 12 later checks failed: the change was right at first and no longer right a month or two later.
- **Categories: ours and `resolve_once` are level**, and leave less open than the AI engines. The AI engines were better on the easy user.
- **Sums: only `regenerate` gets them wrong**, and only it changes closed months or gives another answer to the same input.
- **Cost of a new month:** nothing for `ai_code`, under a tenth of a cent for ours, nine tenths of a cent for `regenerate`.

## Requests (17 requests in 15 cases, one run)
| | regenerate | ai_code | resolve_once | rules_only | ours |
|---|---|---|---|---|---|
| Done | 10 | **12** | 3 | 0 | 7 |
| Rightly asked or refused | 2 | 2 | 1 | 1 | 1 |
| Asked when the request was clear | 2 | 3 | 0 | 0 | 0 |
| Refused when it could be done | 0 | 0 | 13 | 16 | 9 |
| Said done, but wrong | 3 | 0 | 0 | 0 | 0 |
| Still right in later months | 15 of 17 | 21 of 21 | 3 of 4 | none to check | 8 of 12 |

Done, by kind of case:

| | regenerate | ai_code | resolve_once | rules_only | ours |
|---|---|---|---|---|---|
| Ordinary (3) | 1 | 2 | 1 | 0 | 2 |
| Difficult data (4; in 2 of them the right answer is to ask or refuse) | 2 | 1 | 0 | 0 | 1 |
| Edge (10) | 7 | 9 | 2 | 0 | 4 |

**These are the second results of the two AI engines.** In the first, `regenerate` did 3 and `ai_code` 6. The cause was ours: a sentence in the adapter told them that each request was "valid from the day it was given", so they left earlier months alone. The people asking never said that. The sentence was corrected, and every request case of both engines was run again, right or wrong. This correction makes ours look worse, not better.

| First result, before the correction | regenerate | ai_code |
|---|---|---|
| Done | 3 | 6 |
| Rightly asked | 2 | 1 |
| Asked when the request was clear | 1 | 1 |
| Refused when it could be done | 1 | 0 |
| Said done, but wrong | 10 | 9 |

## Categories (invented users, share of rows, three runs)
| | regenerate | ai_code | resolve_once | rules_only (1 run) | ours |
|---|---|---|---|---|---|
| Right | 93.4% (961/1029; 93.0 to 94.2) | 91.7% (944/1029; 91.3 to 92.7) | 95.3% (981/1029; every run) | 83.1% (285/343) | 94.8% (976/1029; 94.2 to 95.3) |
| Wrong and stated | 0.0% (0) | 0.7% (7; 0.3 to 1.2) | 1.2% (12) | 1.2% (4) | 1.3% (13; 1.2 to 1.5) |
| Left open, though the data says | 6.6% (68; 5.8 to 7.0) | 7.6% (78; 6.1 to 8.5) | 3.5% (36) | 15.7% (54) | 3.9% (40; 3.5 to 4.7) |
| Right, by value | 90.9% (90.8 to 91.1) | 89.3% (88.3 to 90.8) | 96.7% | 83.6% | 96.6% (96.6 to 96.7) |

Right by rows, by kind of case:

| | regenerate | ai_code | resolve_once | rules_only | ours |
|---|---|---|---|---|---|
| Ordinary (easy user) | **100.0%** (342/342) | 98.8% (338/342; 96.5 to 100.0) | 96.5% (330/342) | 75.4% (86/114) | 96.5% (330/342) |
| Difficult data (messy user) | 90.4% (301/333; 89.2 to 92.8) | 88.0% (293/333; 84.7 to 91.9) | 92.8% (309/333) | 88.3% (98/111) | 91.3% (304/333; 89.2 to 92.8) |
| Edge (tricky user) | 89.8% (318/354) | 88.4% (313/354; 86.4 to 89.8) | **96.6%** (342/354) | 85.6% (101/118) | **96.6%** (342/354) |

- On the easy user, ours and `resolve_once` put one monthly leisure service under phone and internet in every run. A rule does that, so it repeats; `regenerate` gets it right.
- On the tricky user, two thirds of what `regenerate` leaves open are moves between own accounts. Ours has a rule for them, which looks for the bank's own wording.
- **Sonnet instead of Haiku** (one run): `regenerate` 94.2% of rows (323/343), `ai_code` 91.5% (314/343). Both lie within or at the edge of Haiku's range, and neither had a stated mistake.

**Provided users.** Nobody has labelled them, so there is no accuracy for them. Of 21 rows the raw data settles, every engine got 2 right and left 19 open. The 19 are moves to the holder's own id. The rows all engines share do not say whose id that is, so this measures our feed, not the engines.

## Sums, counting, stability, trace
Three runs of the invented months and one of the provided users, added up.

| | regenerate | ai_code | resolve_once | rules_only | ours |
|---|---|---|---|---|---|
| Monthly totals right, provided users | 82.9% (63/76) | 76/76 | 76/76 | 76/76 | 76/76 |
| Monthly totals right, invented users | 98.3% (177/180; 96.7 to 100.0) | 180/180 | 180/180 | 60/60 | 180/180 |
| Named events counted once | 212/212 | 212/212 | 212/212 | 132/132 | 212/212 |
| Same input again: fully the same answer | 3 of 8 | 8 of 8 | 8 of 8 | 4 of 4 | 8 of 8 |
| Closed items changed without cause | 98 of 4,119 | 0 of 4,119 | 0 of 4,119 | 0 of 2,973 | 0 of 4,119 |
| Totals that open into their rows | none | none | 25 of 25 | 9 of 9 | 25 of 25 |

- Counting is level because all five read the same rows, from our ledger. It shows that the ledger follows the locked answers. It does not show that a model would count right from raw files.
- `regenerate` adds up in its head. The more rows, the more often a total is off. The error on the provided users was 0.3% of the money.
- The trace is missing from both AI engines because their answers do not have one, not because it was tried and failed.

## Cost and time
Average per step, all runs. Dollars are list prices as Claude Code reports them. Seconds were measured with up to 24 calls side by side.

| | regenerate | ai_code | resolve_once | rules_only | ours |
|---|---|---|---|---|---|
| First month | US$0.0066, 45 s | US$0.0111, 88 s | US$0.0081, 12 s | US$0, 1 s | US$0.0088, 12 s |
| New month | US$0.0087, 57 s | US$0, 1 s | US$0.0007, 2 s | US$0, 1 s | US$0.0008, 2 s |
| Same input again | US$0.0065, 47 s | US$0, 1 s | US$0, under 1 s | US$0, 1 s | US$0, under 1 s |
| A request | US$0.0055, 37 s | US$0.0076, 46 s | US$0.0006, 4 s | US$0, under 1 s | US$0.0007, 4 s |

On Sonnet, `regenerate` cost US$0.0412 for a new month, about five times as much.

## Where ours loses
- **Requests.** 9 refusals of something that could be done:
  - 4 before any call, because the name lookup took an ordinary word for a name (the Portuguese for "parts", "it applies", "repair" and "thinking"). This is being corrected, and the affected cases will run again.
  - 5 because no operation fits or the model could not choose one: weekends against weekdays, a range of days, a rule for future refunds, a correction it found ambiguous, and an unclear request where it refused instead of asking.
- **Changes that do not last.** The monthly figure for the dog stopped at February, because the model set an end month that nobody asked for. One mortgage payment in the last month went back to its old category. One share of the salary was off by 0.06 of a percentage point.
- **The easy user.** One monthly leisure service is wrong every month, stated with confidence.
- **Against `resolve_once`, it gains nothing on categories.** They share that part. What ours adds is requests: 7 done instead of 3.
- **A new month** costs more than with `ai_code`, which pays nothing until something is asked.

## What to know before using these figures
- **The same team built ours and all five adapters.** The cases and scoring were written by another agent that had not seen the engines.
- **All engines read the same rows**, counted once by our ledger and with names masked. The AI engines did not get raw files.
- **The AI engines did not get the purchase date**, only the day a card purchase was posted. Two requests need it (weekends, and a range of days), so neither could do them, and both asked for it. That is our feed. Both count as "asked when the request was clear".
- **Our name lookup stops 4 of the 17 requests.** The AI engines got such words as typed, decided after the request texts were read but before any answer was.
- **The AI engines' prompts gained** the counting rules and an output format, word for word the same in both. They are told which entries a figure needs; the others are not.
- **Nobody looked at the previews.** Every valid proposal of ours was confirmed. A person might have caught the end month.
- **Ours used its path for changes and views**, not the newer one that answers questions.
- **A category made up by an engine is reported as unknown.**
- **The retry rule was the same for all**: one more try when a reply is missing or unusable. The AI engines are also told what was wrong.
- **Two versions of the code.** Every step names its commit: `e9f9665` for the first pass, `440c83b` for the request steps that were run again. Only the one sentence differs.
- **Saved figures from increment 5 may carry the same sentence's effect.** That comparison also told the AI engines that requests were "valid from then on". It was not run again.

## What cannot be concluded
- **That one engine is best.** They lose in different places, and nothing here says how much each place matters to a person.
- **How often requests work in real use.** There are 17 requests, one wording each, run once. One or two either way is chance.
- **How accurate any engine is on real people.** The labelled users are invented, small and written by one person.
- **That the AI engines would count right on their own.** They were given rows already counted once.
- **That Sonnet would do no better on requests.** It was not run on them.
- **That ours is more accurate than `regenerate`.** It leaves less open but states more mistakes, and the gap is 15 of 1,029 rows.
