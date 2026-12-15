# Build increment 4: a page to see and correct the analysis
- Phase: build
- Date: 2026-12-15
- Status: draft
- Question / scope: Can the owner open one page, switch person and month, see the seven views, answer an open question, and see the answer hold in later months, at no model cost and without touching the main runs?
- Depends on: D-001, D-006, D-008, D-011 (its "static and read-only" no longer describes this page; the main loop records the change); `build/2026-12-14-increment-2-judgment.md`, `build/2026-12-14-increment-3-analyses.md`
- Agents: executor (builder: code, tests, browser check, this doc); review rounds: 0

## Answer
Yes. `python3 prototype/ui.py` serves the page on this machine [doc: ../prototype/ui.py]. Its totals equal `analyse()` at every cut tested, and its July 2026 and whole-period figures equal the three committed analyses. An answer is a normal `reclassify` correction: in a check on U1, one given at April 2026 was in force in August 2026 and absent in March 2026 [data: runs/ui/u1/store.sqlite#corrections, since reset]. Plain-language corrections and custom views are not wired: their two sections are in the page, hidden.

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

### Figures against the committed analyses
| At cut 2026-08-31 | U1 | U2 | U3 |
|---|---|---|---|
| Income, 2026-07 | R$265,880.60 | R$134,215.86 | R$78,003.24 |
| Spending, 2026-07 | R$50,987.14 | R$108,572.96 | R$154,850.67 |
| Not explained, whole period | 21.7% | 96.5% | 86.4% |

Both rows of amounts equal the headline tables, and the shares equal the "How sure are we" sections [doc: ../analyses/u1.md] [doc: ../analyses/u2.md] [doc: ../analyses/u3.md]. The page shows July because August data stops on the 11th, 10th and 29th.

### Checks
- `cd prototype && python3 -m unittest discover -s tests`: 118 tests pass, 15 of them new.
- Read in headless Chrome at 1280 and 390 pixels wide: no element wider than the page for any user at the latest cut. The modal, a hover, an answer, four refusals and a first-month page were also looked at.
- Every page and detail response for three cuts per user was scanned: no holder word, no CPF-shaped number, no listed first name or surname taken from a person's row.

## Inconsistencies
- The word "recurring" comes from the owner's view name, but the average includes one-off payments: R$215,933.14 of U2's R$294,685.15 a month. The page says so beside the total.

## Unresolved
- "Fixas" is judged at the cut being viewed, so a commitment that has ended shows as variable in old months.
- An answer can be replaced but not withdrawn, other than with `--reset`, which drops all of them.
- The first month is marked partial by its first dated row, so a month that truly started late would be marked too.

## Review log
None yet.
