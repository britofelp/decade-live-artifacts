# Build increment 4: a page to see and correct the analysis
- Phase: build
- Date: 2026-12-15
- Status: draft
- Question / scope: Can the owner open one page, switch person and month, see the seven views, answer an open question, and see the answer hold in later months, without touching the main runs? Can they also ask in their own words, and have what they confirm hold at no further model cost?
- Depends on: D-001, D-006, D-008, D-011 (its "static and read-only" no longer describes this page; the main loop records the change); `build/2026-12-14-increment-2-judgment.md`, `build/2026-12-14-increment-3-analyses.md`, `build/2026-12-15-increment-4-corrections.md`
- Agents: executor (builder: code, tests, browser check, this doc); review rounds: 0

## Answer
Yes. `python3 prototype/ui.py` serves the page on this machine [doc: ../prototype/ui.py]. Its totals equal `analyse()` at every cut tested, and its July 2026 and whole-period figures equal the three committed analyses. An answer is a normal `reclassify` correction: in a check on U1, one given at April 2026 was in force in August 2026 and absent in March 2026 [data: runs/ui/u1/store.sqlite#corrections, since reset]. With `--model claude`, the page also takes requests in plain language, sentence answers to open questions, and custom views. Each is a proposal until the person confirms it. In a check on U1, three requests confirmed at April held in July with 0 new calls and were absent in March.

## Body

### What was built
| Part | File | What it does |
|---|---|---|
| Page data | `prototype/ui_data.py` | One person at one cut as plain data. Totals are checked against `analyse()`, and a mismatch stops the page. |
| Server | `prototype/ui.py` | Standard library, bound to 127.0.0.1. Makes the copy in `runs/ui/` without the demonstration corrections. Refuses a foreign Host, and a POST without the page's own Origin and a JSON body. |
| Page | `prototype/ui.html` | One file, hand-written charts, no outside request. All text goes in as text, never as HTML. |
| Reused | `report.commitments`, `analysis.placed` | Extracted from existing code so the page does not count again. A hash of the report's content and of the analysis was the same before and after for the three users. |

### Definitions used
| View or term | Rule |
|---|---|
| Income, spending | Money in and out, leaving out moves between own accounts, investments, card bills with no match and currency exchange. Same as the report's "excl. internal" columns. |
| Not explained | Labelled unknown, or moved to or from a person with no stated purpose. Computed as in the report. |
| Mês completo | The newest month is complete only if a row is dated on its last day. The first month is complete only if the data starts on day 1. Others are marked and left out of averages. |
| Cards | Last complete month against the average of the earlier complete months. |
| Fixas | Payees the report detects as regular at this cut, loans, and card instalments. |
| Pontuais | A payment of at least 5% of the average month's spending, to a payee paid in one month only, or with no identifiable payee. |
| Variáveis | All other spending. |
| Assinaturas e débitos fixos | The report's fixed debits, plus regular spending labelled `leisure_subscriptions` whose amount varies. Broader than subscriptions, and the page says so. |
| Monthly recurring spending | Average per month and category over the last complete months, at most 12. One-off payments are included and their share is shown. |

### How an answer works across months
- Each view is computed from an in-memory copy of the store that holds only what existed at that cut. An answer is checked by `corrections.correct` on that copy, then appended to the page's own store with that cut.
- It covers the payee's older and newer rows in every cut from then on. Earlier cuts do not show it, and the page says an answer exists later.
- With two answers on one payee, the last one given wins, even if it was given while looking at an earlier month.
- Rows with no identifiable payee are answered as a fixed set, so later ones need a new answer. The page says this.
- An answer is refused, with the reason, if it is empty, too long, holds a document number, does not say a purpose, or names a category that does not fit the direction of the money.

### Requests in plain language
- **Off by default.** `--model none|claude|fake:<fixture>`. Only the correction box and the answer boxes can call the model, only on submit; opening the page or changing month never does. Off, the page says how to turn it on.
- **What is sent.** The request with names already replaced by pseudonyms, the last month, a list of payees (masked name, direction, type, category, number of rows), and the category and type names. No transaction amount or date. The engine and its privacy gate are those of `corrections.propose` [doc: 2026-12-15-increment-4-corrections.md].
- **A category name needs no model.** An exact category, or a name the person created before, applies at once. Any other text is a proposal. With the model off it creates nothing; the page offers the typed text as a new category only as an explicit choice, and not if it holds a person's name.
- **An answer stays on its question.** `corrections.propose(..., about=)` lists only that payee to the model and builds the correction from the question, not from the reply, so the result cannot land on another payee even if the text names one. Requests without `about` send the same prompt as before.
- **Where it is kept.** The engine runs on the copy that stops at the month shown. The call, its prompt and cost, and the proposal are then written to the page's own store with that cut, also when the reply is refused. Confirming appends the correction at the proposal's cut, whatever is on screen by then. Each proposal carries a token tied to the person's data, so it cannot be confirmed for someone else or twice.
- **While a call is out** the page still answers. A second request is refused until the first one returns.
- **Views** are stored as typed definitions and recomputed at each cut by `analysis.view`, so they survive a restart. Each opens to its transactions.

### Real check on U1 (separate store, Haiku)
| Request at 2026-04 | Result at 2026-04 | At 2026-07, 0 new calls | At 2026-03 |
|---|---|---|---|
| Named person, transfers are music lessons | education, 12 rows | 15 rows | absent |
| Restaurant spending by month | view, 9 months, 244 rows | 12 months, 329 rows | absent |
| "It is my rent" on an open question | housing, 12 rows | 13 rows | absent |

5 calls, US$0.005 in all [data: runs/model_budget.json, 216 to 221 calls]; two repeated the rent question. The name was in none of the stored prompts. The first try was refused at no cost: in "to <name> are ...", the verb was read as part of the name. Fixed in `names.py`, with a test.

### Figures against the committed analyses
| At cut 2026-08-31 | U1 | U2 | U3 |
|---|---|---|---|
| Income, 2026-07 | R$265,880.60 | R$134,215.86 | R$78,003.24 |
| Spending, 2026-07 | R$50,987.14 | R$108,572.96 | R$154,850.67 |
| Not explained, whole period | 21.7% | 96.5% | 86.4% |

Both rows of amounts equal the headline tables, and the shares equal the "How sure are we" sections [doc: ../analyses/u1.md] [doc: ../analyses/u2.md] [doc: ../analyses/u3.md]. The page shows July because August data stops on the 11th, 10th and 29th.

### Checks
- `cd prototype && python3 -m unittest discover -s tests`: 153 tests pass. The new ones use a fake model: fixed payee, a name absent from stored prompts, every candidate question, double submit, confirming after a month change, restart, main store unchanged.
- Read in headless Chrome at 1280 and 390 pixels wide: no element wider than the page for any user at the latest cut. The modal, a hover, an answer, four refusals and a first-month page were also looked at.
- Every page and detail response for three cuts per user was scanned: no holder word, no CPF-shaped number, no listed first name or surname taken from a person's row.

## Inconsistencies
- The word "recurring" comes from the owner's view name, but the average includes one-off payments: R$215,933.14 of U2's R$294,685.15 a month. The page says so beside the total.

## Unresolved
- A pending proposal is lost when the page is reloaded; the request must be sent again. It stays in the store as pending.
- A confirmed request, like an answer, can be replaced but not withdrawn.
- The candidate question ("which one?") was tested with a fake engine reply on the page, not with a real person's name.
- "Fixas" is judged at the cut being viewed, so a commitment that has ended shows as variable in old months.
- An answer can be replaced but not withdrawn, other than with `--reset`, which drops all of them.
- The first month is marked partial by its first dated row, so a month that truly started late would be marked too.

## Review log
None yet.
