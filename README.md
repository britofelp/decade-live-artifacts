# Live cashflow analysis from Open Finance data

This prototype turns one person's raw Open Finance export into a cashflow analysis, then keeps it current month after month. A model decides what a new kind of transaction is **once**. The decision is stored, and plain code replays it on every later run.

**The four items of the brief** are indexed in [deliverables/](deliverables/README.md).

**Start with `/explore`** (http://127.0.0.1:8765/explore after starting the page, below): it is the overview of the whole project.

## See it

You need only Python 3.9 or later to run it (and [uv](https://docs.astral.sh/uv/), for the tests). From the repo root:

```sh
python3 -m cashflow.web.server     # then open http://127.0.0.1:8765
```

The exports and the three finished stores are in this repository, so the pages open at once, with Claude off. There are three, and a selector at the top puts them in Portuguese or English:

- **`/`**, the start: what this is, and where to go.
- **`/app`**, the product: one page per person and month, with cashflow, subscriptions, insights, open questions, recurring spending and transfers to people. Every figure opens to its transactions, and every transaction shows who decided its category and the bank response it came from.
- **`/explore`**, the overview to open first (http://127.0.0.1:8765/explore once the page is started): how it works, what was built and measured, the three analyses, both benchmarks, the limits, and prompts to try the product by hand.

Answer an open question in `/app` and the page recomputes. The answer holds in every later month; go back to an earlier month and it is not there yet. The page works on a copy in `storage/page/`, so the main stores never change. A button goes back to the original data, and can be undone.

To talk to the page, turn Claude on:

```sh
python3 -m cashflow.web.server --model claude     # needs the Claude Code command line, signed in
```

Ask a question and you get an answer in words, with the numbers used, the filter, a link to the transactions and what could change it. Code computes every number; Claude picks which ones and writes the sentences. A sentence with a digit that is not in those numbers is thrown away. Ask for a change or a view and you get a proposal: the transactions and totals before and after, then confirm or discard.

A first question takes two calls. The same one takes none if repeated right away or naming its subject, else one. Code always computes figures. Other words for them take one, as does a new month.

[docs/data-handling.md](docs/data-handling.md) lists what Claude is sent. Real calls stop at 7,000 or US$15 in all, shared by every command; by 2026-12-17, 6,533 calls and US$13.94 had been used, at the list price Claude Code reports (a Max plan, not billed).

## Results at a glance

It runs on all three users, over 13 monthly cuts each (2025-08-31 to 2026-08-31).

| | Result |
|---|---|
| Labelling a user's 13 months, one month at a time | 21 to 26 model calls, US$0.08 to 0.10 in total |
| Re-running a month with nothing new | 0 calls, US$0, the same ledger and analysis, byte for byte |
| Settled labels that changed without new data or a correction | 0. This is by construction: decisions are replayed, not asked again |
| Example corrections still holding three months later | 8 of 8. A script picked them from the data, among changes our operations can do, so this is the easy case |
| Requests in plain language, on a benchmark written by others | **7 of 17 done, then 8** after a fix to the name lookup. Code written by the model did 12 |
| 118 conversations, against two engines that lean on the model | **On the first 82, after two fixes, ours is level with the best:** 175 of 197 messages right in run 1, against 169 for `regenerate` (AI redoes everything) and 177 for `ai_code` (AI writes code). The fixes were shaped by those cases.<br>**On 36 about the three real users, it is clearly behind:** 129 of 222 over three runs, against 208 and 215, from a few missing kinds of correction and unstable reading of the bank's labels.<br>**It is still the cheapest,** at about a third of the cost (labelling payees beforehand not included).<br>It is the steadiest overall (101 of 113 determinism messages the same in every run) only because of the first 82, and the least steady on the 36 (19 of 29, against 25 and 25). |
| Those requests, checked again in later months | 8 of 12 right, then 12 of 14 |
| Money the analyses cannot explain, leaving out moves between own accounts | U1 44.1%, U2 97.0%, U3 88.4% |

**The three analyses:** [U1](analyses/u1.md), [U2](analyses/u2.md), [U3](analyses/u3.md). Each opens with what stands out and the open questions. How to check every figure is in its appendix. Names of people are masked.

## How it works

```
mock Open Finance server   serves the export as it looked on a given date
        |
raw store                  keeps every response exactly as received, never edited
        |
ledger                     counts each payment once; rebuilt from raw every run
        |
decisions                  your correction > stored decision > rule > Haiku > Sonnet > "unknown"
        |                  made once per payee or kind of transaction, in an append-only log
analysis                   code computes every number; a model only writes the paragraphs
```

- **Each payment is counted once.** A card bill payment shows up in the checking account and on the card. Only the purchases count.
- **A decision covers a payee or a kind of transaction**, not a single row.
- **A guess about large sums is shown as a guess.** When the model was only fairly sure and the payee's money reaches 5% of an average month's spending, the amount is "not confirmed": it leads no category, counts as unexplained, and becomes an open question.
- **A call that fails decides nothing.** The run says what was not judged, and the next one asks again.

[docs/architecture.md](docs/architecture.md) explains the parts, the database and how a figure is traced, in ten minutes. [docs/engines.md](docs/engines.md) compares this design with four others and says where ours loses. [docs/decisions.md](docs/decisions.md) has the decisions.

## Run it

**Without any data.** Invented transactions and a fake model, so it is free. Run it twice: the fake model is called only the first time.

```sh
python3 -m cashflow --user 1 --export-dir tests/fixtures --runs-root outputs/synthetic \
  --all-cuts --model fake:tests/fixtures/model_replies.json
```

**On a provided user.**

```sh
python3 -m cashflow --user 1 --all-cuts                       # everything is already decided: 0 calls
python3 -m cashflow --user 1 --report --cut 2026-08-31        # writes outputs/u1/report/analysis.md
python3 -m cashflow --user 1 --warm-check --cut 2026-08-31    # runs the month twice and compares every byte
python3 -m cashflow --user 1 --all-cuts --model claude --runs-root outputs/first-run   # from nothing: about US$0.10
```

**Correct it, then move time forward.**

```sh
for cut in 2026-04-30 2026-07-31; do
  python3 -m cashflow --user 1 --runs-root outputs/demo --cut $cut
  [ $cut = 2026-04-30 ] && python3 -m cashflow --user 1 --runs-root outputs/demo --cut $cut \
    --correct reclassify --mcc 5812 --label eating_out
done
python3 -m cashflow --user 1 --runs-root outputs/demo --trace --label eating_out --month 2026-07
```

The last command traces a July total to its rows, their bank responses and April's correction.

Tests: `uv run pytest -n auto`, one to two minutes; [tests/README.md](tests/README.md) lists the levels. [docs/running.md](docs/running.md) has the other corrections, the stores, the rebuild and the development checks.

## How each property was approached

| Property | Approach | Where it falls short |
|---|---|---|
| **Cheap re-runs** | Only payees and transaction kinds not seen before can reach the model. Paragraphs, question plans and answers are kept and used again. | Sonnet is about 90% of the labelling cost, because Haiku is unsure about half of its items. |
| **Determinism** | Decisions are replayed, never asked again. A label changes only through a new record in the log. | A wrong label is as stable as a right one, until someone corrects it. |
| **Flexibility** | Five kinds of correction, stored once and applied to past and future rows: relabel, spread, cancel, track a theme, and `view`, a custom table that changes no total. | A request that fits none of the five is refused. That is where ours loses the benchmark. |
| **Verifiability** | Every total traces to rows, decisions and the original response. | The check on the paragraphs covers digits, not meaning. |

## What was measured

Costs are the list price Claude Code reports per call, including its own overhead. They are not an API bill.

| | U1 | U2 | U3 |
|---|---|---|---|
| Transactions counted at the last cut | 3,351 | 1,781 | 3,218 |
| **First run, month by month** (13 cuts) | 24 calls, US$0.097 | 26 calls, US$0.101 | 21 calls, US$0.082 |
| Last month: transactions counted for the first time / cost | 92 / US$0 | 35 / US$0.004 | 219 / US$0 |
| **Re-run of a month** | 0 calls | 0 calls | 0 calls |
| **Cold check** (two runs from an empty store; one sample per user, taken before later counting fixes): money labelled differently | 6.9% | 0.5% | 0.3% |
| **Flips** between months | 0 | 0 | 0 |
| No category, share of money | 3.3% | 42.0% | 17.0% |
| To or from people, purpose not stated | 16.8% | 53.9% | 68.8% |
| Likely category, not confirmed | 23.9% | 1.1% | 2.6% |
| **Unexplained**, the three rows above | **44.1%** | **97.0%** | **88.4%** |

- **"Counted for the first time"** includes rows that were pending the month before. Only those the bank first sent in the last month are 89, 34 and 212.
- **Counted** leaves out pending rows, duplicates and rows that mirror another one. The bank sent 3,617, 1,836 and 4,025 account and card transactions in all, plus 4, 0 and 3 currency exchanges.
- **The cold check shows what storing decisions buys.** Asked twice from scratch, the model gives up to 6.9% of a user's money another label.
- **The last four rows leave out moves between own accounts.** Before large guesses were set apart, the unexplained share was 21.7%, 96.5% and 86.4%. U1's two largest categories rested on such guesses.

Sources: [labels, cost, stability](docs/worklog/build/2026-12-14-increment-2-judgment.md) and [reports](docs/worklog/build/2026-12-14-increment-3-analyses.md). The benchmark of 42 cases measured a version before the latest fixes and has not been run again ([docs/evaluation.md](docs/evaluation.md)).

## Corrections: what works, what breaks

**Works, once said and confirmed:** the brief's four examples (a monthly PIX is rent, spread a yearly tax, two payments cancel out, follow the dog's spending), a category nobody planned, and a table such as "groceries by month". The four examples are [tests](tests/properties/test_flexibility.py): given in March, checked in June.

**Breaks:**

- **Comparing all seven days of the week** in one question. It can give one day, weekends or weekdays.
- **Splitting one payment**, such as the dog's share of a supermarket purchase.
- **Leaving something out of a total**, such as work expenses.
- **Matching a refund to its purchase**, if the amounts differ or it should count in the month of the purchase.
- **A share of one income**, such as salary. A share is of all income.
- **Picking one payment by its date or amount** in the same sentence. It may ask which one, but often refuses ('cannot pick one payment by its amount or date yet'); on the real users' cases in the benchmark it refused every time.
- **Undoing** a spread, a cancellation, a theme or a view one by one. A label can be replaced.
- **Naming someone who is not in the data.** The request stops before anything is sent.

## How I would evaluate it

**1. Is a run correct?** *The numbers* can be checked by code: totals add up to the ledger, each payment counts once, and any total traces to bank responses. *The labels* need a person. I would label a sample by hand, weighted towards large amounts. **This has not been done**, so there is no accuracy figure for the three users.

**2. Did a re-run silently change a settled conclusion?** Run the month twice and compare every byte (`--warm-check`), then compare labels between months (`flips` in `metrics.json`). A change needs a new transaction or a correction behind it. Past totals can move when late data arrives; the report lists each one with its cause.

**3. Does a correction still hold three runs later?** Give it, run three more months, and check that its rows and new ones that match follow it, and that nothing else moved.

## Known limits

- **U2's and U3's analyses explain little.** There are two causes. For transfers to people, over half of their money, the bank gives no reason. For the money with no category, about three quarters (77% for U2, 75% for U3) went to or came from payees whose names our own filter withheld from Claude, because they may be a person's. We have not measured how many of those the names would settle ([the script](docs/worklog/research/scripts/final_review_checks.py)). One payee holds 65.8% of U2's unknown value; five answers would take U2 from 28.2% of all money unknown to 1.6%. Transfers to people need their own answers.
- **A stored label is never judged again.** Code asks when its payee's money becomes large or clearly changes in size or direction, and when a payment is over twice, or under half, what a rule you taught has covered. A slow or small change goes unseen.
- **Old pending card purchases are left out of the totals.** Some never post: U3 has 69 pending card rows, R$35,053.49, the oldest from August 2025 (U1: 31, R$5,876.90; U2: 16, R$7,418.02). The page and each report say so.
- **Reuse is exact.** Only case, accents, spaces and final punctuation are ignored, so most rewordings still take a call. Requests for a change always do.
- **Totals of past months can move.** The largest change at one cut was R$202,111.76 (U3).
- **No bank edit or deletion was simulated.**
- **Two gaps in masking** are described in [docs/data-handling.md](docs/data-handling.md), with one incident.

## Where things are

| Path | What |
|---|---|
| [`deliverables/`](deliverables/README.md) | The four items of the brief, one page each |
| [`analyses/`](analyses/) | The three generated analyses |
| [`cashflow/`](cashflow/), [`tests/`](tests/) | The code and its tests |
| [`benchmark/`](benchmark/) | Five engines, 42 cases whose answers were locked first, and the [results](benchmark/results/). 118 conversations with locked answers, [read here](docs/evaluation.md#conversations) |
| [`data/openfinance/`](data/openfinance/), [`storage/main/`](storage/main/) | The exports and one finished store per person |
| [`docs/README.md`](docs/README.md) | Index of the documents, with [every path taken or rejected](docs/worklog/video-log.md) |
