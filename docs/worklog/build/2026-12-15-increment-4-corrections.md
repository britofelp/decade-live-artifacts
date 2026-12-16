# Build increment 4, part 2: requests in plain language that accept names, and views
- Phase: build
- Date: 2026-12-15
- Status: draft
- Question / scope: Can a person type a correction that names someone, or ask for a table of their own within a fixed language of filters and groupings, and have it hold at later cuts with no further model call and no name leaving the machine?
- Depends on: D-001, D-006, D-008, D-013; `build/2026-12-14-increment-2-judgment.md`. The plan's D-014 and D-015 are not yet in `docs/decisions.md`.
- Agents: executor (builder: code, tests, this doc); review rounds: 2

## Answer
Yes, within limits. On a copy of U1 at 2026-04-30, all four example requests of the brief and two view requests ended in a proposal the owner could confirm. Two of them first asked "which one?" [data: docs/research/scripts/inc4_real_requests.py#ask]. Once confirmed, all six held at the next three cuts with 0 model calls [data: docs/research/scripts/inc4_real_requests.py#check]. A script typed and confirmed the requests, not the owner.

## Body

### What was built
| Part | File | What it does |
|---|---|---|
| Names | `prototype/names.py` | Finds the name words in a request and matches them, accents and case ignored, against the raw descriptors of withheld payees. One match: the name becomes its pseudonym, and that payee's keys join the refs even outside the top 150. Several: a "which one?" with masked candidates. None: a refusal. The last two make 0 calls. |
| Narrowing | `names.py` | Two hints only, because the ledger can check both: direction ("PIX to X") and an exact amount. "Monthly" is not used: at an early cut a monthly payee may have one row. |
| API | `prototype/corrections.py` | `propose`, `confirm` and `discard` return dicts and print nothing. The preview (rows, totals and categories before and after) is computed on an in-memory copy. |
| Views | `corrections.view_params`, `analysis.view` | The model proposes a JSON spec, never code. Unknown fields, labels, refs, types, and empty or zero-row filters are refused with the reason. The stored spec is re-executed at every cut. The language is fixed (limits below). |
| Display | `report.py`, `run.py` | The report has a "Views" section only when a view exists. `--trace --view <id>` lists its rows. `--choose` answers "which one?"; `--discard` drops a proposal. |

Text requests also gained three things the examples needed: amount limits on a relabel, card category codes on a theme, and spreading a single payment that has no identified payee.

**Last gate:** `privacy.assert_clean` is unchanged and still refuses a leftover name or CPF [doc: ../prototype/privacy.py]. A few ordinary words that collide with the name list are reworded before it (the everyday word for the power bill becomes "energia").

**A leak this closes:** a word of a withheld business that is on neither name list passed the old gate. It is now masked; a test covers it [doc: ../prototype/tests/test_corrections_text.py].

### How a view treats each row
- **Cancelled rows:** out, as in the category tables.
- **Spread rows:** counted in the months they are spread over; parts after the cut are out. The amount range reads the amount booked.
- **Internal moves:** out, as in the totals that exclude them, unless the view names a category, payee or word. The category tables list them as separate lines. The view says how much it left out.
- **Totals:** a view never changes one.
- **What the language cannot say:** money in minus money out, exclusions, OR across fields, days or weeks, rolling averages, two-way tables, and a refund set against its purchase.

### The six real requests (U1, 2026-04-30, Claude Haiku)
| Request | Outcome | Right? |
|---|---|---|
| That monthly PIX to a named person is my rent | Asked which of 6 people, then relabelled 7 rows as `housing` | Yes. The first name alone is ambiguous, so asking was right. `housing` is the category that covers rent. |
| Spread that annual tax over the year | One municipal payment spread over 12 months | Plausible. The request named no tax; the model chose the only such bill, and the preview shows which. |
| Two named PIX of the same amount cancel out | Asked twice, then cancelled 2 rows | Yes, after a fix (below). The account holder shares the name, so it has to ask. |
| Start tracking what I spend on my dog | Theme with 2 rows, both from animal supply stores | Yes, but partial: what is bought for the dog inside a supermarket purchase cannot be seen. |
| Monthly restaurant spending above R$ 200 | View, 19 rows | Yes |
| Share of income that goes to groceries, by month | View, 359 rows | Yes. Months with a large one-off inflow make the share look small [inference]. |

[data: docs/research/scripts/inc4_real_requests.py#ask]

**The refusal in the first run:** the two-PIX request was refused as ambiguous. The refusal was right for what the model received, but the fault was ours: one answer was applied to both names. Answers now go one per question, in order. The request passed when it was run again, and again in the full second run.

**Later cuts:**

| Cut | Rent rows | Spread | Cancelled | Dog | Eating out | Groceries | Model calls |
|---|---|---|---|---|---|---|---|
| 2026-05-31 | 8 | 1 | 2 | 2 | 20 | 399 | 0 |
| 2026-06-30 | 9 | 1 | 2 | 2 | 20 | 442 | 0 |
| 2026-07-31 | 9 | 1 | 2 | 2 | 23 | 482 | 0 |

Totals reconcile with the ledger at each cut. The model was off, so payees first seen after April stay `unknown` unless a rule covers them [data: docs/research/scripts/inc4_real_requests.py#check].

**Cost:** 13 real calls, US$0.0255 at list price; the project total was 216 calls when this check ended, and 224 on 2026-12-15 after the page's checks [data: runs/model_budget.json].

### Privacy checks
- **Stored prompts:** 13 request prompts scanned; 0 name or person-row words, 0 words of withheld payees, 0 CPF-like numbers, 0 personal values of the account holder. Generic product types and one bank brand also appear in the account holder's file; they are counted apart (18 and 21 hits in the two runs) [data: docs/research/scripts/inc4_real_requests.py#check].
- **Every withheld word typed as a name** (542 words over the three users): none reached the prompt as typed, except 24 ordinary words that are not names. No real call [data: docs/research/scripts/inc4_real_requests.py#sweep].
- **Raw words** stay in `correction_proposals.text` and `corrections.text`, in the local store.

### Verification
- The report at 2026-08-31, with the model off, on copies of the three stores is byte-identical to `analyses/u1.md`, `u2.md` and `u3.md`.
- Tests: `python3 -m unittest discover -s prototype/tests`, 121 passed when this part was built (18 new); 187 pass on 2026-12-15, after the review fixes.

### What would still defeat this
- **An unknown lower-case name.** A name in no list, on no row and not after words like "PIX to" looks like an ordinary word and is sent. If it is part of a category the person made, it is masked in later requests.
- **One human seen under two pseudonyms** can only be corrected one at a time.
- **Nicknames, typos and shortened names** match nobody, so the request stops.
- **Ordinary words that are also names** count as a name only next to another name, or capitalised mid-sentence.
- **An unfamiliar word after "PIX to"** (a trade, say) is taken for a name and refused. This is the safe side, but annoying.
- **A vague request with one plausible match** is proposed, not questioned. The preview and the confirmation are the only protection.
- **A relabel covers every row of that payee and direction, by any means of payment,** unless the person names a means or an amount. The proposal says how many rows already had a category, which one, and for how much. An answer to an open question is narrower: open rows only. Corrections stored by decision key before this change still cover one means.
- **Latest wins:** among the person's corrections, the latest one covering a row decides it, whether it names rows, an amount range or a payee.
- **A title or word list from the model can be poor.** The filter is validated for form, not for whether it answers the question.

## Inconsistencies
- The brief says "my rent"; the model used the existing category `housing` in both runs, while an earlier demonstration used a new label `rent`. Both are valid, and the totals by category differ accordingly.

## Unresolved
- Not supported: undoing a spread, cancel, theme or view; splitting one payment; changing how a total is counted; free formulas.
- The real check covers one user and one wording per request, so it shows the path works, not a success rate.
- The fixes of round 2 have not been reviewed yet.

## Review log (round, finding, severity, fix or reason rejected)
| Round | Finding | Severity | Fix or reason |
|---|---|---|---|
| 1 | A reply could point at a payee other than the one named or chosen | major | Refused for every operation that uses refs |
| 1 | A category made by the person could carry a name into a prompt | major | Name check; sent as an opaque ref |
| 1 | A proposal could be confirmed after other corrections changed its preview | major | Nothing applied; new preview, no model call |
| 1 | Money in could be labelled as an expense | major | Direction check on every relabel |
| 2 | An earlier correction by amount beat a later one for the whole payee | major | The latest correction covering a row wins |
| 2 | Settled rows moved without the proposal saying so | major | Counted, with category and amount |
| 1 | "A table nobody planned for" claimed too much | major | Reworded; limits listed |
