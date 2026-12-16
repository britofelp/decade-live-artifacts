# Build increment 4: a page to see and correct the analysis
- Phase: build
- Date: 2026-12-15
- Status: draft
- Question / scope: Can the owner open one page, switch person and month, see the seven views, answer an open question, and see the answer hold in later months, without touching the main runs? Can they also ask in their own words, and have what they confirm hold at no further model cost?
- Depends on: D-001, D-006, D-008, D-011 (its "static and read-only" no longer describes this page; the main loop records the change); `build/2026-12-14-increment-2-judgment.md`, `build/2026-12-14-increment-3-analyses.md`, `build/2026-12-15-increment-4-corrections.md`
- Agents: executor (builder: code, tests, browser check, this doc); review rounds: 2 (critic and verifier; fixes below)

## Answer
Yes. `python3 prototype/ui.py` serves the page on this machine [doc: ../prototype/ui.py]. Its totals equal `analyse()` at every cut tested, and its July 2026 and whole-period figures equal the three committed analyses. An answer is a normal `reclassify` correction: in a check on U1, one given at April 2026 was in force in August 2026 and absent in March 2026. With `--model claude`, the page also takes requests in plain language, sentence answers to open questions, and custom views. Each is a proposal until the person confirms it. In a check on U1, three requests confirmed at April held in July with 0 new calls and were absent in March.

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
| Cards | Last complete month against the average of the earlier complete months. The chart's average includes the last month, and its note says so. |
| Fixas | Payees the report detects as regular at this cut, loans, and card instalments. |
| Pontuais | A payment of at least 5% of the average month's spending, to a payee paid in one month only, or with no identifiable payee. |
| Variáveis | All other spending. |
| Assinaturas e débitos fixos | The report's fixed debits, plus regular spending labelled `leisure_subscriptions` whose amount varies. Broader than subscriptions, and the page says so. It also includes merchant classes, not only payees: some card rows name no merchant. At the latest cut that is two lines, R$1,835.64 of U1's R$5,182.51 a month [data: ../research/scripts/inc4_ui_check.py#classes]. |
| Monthly recurring spending | Average per month and category over the last complete months, at most 12. One-off payments are included and their share is shown. |

### How an answer works across months
- Each view is computed from an in-memory copy of the store that holds only what existed at that cut. An answer is checked by `corrections.correct` on that copy, then appended to the page's own store with that cut.
- **It covers** the rows the question lists: the payee's rows in that direction with no category, or sent to a person with no stated purpose, by any means of payment. Later rows of that payee that arrive in that state follow it. The question, the proposal and the result count the same rows.
- **It does not cover** rows that a rule or the model has settled, now or later. The question says how many the payee has and in which category. Moving them takes a request about the payee as a whole, whose proposal says how many settled rows move, from which category and for how much.
- If the person names a means or an amount, only those rows. Changing an answer moves the rows that answer decides at the month on screen, and later rows that would have followed it.
- **The rows listed are stored in the correction and keep the answer whatever is decided later**, for example when the main store is run again with the model on. If that run gives the payee a category, rows that arrive after the answer take the model's category, like any settled row; the listed ones stay with the person. A row whose id changes when the bank posts it again is followed through the ledger's links.
- An answer given with an earlier month on screen takes only the rows it listed from an answer given at a later month. Both then show as answers about that payee.
- Answers stored before they kept their rows still work, and get them, as they stood, the next time the page brings data from the main store.
- Earlier cuts do not show an answer, and the page says one exists later.
- Among the person's own corrections, the latest one that covers a row wins, whether it was given for a payee, an amount range or single rows, and even if it was given while looking at an earlier month. The proposal names the answers it replaces.
- Rows with no identifiable payee are answered as a fixed set, so later ones need a new answer. The page says this.
- New months reach the copy when the page is loaded: it is built again from the main store, and the person's own corrections, calls and proposals are appended with their months. This happens only if everything the copy took from the main store is still there unchanged. If the main store was rebuilt and the person has corrections, the old copy stays and the page says so.
- A button puts one person back to the original data. The copy with their changes is kept as a snapshot, and the same button brings it back. Only the last snapshot comes back this way: after new changes and a second reset, the older file stays on disk but the page cannot reach it, and the dialog says so. Model calls made since the reset are added to the snapshot, so their cost stays on record. The button counts only the person's own changes, not corrections that came with the main store. A snapshot goes through the same check for new months.
- An answer is refused, with the reason, if it is empty, too long, holds a document number, does not say a purpose, or names a category that does not fit the direction of the money.

### Requests in plain language
- **Off by default.** `--model none|claude|fake:<fixture>`. Only the conversation and the answer boxes can call the model, only on submit; opening the page or changing month never does. Off, the page says how to turn it on.
- **What is sent.** The request with names already replaced by pseudonyms, the last month, a list of payees (masked name, direction, type, category, number of rows), and the category and type names. No transaction amount or date. A category the person made goes as an opaque ref (C1, C2), never by name. The engine and its privacy gate are those of `corrections.propose` [doc: 2026-12-15-increment-4-corrections.md].
- **A category name needs no model.** An exact category, or a name the person created before, applies at once. Any other text is a proposal. With the model off it creates nothing; the page offers the typed text as a new category only as an explicit choice, and not if the local check reads a name in it. Such a name is refused as a category too.
- **An answer stays on its question.** `corrections.propose(..., about=)` lists only that payee to the model and builds the correction from the question, not from the reply, so the result cannot land on another payee even if the text names one. Requests without `about` send the same prompt as before.
- **The person named binds the reply.** If the request names a payee, or one was picked in "which one?", a reply that points at anyone else is refused, for every operation. A theme about a named payee holds that payee only; other words or codes in the reply are dropped.
- **What is shown before confirming.** The filter of a view, or the words and codes of a theme, written from the stored definition and not from the model's title; the direction of the money; and any earlier answer it replaces. A category that does not fit the direction is refused.
- **A preview can go stale.** If any correction was stored since, confirming applies nothing: the page shows a new preview, with no model call, and asks again.
- **Where it is kept.** The engine runs on the copy that stops at the month shown. The call, its prompt and cost, and the proposal are then written to the page's own store with that cut, also when the reply is refused. Confirming appends the correction at the proposal's cut, whatever is on screen by then. Each proposal carries a token tied to the person's data, so it cannot be confirmed for someone else or twice.
- **While a call is out** the page still answers. A second request is refused until the first one returns.
- **Views** are stored as typed definitions and recomputed at each cut by `analysis.view`, so they survive a restart. Each opens to its transactions. The language is fixed: filters on direction, category, payee, words, card code, payment type, amount and months; one grouping; a sum, a count, an average per transaction, or a share of income or spending. It cannot do money in minus money out, exclusions, OR across fields, days or weeks, rolling averages, two-way tables, or a refund set against its purchase.

### The conversation

The conversation section takes questions and changes in one box. A change is a proposal, as before. A question changes nothing.

1. **Plan, first call.** The model returns a filter (the same checked language as a view) and names from a fixed list of facts. If the model gives up, or returns an invalid plan, code picks the nearest facts and says what they are. A bare refusal is left for questions that are not about the person's money.
2. **Facts, by code.** Totals by month, averages of all complete and of recent months, highest and lowest month, change, stable months, largest payees, transactions and categories, share, open instalments, projection.
3. **Words, second call.** The model gets the masked question and those facts only. The text must pass the digit check of the report, adapted to Brazilian number format. After two failures code writes the sentence. Names of facts say whether a figure is a sum or an amount per month, and a text that swaps the two is rejected. A ranking must give all five entries. Each rejection is stored with its reason beside the reply.

- **The conversation knows what the page knows.** `picture.py` calls the functions that fill the page, so figures cannot differ: overview, income minus spending by month, one-off against fixed and variable spending, subscriptions, average month, categories above average, bank costs, unexplained money, and the person's own changes. A filter may cover money in and money out at once.
- **One-off** has a stated rule: the payee was paid in one of the months covered only, or the bank does not identify it, and the value is at least 5% of an average month. The answer adds that this does not promise it will not happen again.
- **One month counts only if it was named,** in the message or in the one it follows up on. Code drops a month the model chose by itself, and the filter line is written from what was counted.
- **Each part of a question has main figures.** If the text has none of them, code adds its own sentence for that part.
- **What the data lacks is a closed list** (`picture.MISSING`): balances and limits, investment values, the purpose of some transfers, anything after the last day. A text that calls anything else missing is rejected. The check reads common phrasings, so an unusual one could pass.
- **Names.** A capital on the first word is no sign of a name. A name that matches nobody is masked and the question goes on; only a change to that payee is blocked. People see their own words as typed, and prompts get the masked form only. Messages stored earlier keep their old form.
- **The question set** has 52 questions in `prototype/tests/chat_questions.py`. With a fake model that picks the right facts, all 52 reach them on the three people. `docs/research/scripts/chat_questions_check.py` scores the real model: 54 calls to plan, more with `--words`. On 2026-12-15 the main loop ran it on one person: 48 of 52 right by the model alone, 51 after the code. The missed one is fixed. With `--words` it also prints every rejected reply and why.
- **The period is always a fact,** with the first and last day of data when an end month is incomplete. A text that calls the period unknown is rejected. So is one that gives the 10% rule as the variation: the measured spread is sent and shown.
- **A question in several parts** is answered for the parts that can be. A wish to spend less brings figures computed in `picture.py`: subscriptions and fixed debits, the average month, categories at least 20% and R$100 above their own average, and bank fees, interest and exchange tax. Exchange tax recognised only by the size of the value is listed apart. One sentence written by code says the choice is the person's, and a text with words such as cut or cancel is rejected. If the model declines such a question, code builds the plan itself; "there" means the category asked about before. Investment and purchase advice is declined, with the overview beside it.
- **Transfers to people** ranked in an answer always come with a sentence that the bank does not give the purpose, and a link to the open questions.
- **Projection.** The average of the recent months that are within 10% of each other, times the months ahead. It needs three such complete months; otherwise it is withheld with the reason. Months with missing days never enter an average.
- **Trend.** A monthly view can be stored with `display: "trend"`: real months as bars, the recent average as a line, the projection as dashed outlines. Views stored before have no such field and are unchanged. An answer suggests one view, saved only if confirmed.
- **One thread per person,** in the page's own store, each message with its month. An answer is stored as shown, and says so if corrections changed since. The latest three exchanges show; older ones open in place.
- **Follow-ups** send the last four requests, masked, up to 300 characters each, with the filter each led to. No earlier answer is sent, so none can be the source of a number. An earlier request that now reads as holding a name is left out.
- **Putting a person back to the original data** sets the conversation aside too, and undoing that brings it back; what was said in between stays. Clearing the conversation keeps corrections and the record of calls.
- **What it does not catch:** the check covers digits, not meaning. A right number beside the wrong month would pass; the numbers used are listed under each answer for that reason.

**Checked with the real model** on U1 at August 2026, seven messages, two of them follow-ups, against sums made without the code that answers [data: ../research/scripts/inc4_chat_check.py]. Six were right: education by month, with a 12-month projection of R$63,465.84 from four stable months; eating out, projection withheld; the largest payees of July and of June; advice, declined; groceries, 4.3% of spending. In one of them, for July, the text skipped the fourth payee, a masked business, though the list under it had it; the prompt now forbids that. The instalments answer was wrong: the model added a payment type, so it counted 51 of 52 purchases and R$46,039.95 of R$46,535.75. Code now ignores a type there. Asked again, the model left the filter empty and was refused; code now fills it in. Both fixes are covered by tests with a fake model, and were not tried again with the real one: 14 of the 15 calls allowed were used. The same goes for the period, spread and spending-less rules above, added after the owner's first questions.

## Real check on U1 (separate store, Haiku)
| Request at 2026-04 | Result at 2026-04 | At 2026-07, 0 new calls | At 2026-03 |
|---|---|---|---|
| Named person, transfers are music lessons | education, 12 rows | 15 rows | absent |
| Restaurant spending by month | view, 9 months, 244 rows | 12 months, 329 rows | absent |
| "It is my rent" on an open question | housing, 12 rows | 13 rows | absent |

Command: `python3 docs/research/scripts/inc4_ui_check.py --ui-root <empty dir> --model claude`; without `--model claude` the replies are fixed and free, and the counts are the same [data: ../research/scripts/inc4_ui_check.py#requests]. Last run 2026-12-15, after the review fixes: 3 calls, US$0.0024 (221 to 224 in the shared budget). An earlier run made 5 calls, US$0.005.

### One payee, several means of payment
| At the latest cut | U1 | U2 | U3 |
|---|---|---|---|
| Open payees and directions | 104 | 128 | 73 |
| Paid by more than one means | 1 | 4 | 5 |
| Payees asked about twice | 0 | 0 | 0 |

In U3, an answer given in December 2025, when the payee had been paid by one means only, covers the 16 rows by 2 means that were still open in August 2026. In U2, one given in October 2025 covers 29 open rows by 5 means. Neither payee has settled rows; one that does keeps them, as below [data: ../research/scripts/inc4_ui_check.py#payees].

### What an answer moves
| Person, month | Questions answered | Payees with settled rows too | Their settled rows | Rows listed | Rows moved | Settled rows moved, then and at the latest month |
|---|---|---|---|---|---|---|
| U1, 2026-04 | 86 | 4 | 26 | 187 | 187 | 0 |
| U1, 2026-08 | 114 | 5 | 40 | 265 | 265 | 0 |
| U2, 2026-04 | 111 | 3 | 259 | 266 | 266 | 0 |
| U2, 2026-08 | 139 | 3 | 356 | 367 | 367 | 0 |
| U3, 2026-04 | 198 | 2 | 16 | 462 | 462 | 0 |
| U3, 2026-08 | 237 | 2 | 62 | 674 | 674 | 0 |

Every payee and direction with open rows was answered on its own copy, with no model; the page itself asks about the ten largest. The rows moved were exactly the rows listed. Two more cases were simulated on each question: a later model run that gives the payee a category, and an answer at the latest month followed by one at April. No listed row lost its answer and no unlisted row moved. Three rows of U3 answered at April are no longer counted in August, because the ledger has since matched them to card bills [data: ../research/scripts/inc4_answer_scope.py]. Command: `python3 docs/research/scripts/inc4_answer_scope.py`, about half an hour.

### Figures against the committed analyses
| At cut 2026-08-31 | U1 | U2 | U3 |
|---|---|---|---|
| Income, 2026-07 | R$265,880.60 | R$134,215.86 | R$78,003.24 |
| Spending, 2026-07 | R$50,987.14 | R$108,572.96 | R$154,850.67 |
| Not explained, whole period | 21.7% | 96.5% | 86.4% |

Both rows of amounts equal the headline tables, and the shares equal the "How sure are we" sections [doc: ../analyses/u1.md] [doc: ../analyses/u2.md] [doc: ../analyses/u3.md]. The page shows July because August data stops on the 11th, 10th and 29th.

### Checks
- `cd prototype && python3 -m unittest discover -s tests`: 214 tests pass (2026-12-15). The tests of requests use a fake model: fixed payee, a name absent from stored prompts, every candidate question, double submit, confirming after a month change, restart, main store unchanged.
- Read in headless Chrome at 1280 and 390 pixels wide: no element wider than the page for any user at the latest cut. The modal, a hover, an answer, four refusals and a first-month page were also looked at.
- After the review fixes, the new-month, stale-preview, filter, name and direction cases were repeated in headless Chrome on copies of the real stores, with a fake model.
- Every page and detail response for three cuts per user was scanned: no holder word, no CPF-shaped number, no listed first name or surname taken from a person's row.

## Inconsistencies
- The word "recurring" comes from the owner's view name, but the average includes one-off payments: R$208,366.25 of U2's R$294,685.15 a month (R$215,933.14 before the correction of one-off payments in `2026-12-15-increment-10-chat.md`). The page says so beside the total.

## Unresolved
- A pending proposal is lost when the page is reloaded; the request must be sent again. It stays in the store as pending.
- A confirmed request, like an answer, can be replaced but not withdrawn.
- The candidate question ("which one?") was tested with a fake engine reply on the page, not with a real person's name.
- "Fixas" is judged at the cut being viewed, so a commitment that has ended shows as variable in old months.
- Spreads, themes and views about a payee still follow one means of payment. The text names it.
- A name that is on no list and on no row, typed in lower case, looks like an ordinary word. It is accepted in a new category, and it is sent if it is typed in a request. Once it is part of a category, its unusual words are masked in later requests, at any month; the request that first uses it is not protected.
- An answer can be replaced but not withdrawn alone. The button puts back all of a person's changes at once, with undo; `--reset` drops everyone's for good.
- The first month is marked partial by its first dated row, so a month that truly started late would be marked too.

## Review log
| Round | Finding | Severity | Fix |
|---|---|---|---|
| 1 | An answer lapsed when the same payee was paid by another means | major | Keyed by payee and direction |
| 1 | A new category could carry a name into later prompts | major | Local name check; sent as an opaque ref |
| 1 | A view's or theme's real filter was not shown | major | Written from the stored definition, in the proposal and in the list |
| 1 | A stale preview could be confirmed, over a newer answer | major | New preview, nothing applied |
| 1 | New months never reached the page | major | Brought in on load, or said to be unsafe |
| 1 | Money in could be labelled as an expense | major | Direction check on every relabel |
| 1 | A reply could point at someone other than the person named | major | Refused for every operation |
| 1 | Spread text, theme total, two averages, section text, docstring, phone header | minor | Corrected |
| 2 | An answer moved settled rows of the same payee without saying so | blocker | Covers open rows only; settled ones move through a proposal that counts them |
| 2 | An earlier correction by amount beat a later one for the whole payee | major | The latest correction covering a row wins |
| 3 | A later model run on the main store took rows out of an answer | major | The correction stores the rows it covered, and they stay |
| 3 | An answer at an earlier month moved rows its question never listed | major | Only the listed rows move; a later answer keeps its other rows |
| 2 | Corrections that came with the main store were counted as the person's, which blocked undo | major | Only the person's own are counted |
| 2 | Themes about a named payee could include others; undo dropped call records; only the last reset can be undone; privacy wording too strong | minor | Limited; kept; said in the dialog and here; corrected |
