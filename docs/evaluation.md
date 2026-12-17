# Evaluation: five engines on 42 cases with locked answers

A newer benchmark of 118 conversations is [at the end](#conversations). The rest of this page is the first one: what each of five engines gets right, gets wrong and leaves open, and what it costs. Measured on 2026-12-15. The [benchmark](../benchmark/README.md) says how it works; [its protocol](worklog/build/2026-12-15-increment-6-benchmark.md) was written before the runs. The cases, answers and scoring were written by a separate Claude Code agent that had not seen the engines; another one built the engines, ran them and wrote this page. Nobody else has reviewed it.

## What was measured
42 cases: 16 on the three provided users, 13 on months of three invented users, and 13 that ask for a change or a figure. The answers were written and locked before any engine ran. Plain code scores them; no model judges anything. There is no overall score.

The invented months ran three times with each engine that uses a model, and everything else once. Both AI engines (`regenerate`, `ai_code`) used Haiku. They also ran the invented months once on Sonnet. `ours` and `resolve_once` use Haiku, and Sonnet where Haiku is unsure. The request cases of four engines ran twice, for the reasons given below. In all: 388 calls and US$2.63. Every case run finished, and no call timed out [data: benchmark/results/main, sonnet, replaced, second; script: docs/worklog/research/scripts/inc6_benchmark_tables.py].

**Not the same model for everyone.** The AI engines wrote their answers and code with Haiku, while ours could pass the labels Haiku was unsure of to Sonnet. Ours read the requests themselves with Haiku only. On Sonnet the AI engines ran only the invented months, not the requests. So the comparison leans towards ours on categories, and `ai_code` did more requests with the cheaper model alone.

**The version measured.** These results are of an earlier version of our engine. The three bugs they showed are fixed (`921dea1`), and three features were added after the measurement: ranges of days, limits to weekends or days of the week, and asking back when a request is unclear ([how](worklog/build/2026-12-15-increment-10-chat.md)). On 2026-12-16 more was changed after a review: large guesses are set apart as not confirmed, failed calls store nothing, and questions already read are used again. The benchmark has not been run again, so nothing here says what those changes are worth.

**In short**
- **Requests: ours loses.** It carried out 7 of 17, and 8 after its name lookup was corrected. Code written by the model carried out 12, and the model redoing everything 10.
- **Ours mostly refuses when it cannot do something**, but not always: in the second run it once said a tax was spread from January when its code started in February.
- **"A correction holds in later months" is only partly true for ours.** 8 of 12 later checks held in the first run and 12 of 14 in the second. No stored correction was lost or changed. One failed because the bank reworded a payment, and our code did not recognise it.
- **Categories: ours and `resolve_once` are level**, and leave less open than the AI engines. The AI engines were better on the easy user. Part of the gap is [our fault](#a-fault-in-the-category-figures), so it does not show that ours labels better.
- **Sums: only `regenerate` gets them wrong**, and only it changes closed months or gives another answer to the same input.
- **Cost of a new month:** nothing for `ai_code`, under a tenth of a cent for ours, nine tenths of a cent for `regenerate`.

## Requests (17 requests in 15 cases)
| | regenerate | ai_code | resolve_once, first | resolve_once, second | rules_only | ours, first | ours, second |
|---|---|---|---|---|---|---|---|
| Done | 10 | **12** | 3 | 4 | 0 | 7 | 8 |
| Rightly asked or refused | 2 | 2 | 1 | 1 | 1 | 1 | 1 |
| Asked when the request was clear | 2 | 3 | 0 | 0 | 0 | 0 | 0 |
| Refused when it could be done | 0 | 0 | 13 | 12 | 16 | 9 | 7 |
| Said done, but wrong | 3 | 0 | 0 | 0 | 0 | 0 | 1 |
| Still right in later months | 15 of 17 | 21 of 21 | 3 of 4 | 5 of 6 | none to check | 8 of 12 | 12 of 14 |

Done, by kind of case:

| | regenerate | ai_code | resolve_once, first / second | rules_only | ours, first / second |
|---|---|---|---|---|---|
| Ordinary (3) | 1 | 2 | 1 / 1 | 0 | 2 / 2 |
| Difficult data (4; in 2 of them the right answer is to ask or refuse) | 2 | 1 | 0 / 0 | 0 | 1 / 1 |
| Edge (10) | 7 | 9 | 2 / 3 | 0 | 4 / 5 |

### Why two runs of ours and `resolve_once`
Their shared name lookup took ordinary words for names and stopped 4 requests before any call. The same fault had been met in the product itself, and it was corrected for that reason, not because of these cases. All 17 requests were then run again for both engines, not only the refused ones (52 calls, US$0.06).

- **What the correction changed for ours:** of the 4 requests it used to stop, 1 is now right, 2 are refused because no operation fits, and 1 is done wrongly.
- **What it did not change:** the other 13 requests got the very same question, to the letter [script: `python3 docs/worklog/research/scripts/inc6_claims.py runs`]. One of them still came out better: the dog's spending now holds in later months, because the model chose another operation. **That is chance, not the correction.** Two of the four later checks that failed in the first run passed for that reason alone.
- The version with the correction also taught the product's chat to answer questions. The benchmark does not use that path, so it had no effect here.

### Why two runs of the AI engines
**The table shows their second results.** In the first, `regenerate` did 3 and `ai_code` 6. The cause was ours: a sentence in the adapter told them that each request was "valid from the day it was given", so they left earlier months alone. The people asking never said that. The sentence was corrected, and every request case of both engines was run again, right or wrong. This correction makes ours look worse, not better.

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
- On the tricky user, two thirds of what `regenerate` leaves open are moves between own accounts (24 of 36 rows, 8 of 12 in each run) [script: `python3 docs/worklog/research/scripts/inc6_claims.py runs`]. Ours has a rule for them, which looks for the bank's own wording. The AI engines were not shown that wording: see below.
- **Sonnet instead of Haiku** (one run): `regenerate` 94.2% of rows (323/343), `ai_code` 91.5% (314/343). Both lie within or at the edge of Haiku's range, and neither had a stated mistake.

**Provided users.** Nobody has labelled them, so there is no accuracy for them. Of 21 rows the raw data settles, every engine got 2 right and left 19 open. The 19 are moves to the holder's own id. The rows all engines share do not say whose id that is, so this measures our feed, not the engines.

### A fault in the category figures
Found on 2026-12-16, after the runs: masking took out the bank's words for "same holder" before the AI engines read the rows, while our rule reads them. In the tricky user this hides 8 moves between own accounts in each run, 24 of the 1,029 rows. In the cases that name these rows, both AI engines left exactly 8 rows open in each run, and ours none. If they had got all 24 right, `regenerate` would have 95.7% of rows right (985/1029) and `ai_code` 94.1% (968/1029), against 94.8% for ours. The benchmark was not run again, so the tables keep what was measured.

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
- The trace is missing from both AI engines because nobody asked them for one: the prompt and the answer format do not mention it. It was not tried and failed. Code written by the model could return the rows behind a total, so this row is no argument against it.

## Cost and time
Average per step, all runs. Dollars are list prices as Claude Code reports them. The runs of several engines and cases overlapped, so the seconds may be higher than on a quiet machine. How many calls overlapped was not recorded.

| | regenerate | ai_code | resolve_once | rules_only | ours |
|---|---|---|---|---|---|
| First month | US$0.0066, 45 s | US$0.0111, 88 s | US$0.0081, 12 s | US$0, 1 s | US$0.0088, 12 s |
| New month | US$0.0087, 57 s | US$0, 1 s | US$0.0007, 2 s | US$0, 1 s | US$0.0008, 2 s |
| Same input again | US$0.0065, 47 s | US$0, 1 s | US$0, under 1 s | US$0, 1 s | US$0, under 1 s |
| A request | US$0.0055, 37 s | US$0.0076, 46 s | US$0.0006, 4 s | US$0, under 1 s | US$0.0007, 4 s |

On Sonnet, `regenerate` cost US$0.0412 for a new month, about five times as much.

## Where ours loses
- **Requests it cannot do.** In the second run, all 7 wrong refusals have one cause: we had no operation for it. Missing then were weekends against weekdays, a range of days, leaving spending out, setting a refund against its purchase, asking back when something is unclear, and picking one payment by its amount or date (two requests). Every request is explained, with the function it comes from, in [the protocol and its results](worklog/build/2026-12-15-increment-6-benchmark.md).
- **Three faults in our own code.** All three were corrected after these runs (`921dea1`). The results still show them.
  - A payment without an id is known only by the bank's words. When the bank reworded a mortgage payment, the correction no longer reached it, in both runs (`cashflow/decide/judgment.py`, `decision_key`).
  - A cost spread "from January" but paid in February starts in February. The preview says January (`cashflow/analyse/analysis.py`, `placed`).
  - The preview of a view says "recalculated every month" even when the model set an end month (`cashflow/decide/corrections.py`, `_summary`).
- **Changes that were wrong from the start.** In the first run the dog's figure had an end month nobody asked for. In both runs the share of salary was really a share of all income; rounding hid it for three months.
- **The easy user.** One monthly leisure service is wrong every month, stated with confidence.
- **Against `resolve_once`, it gains nothing on categories.** They share that part. What ours adds is requests: 8 done instead of 4 in the second run.
- **A new month** costs more than with `ai_code`, which pays nothing until something is asked.

## What to know before using these figures
- **The same team built ours and all five adapters.** The cases and scoring were written by a separate Claude Code agent that had not seen the engines.
- **All engines read the same rows**, counted once by our ledger and with names masked. The AI engines did not get raw files.
- **The AI engines did not get the purchase date**, only the day a card purchase was posted. Two requests need it (weekends, and a range of days), so neither could do them, and both asked for it. That is our feed. Both count as "asked when the request was clear".
- **Our name lookup stopped 4 of the 17 requests in the first run.** The AI engines got such words as typed, decided after the request texts were read but before any answer was.
- **The AI engines' prompts gained** the counting rules and an output format, word for word the same in both. They are told which entries a figure needs; the others are not.
- **Nobody looked at the previews.** Every valid proposal of ours was confirmed. A person might have caught the end month.
- **Ours used its path for changes and views**, not the newer one that answers questions.
- **A category made up by an engine is reported as unknown.**
- **The retry rule was the same for all**: one more try when a reply is missing or unusable. The AI engines are also told what was wrong.
- **Three versions of the code.** Every step names its commit: `e9f9665` for the first pass, `440c83b` for the AI engines' second requests, `742c4b8` for ours and `resolve_once`. The code that counts and labels is the same in all three.
- **The requests on the [`/explore`](../README.md#see-it) page may be too low for the AI engines.** They were asked of the three provided users before this benchmark, and the engines were told the same thing there. Those results carry a label; they were not run again.

## What cannot be concluded
- **That one engine is best.** They lose in different places, and nothing here says how much each place matters to a person.
- **How often requests work in real use.** There are 17 requests, one wording each. Our own second run shows the chance in it: one request changed its result with nothing else changed.
- **How accurate any engine is on real people.** The labelled users are invented, small and written by one person.
- **That the AI engines would count right on their own.** They were given rows already counted once.
- **That Sonnet would do no better on requests.** It was not run on them.
- **That ours is more accurate than `regenerate` or `ai_code`.** It leaves less open but states more mistakes. The gap to `regenerate` is 15 of 1,029 rows, and 24 rows were hidden from the AI engines by [our masking](#a-fault-in-the-category-figures).

## Conversations
A second benchmark: 118 conversations, grouped by the brief's four properties. A separate agent wrote the cases, the answers and the scoring, and locked them before any engine ran them; plain code scores the replies. Three engines ran every case three times, each run from a cold start: ours, and the two that lean on the model. "Right" means the whole reply: the figures, what it must or must not say, and a refusal or a question where that is the right answer. A reply that is not usable counts as wrong. [How it works](../benchmark/conversations/README.md), [every result by case](../benchmark/results/conversations/pages/summary.md).

The cases came in two steps ([lock history](../benchmark/conversations/LOCK-HISTORY.md)):
- **82 cases, locked on 2026-12-16.** Almost all are about two invented people; U1 and U2 appear in five. Ours ran them before and after two fixes.
- **36 cases about the three provided users, 12 each**, written on 2026-12-17, after the first results were seen, because the project's owner asked for all three users to be covered. Their author read no engine and no result. Code computed their answers from the raw files, and an independent reviewer recomputed 44 of their figures from the raw files before any engine ran. They are the test the fixes had not seen.

Sources: the replies of every run [data: benchmark/results/conversations/*.jsonl; script: `python3 docs/worklog/research/scripts/inc11_talk_results.py check`], packed from the campaign folders `outputs/benchmark-conversations/combo-after` (ours after the fixes, and both AI engines) and `combo-before` (ours before), which are git-ignored views of the runs of 2026-12-16 and 2026-12-17 [data: outputs/benchmark-conversations/combo-after/campaign.json]. No model was called to write this section.

### What changed in ours
Two faults that the first run showed were fixed, at commit `83bd550`:
- **The name lookup.** Before Claude reads a message, code looks for payees' names in it, to mask them. It took ordinary words for names ("mercadinho", "única", "parque") and replaced them, or refused a correction as being about someone else. Now a word that names no one by itself counts as a name only next to another name word or capitalised. A review then found real names reaching the model, so the rule was narrowed again: when in doubt, a word is a name [doc: commits `4c5b648`, `0de2799`].
- **The month that counted as incomplete.** A month was left out of averages when its last payment came before its last day. Now the date the bank data was fetched decides [doc: commits `922bbbc`, `aeee765`].

**These fixes are partly fitted to the test.** They were shaped by the cases ours failed in the first run: the short list of ordinary shop and place words, such as "única", "parque" and "mercadinho", came from them. So the gains on the first 82 cases overstate what the fixes are worth. The 36 new cases are the fair test, and there ours is behind.

### The first 82 cases
Run 1, 197 messages:

| Replies right | ours before | ours after | regenerate | ai_code |
|---|---|---|---|---|
| Determinism, of 84 | 71 | 78 | 79 | **80** |
| Cheap re-runs, of 48 | 46 | **47** | 36 | 46 |
| Flexibility, of 40 | 30 | 31 | **36** | 32 |
| Verifiability, of 25 | 15 | **19** | 18 | **19** |
| **All, of 197** | 162 | 175 | 169 | **177** |
| Same question in other words: all agree, three runs, of 30 | 15 | 21 | **23** | 21 |
| Same answer in every run, determinism | 77 of 84 | **82 of 84** | 67 of 84 | 63 of 79 |
| Model calls and cost of run 1 | 353, US$0.19 | 333, US$0.20 | 198, US$0.43 | 201, US$0.44 |

- **31 messages went from wrong to right**, compared run by run: all five wordings of d06 in all three runs, and d07, d14, c04, v01, v02, v11 and v18, among others. Whole cases right in run 1 went from 56 to 64 of 82.
- **One regression is real.** In f11, two similar names, the second message is now refused in all three runs; it was right in the one run before. It likely comes from the name-lookup change ("when in doubt, a word is a name").
- **d11 moved, but that is noise.** Its answers, a saved view asked for in several wordings, depend on theme keywords that change from run to run: 3 of 6 right before, 1 of 6 after.
- "63 of 79" leaves out questions where `ai_code` gave no usable reply in some run. Ours before had three runs of determinism only; its other properties ran once.

### The 36 cases about U1, U2 and U3
All three runs, 222 messages:

| Replies right | ours | regenerate | ai_code |
|---|---|---|---|
| Determinism, of 87 | 52 | 81 | **84** |
| Cheap re-runs, of 57 | 49 | **57** | 55 |
| Flexibility, of 51 | 16 | 46 | **50** |
| Verifiability, of 27 | 12 | 24 | **26** |
| **All, of 222** | 129 | 208 | **215** |
| Run 1 only, of 74 | 47 | 66 | **72** |
| U1, of 72 | 42 | 67 | **72** |
| U2, of 75 | 42 | 68 | **73** |
| U3, of 75 | 45 | **73** | 70 |
| Same answer in every run, determinism, of 29 | 19 | **25** | **25** |
| Same question in other words: all agree, of 12 | 6 | 7 | **9** |

Ours is clearly behind here. On cheap re-runs too, it has fewer right answers (49 of 57, against 57 and 55); its lead there is cost. Its two weakest spots: U3's flexibility, 1 of 18, and U2's determinism, 11 of 33.

### All 118 cases
Three runs, 813 messages: ours 649 right, `regenerate` 717, `ai_code` 732. The same answer in every run on the determinism messages: ours **101 of 113**, `regenerate` 92 of 113, `ai_code` 88 of 108.

| One run of all 118 | ours | regenerate | ai_code |
|---|---|---|---|
| Model calls | about 465 | about 271 | about 270 |
| Cost, runs 1, 2 and 3 | **US$0.39, 0.16, 0.15** | US$1.33, 0.69, 0.55 | US$0.73, 0.58, 0.49 |
| Median wait per message, run 1 | **6.3 s** | 6.9 s | 12.5 s |

Run 1 was dearer than runs 2 and 3 for every engine while the calls stayed flat, most likely because the provider's prompt cache was warm for the later runs [inference]. Ours makes the most calls, because it asks once to read a question and once to word the answer, but each call is small. Its cost leaves out labelling the payees beforehand.

### Why ours was wrong on the new cases
A verifier read every one of the 27 messages ours got wrong in run 1 of the 36: 21 are real faults, 5 are arguably a check that is too strict, 1 is borderline, and none is a failed run. They come from seven causes:
1. **A bank card label read as our own category: 7** (d25, d28, v24). When a person names the bank's label, such as "Restaurante", ours sometimes reads our own category of that name, which holds more rows. Which one it takes changes between runs.
2. **No correction for one payment picked by its amount or date: 5** (c27, f23, f29). Ours refuses, and does not ask which payment.
3. **A month outside the data: 6** (d30 x4, v20, v26). Ours says vaguely that there are "no transactions up to July 2026", without the words the case requires. In 5 of these the check is arguably too strict; 1 is borderline.
4. **A correction for one label within a month, or within a range of days, refused: 4** (f24, f27).
5. **"Quero acompanhar..." answered once instead of tracked: 2** (f28), and not the same way each run.
6. **A mortgage named two ways: 2** (f30). Ours asks back, with the wrong choices.
7. **"Counting the one from my other account" ignored: 1** (v25).

The faults are not concentrated in one cause: the two biggest gaps, causes 1 and 2, make 12 of the 27, and cause 3 is next with 6. U3's 1 of 18 on flexibility is causes 2, 5 and 6 repeated over three runs; U2's determinism is causes 1 and 3.

**The scorer was spot-checked for fairness.** Eight random replies of the AI engines that it scored right were all really right; nothing suggests it favours them.

### What to fix next
None of these is done or measured.
1. Read the bank's card label first, when the person names it.
2. Corrections for one payment by its amount or date, and for one label in a month or a range of days; ask which payment when more than one fits.
3. Look again at the name-lookup change and at the guard against other payees, for f11.
4. Say plainly that a month is outside the data. The filter line also shows a reversed range there.
5. Always track "quero acompanhar", with keywords that stay the same between runs.

### What this says
On the original cases, the fixes bring ours level with the best AI engine, at about a third of its cost and with the most stable answers on those cases; part of that gain is fitted to those cases. On the three real users, ours is clearly behind: 129 right of 222, against 208 and 215. Most of the gap is a few missing kinds of correction and unstable routing of the bank's labels, not failed runs. It is still the cheapest. Across all 118 it gave the same answer in every run most often (101 of 113), but only because of the first 82; on the 36 real-user cases it was the least steady (19 of 29, against 25 and 25).

### How it was run, and what went wrong
- **The first run was unfair, so it was run again.** Masking had hidden from both AI engines that some transfers went to the person's own account ([the same fault](#a-fault-in-the-category-figures)). Once that was corrected, both did better on every property but verifiability. The tables use only the fair run.
- **In the fair run, our name lookup also changed words in some questions before the AI engines read them.** It cost `regenerate` two replies on the first 82 cases and `ai_code` one, all in verifiability.
- **The versions differ.** Ours before the fixes ran at `43a4c56` (the same code as `61a4415`), ours after at `83bd550`. The AI engines ran the first 82 cases' run 1, and the determinism cases' runs 2 and 3, at `7f29d4a`, the rest at `83bd550`; between the two, the AI engines differ only in how the holder's name is loaded for masking.
- **One question no engine could pass** in the first 82: it expects two names in the reply, and names are masked for all three.
- **Ten of the 82 cases were added after the first lock**, before any run with a model. Ours was known to fail one of them, a payment three times the rent, when it was written. It was changed before any run, and passes it.
- **A case-design risk.** Rule 7 makes a mortgage's contract payment and its account debit one event, but does not say which id names it; f30 and c27 use the account debit. That choice decides the rows a correction changes.
- **The budget.** The shared limit on real calls was raised from 4,300 to 7,000 calls, still US$15 in all, for these runs. In all, 6,533 calls and US$13.94 were used: the list price Claude Code reports, on a Max plan, not billed.
- **The project's owner decided to write this up as it is**, with no more fixes and no more runs.

### What it cannot show
- **Accuracy on the real people beyond these 36 cases.** None asks about a category of U3's card purchases, since the bank lists many of them twice under two ids. Nobody has labelled the three users by hand.
- **A firm ranking on the first 82.** Ours after the fixes, `regenerate` and `ai_code` are within a few replies of each other there; a gap of two or three replies may be chance.
- **The full cost of ours.** It starts from payees already labelled, and those calls are not in its cost.
- **Anything about larger models.** Both AI engines used Haiku.
- **The other two engines.** `resolve_once` and `rules_only` cannot answer questions, so they were not run.
