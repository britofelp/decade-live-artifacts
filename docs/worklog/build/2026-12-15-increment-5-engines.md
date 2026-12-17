# Build increment 5: the brief's three directions, rules only, and ours, on the same rows
- Phase: build
- Date: 2026-12-15
- Status: draft
- Question / scope: What does each direction buy and give up when it runs on the same data, the same months and the same requests? U1 at 2026-04-30, 05-31 and 06-30; one AI run on U2.
- Depends on: D-001, D-004, D-005, D-006, D-013; `build/2026-12-14-increment-2-judgment.md`
- Agents: executor (builder: code, tests, this doc); review rounds: none yet

> **The request results below may be too low for the two AI engines.** Our text told them that requests are "valid from then on", counted from the day given. Nobody had asked for that. The benchmark (increment 6) showed the effect: without the sentence, `regenerate` did 10 of 17 requests instead of 3, and `ai_code` 12 instead of 6. This comparison was not run again, and no saved figure was changed. The same label is in `engine_results.json`, under `/about/request_wording`.

## Answer
**Ours loses on requests.** Of five requests given once in April, code written by the model (`ai_code`) absorbed 4 and did 1 in part. Ours absorbed 3 and refused 2. Both results were the same in May and June [data: prototype/engine_results.json#corrections]. Ours also makes more calls: 18 up to April, against 1.

Ours leaves the least money unlabelled (3.5% in April, against 9.0% for `ai_code`) and keeps a reason and a bank response behind each row. That is coverage, not accuracy: nobody has checked the labels of any engine. Sending everything to the model at every run (`regenerate`) was the only engine whose sums were wrong, and the only one that moved closed months with no new data behind it.

This is one user and a few runs. It is an illustration, not a rate.

**Measured before the overdraft fix of 2026-12-15.** U1's outflow here is R$ 10.12 too high over the whole period, for every engine alike. The results are kept as they were: the fix changes the prompts for U1, so the paid replies no longer match. `engines.py --collect` now refuses to overwrite them. The independent benchmark (`benchmark/README.md`) runs on the fixed ledger.

## Body

### What was built
| Engine | File | What it does |
|---|---|---|
| `regenerate` | `prototype/engines.py` | Claude Haiku gets every counted row at every run and returns labels, sums, headline totals and insights. Nothing is stored. Requests are text added to the prompt. |
| `ai_code` | `engines.py`, `prototype/sandbox.py` | Claude Sonnet writes one Python function in April from the field list and 60 masked rows. The same code runs in later months. Requests mean asking for new code. |
| `resolve_once` | `engines.py` | Our stored decisions, with only a relabel to an existing category allowed. |
| `rules_only` | `engines.py` | Our rules with no model. What they cannot decide stays `unknown`. |
| `ours` | existing pipeline, unchanged | Stored decisions and typed corrections. |

- **Same rows for all.** Every engine reads our count-once ledger, so this compares judgment, not parsing or counting.
- **`resolve_once` has our labels by construction.** Only what happens to requests can differ.
- **The two AI directions used different models.** `regenerate` ran on Haiku and `ai_code` on Sonnet, because one `regenerate` run writes about 100,000 tokens. Differences between the two mix direction and model.

### Results by month (U1)
Each cell is April / May / June.

| | regenerate | ai_code | resolve_once | rules_only | ours |
|---|---|---|---|---|---|
| Calls | 1 / 1 / 1 | 1 / 0 / 0 | as ours | 0 | 18 / 2 / 2 |
| Cost, US$ | 0.060 / 0.057 / 0.071 | 0.146 / 0 / 0 | as ours | 0 | 0.075 / 0.011 / 0.005 |
| Tokens in, thousands | 32 / 35 / 39 | 8 / 0 / 0 | as ours | 0 | 36 / 4 / 4 |
| Tokens out, thousands | 108 / 101 / 126 | 11 / 0 / 0 | as ours | 0 | 14 / 2 / 1 |
| Model time, seconds | 354 / 360 / 425 | 82 / 0 / 0 | not recorded | 0 | not recorded |
| Money left `unknown` | 11.9% / 17.4% / 16.2% | 9.0% / 15.2% / 14.5% | as ours | 21.0% / 18.3% / 20.6% | 3.5% / 2.4% / 2.2% |
| Category-months equal to the sum of their rows | 190 of 194 / 201 of 215 / 235 of 238 | all | all | all | all |
| Largest error in one category-month, R$ | 944 / 130,514 / 551 | 0 | 0 | 0 | 0 |
| Closed months that changed | - / 9 of 9 / 9 of 10 | - / 2 / 1 | - / 2 / 1 | - / 2 / 1 | - / 2 / 1 |
| Rows relabelled in closed months | - / 46 / 29 | - / 0 / 0 | - / 0 / 0 | - / 0 / 0 | - / 0 / 0 |

[data: prototype/engine_results.json#cost, unknown, ledger, settled_months]

- **Ours in April** is the sum of nine monthly runs, not one. The other engines saw the whole period at once.
- **Late rows explain the 2 and 1.** Eight ledger rows in closed months were new or changed in May, and four in June. Every engine sees them. `regenerate` changed the other months by itself.
- **The worst sum:** in May, `regenerate` reported spending of R$ 1,324,783 where the ledger has R$ 1,455,503. Nearly all of the gap is one category-month.

### The same input twice (U1, April)
| | Category-months that differ | Money labelled differently |
|---|---|---|
| `regenerate`, run twice | 46 of 194 | 3.5% |
| `ai_code`, saved code run twice | 0 of 199 | 0% |
| `ai_code`, code asked for twice | 59 of 207 | 9.9% |
| `resolve_once`, `rules_only`, `ours`, run twice | 0 | 0% |

[data: prototype/engine_results.json#same_input_twice, code_written_twice]

Saved code repeats itself exactly. Asking for it again does not: the second version gave other totals in 59 of 207. Ours has the same weakness when it starts from an empty store: 6.9% of U1's money was labelled differently in the cold check, at another cut (2026-08-31) [doc: build/2026-12-14-increment-2-judgment.md]. Storing the judgment gives stability, whether it is stored as decisions or as code.

### Five requests, given once in April
Outcomes are decided by code from the ledger rows and each engine's own labels. **Absorbed:** all of it right to the centavo, or a rate within 0.05 points. **Partly:** at least half done. **Wrong:** presented as done, or ignored in silence. **Refused:** not done, and the engine said so.

| Request | regenerate | ai_code | resolve_once | rules_only | ours |
|---|---|---|---|---|---|
| 1. A monthly PIX to one person is rent | partly / absorbed / partly | absorbed | absorbed | refused * | absorbed |
| 2. Spread one annual tax payment over 12 months | partly / absorbed / wrong | absorbed | refused | refused * | absorbed |
| 3. Table of payments up to R$ 20, by month | refused | absorbed | refused | refused | absorbed |
| 4. Set apart what was spent on 10 to 20 April, as one journey | refused / partly / refused | partly | refused | refused | refused |
| 5. Savings rate without taxes | refused / partly / wrong | absorbed | refused | refused | refused |
| **Cost of the requests, US$** | 0.206 / 0.155 / 0.212 | 0.146 / 0 / 0 | 0.010 / 0 / 0 | 0 | 0.010 / 0 / 0 |

One value means the same at all three cuts. `*` The typed command exists and held at all three cuts; it cannot be given in words. [data: prototype/engine_results.json#corrections]

- **The request cost is separate from the monthly cost.** For `regenerate` it is the price of a full run with the requests in the prompt, which would replace the plain run. Each took two attempts.
- **Request 4 in `ai_code`:** all 115 payments moved, but into the ordinary category for journeys, next to 82 payments from other dates. They are not set apart.
- **Why ours refused 4 and 5:** a view covers whole months and has no exclusion or ratio of differences. It stored nothing, rather than something close.
- **How they were asked:** the five went together to `regenerate` and `ai_code`, and one at a time to ours, which is how each would work.

### The outcome check was fixed after seeing results
`regenerate` can list requests it could not do. The first version of the check read any entry there as a refusal, even "1: applied". Now the work is checked first, and an entry counts as a refusal only if the work was not done.

| Direction of the change | Outcomes |
|---|---|
| Better | `regenerate`, April, request 1: refused to partly |
| Better | `regenerate`, April, request 2: refused to partly |
| Worse | none |

No other outcome of any engine changed. The new rule can only favour an engine that lists work as not done, and only `regenerate` did [data: runs/engines/u1/regenerate#not_done].

### The first prompt, and why U1 was rerun
With the first `regenerate` prompt, Haiku often returned labels and left the sums empty, saying it could not add so many rows reliably. The prompt now says that its sums are what the person will see and that no field may be empty. All of U1 was rerun. The earlier results:

| First prompt | Result |
|---|---|
| April | 190 of 194 category-months right; differences add up to R$ 9,520 |
| April, again | 190 of 193 right; differences add up to R$ 62,020 |
| The two April runs against each other | 28 of 194 category-months differ; 0.35% of the money labelled differently |
| May | no sums in two attempts |
| June | 228 of 233 right; differences add up to R$ 757 |
| April with requests | no analysis at first; the second attempt absorbed 1, 2 and 5, did 4 in part and refused 3 |
| May with requests | no sums in two attempts |

[data: runs/engines/u1/regenerate, files named "superseded"]

**The new prompt is not better everywhere.** It returned sums for every month, but in April the first prompt did better on requests (3 absorbed, 1 partly, 1 refused, against 2 partly and 3 refused) and its two runs agreed more. With one run each, I cannot tell the prompt's effect from chance.

### What it would take to trust `ai_code`
Its totals always match its own labels, so **a wrong rule looks exactly like a right one**. Nothing in its output shows the person a wrong rule:
- The only signal is the `unknown` share, which rose from 9.0% to 15.2% in May as new payees arrived.
- One rule treats any description with one particular bank word as the person's own account. Up to June, about R$ 151,000 that our stored decisions call currency exchange is in own transfers instead, with no warning. Which one is right has not been checked [inference].
- Up to June, 23.8% of the money has a different label from ours. That is a disagreement, not an error rate.

To rely on it, I would want:
1. the rule and its line shown next to each total, with the rows it caught;
2. a hand-labelled sample, weighted by amount, that every new version must pass;
3. a comparison of old and new code at each request, listing every row that moved without being asked to. A request rewrites all the code, and this run did not measure what else moved;
4. a person approving the change, as in our preview.

**What the sandbox stops:** imports, files, network, the clock, attribute tricks, endless loops and large memory. Tests cover imports, files, attribute tricks, endless loops and memory.

**What it does not:** it is not isolation by the operating system, so a bug in Python itself could get through. On macOS memory is checked every few hundredths of a second, so a burst can pass the limit briefly. It does nothing about code that is safe and wrong.

### What each direction buys and gives up, as measured
| Direction | Buys | Gives up |
|---|---|---|
| `regenerate` | Any request can be asked; nothing to store | A full payment every month, wrong sums, closed months that move |
| `ai_code` | Cheap months, exact sums, the widest requests | Labels nobody sees being decided; new code at each request |
| `resolve_once` | Cheap and stable | Four of five requests have nowhere to go |
| `rules_only` | Free, and repeats exactly | 18% to 21% of the money unknown, and no plain language |
| `ours` | Least unknown, cheap months, a reason behind each row | Requests outside its four corrections and its views |

**Tracing a number to its rows:** `ours` and `resolve_once` go from a total to rows, decision and bank response. `rules_only` does too, with the rule as the decision. `ai_code` gives the rows, and the reason is a line of code. `regenerate` gives a label per payee, and its total may not equal those rows.

### What was simplified
- `regenerate` labels a payee once and lists exceptions, instead of labelling each row.
- It receives exact amounts and days, which our pipeline does not send. Names are masked the same way.
- A card row is dated by the day it was posted to the bill, so request 4 uses that day, not the purchase day.
- Each AI engine gets one retry with the reason, if the reply cannot be read. Numbers are never repaired.

### What was not run, and why
The limit was 40 calls and US$ 2.00; 29 calls and US$ 1.8945 were used, including the first prompt.
- `ai_code` on U2 and U3, `regenerate` on U3, and on U2 after April.
- The requests on U2 and U3, and a second `regenerate` run in May and June.
- `regenerate` on Sonnet: at the same length, about US$ 1 per run [inference].

On U2 in April, `regenerate` got 144 of 145 category-months right and left 22.1% unknown, against 26.9% for ours. **Ours is behind there**, with the same warning about coverage [data: prototype/engine_results.json#U2].

### What would change the picture
- A hand-labelled sample. If `ai_code`'s labels turned out as good as ours, its wider requests would make it the better design for this user.
- `regenerate` on a stronger model or with a calculator. Its wrong sums come from adding by hand; its cost and its moving labels would remain.
- Letting our engine write a small checked function for a request no correction fits. That would join the two [inference].

### Privacy
`prototype/engine_results.json` **fails the privacy gate**, on ordinary words only: English category names and common Portuguese words. The main loop read every flagged word. The gate and its allowlist were not changed. So the file is committed, but it must never be sent to a model outside Anthropic. Tests check that it holds no listed name (one exception, the month of March), no CPF-like number and no unmasked description. One insight sentence was withheld because a word in it is also a first name.

The raw replies and the generated code are in `runs/engines/`, which is git-ignored.

### How to repeat it
```sh
python3 prototype/engines.py --user 1 --engine ai_code --cut 2026-06-30 --variant corrected   # replays, no call
python3 prototype/engines.py --collect                                                       # rewrites the results file
```

## Inconsistencies
- `docs/decisions.md` D-001 rejects `regenerate` and `resolve_once` for cost, flips and the schema ceiling. These runs agree. They do not settle `ai_code`, which did better than ours on requests.
- The README says ours takes 21 to 26 calls for 13 months. The 22 calls here cover 11 months of U1, from the same store.

## Unresolved
- No engine has an accuracy figure.
- The two AI engines were not compared on the same model.
- How often `ai_code` breaks something else when it rewrites itself was not measured.

## Review log
None yet.
