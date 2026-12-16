# Live cashflow analysis from Open Finance data

This prototype turns one person's raw Open Finance export into a cashflow analysis, then keeps it current month after month. A model decides what a new kind of transaction is **once**. The decision is stored, and plain code replays it on every later run.

It runs on all three users, over 13 monthly cuts each (2025-08-31 to 2026-08-31).

| | Result |
|---|---|
| Labelling a user's 13 months, one month at a time | 21 to 26 model calls, US$0.08 to 0.10 in total |
| Re-running a month with nothing new | 0 calls, US$0, byte-identical output |
| Settled labels that changed without new data or a correction | 0 |
| Example corrections still holding three months later | 8 of 8 |
| Weakest result | U2's analysis explains very little: leaving out moves between their own accounts, 96.5% of the money is either `unknown` or went to or from people for no stated reason. Five answers from the person would settle 94% of the unknown part |

**The three analyses:** [U1](analyses/u1.md), [U2](analyses/u2.md), [U3](analyses/u3.md). Names of people are masked.

## See it

You need Python 3.9 or later, and nothing else. Run this from the repo root:

```sh
python3 -m cashflow.web.server     # then open http://127.0.0.1:8765
```

It opens three pages: the start, the product at `/app`, and five ways of doing this compared at `/explore`, with the benchmark's results. They are in English or Portuguese.

`/app` has one page per person and month: cashflow, income against spending, subscriptions, insights, open questions, recurring spending and transfers to people. Switch person and month at the top. Every figure opens to its transactions, and every transaction shows who decided its category (a rule, the model or you) and the bank response it came from.

Answer an open question and the page recomputes. The answer covers the transactions listed and later ones from the same payee that arrive unexplained; what already has a category stays. It holds in every later month; go back to an earlier month and it is not there yet. The page runs on your machine only and works on a copy in `storage/page/`, so the main stores never change (a button puts one person back to the original data, and can be undone; `--reset` starts every copy again for good). Months you run later are added to it when the page loads. The exports and the three finished stores are in this repository, so the pages open at once, with Claude off.

To talk to the page or answer in a sentence, turn Claude on:

```sh
python3 -m cashflow.web.server --model claude     # needs the Claude Code command line, signed in
```

Ask a question and you get an answer in words, with the numbers used, the filter, a link to the transactions and what could change it. Code computes every number; Claude picks which ones and writes the sentences, and a sentence with a digit that is not in those numbers is thrown away. A projection is only the recent average carried on, and is withheld when the months vary too much. Ask for a change or a view and you get a proposal: the transactions and totals before and after, then confirm or discard. There is one conversation per person; it is kept, and follow-ups like "and in June?" work.

Claude is off by default, and is called only when you send a message or answer a question in a sentence. It gets your text and up to four of your earlier requests, with people's names replaced by pseudonyms, plus a list of payees (people masked, companies by name), your saved views, categories and transaction types. To word an answer, it also gets the figures code computed for it. Those are exact amounts, and can include single transactions. [What Claude sees](#where-the-data-goes) has the details. What you confirm is recomputed in later months without another call. Calls count against the same limit as the runs (1,200 calls, US$12).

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

- **Time is simulated.** The server shows only what existed at each month end. Pending card rows appear first as pending, then as posted.
- **Each payment is counted once.** A card bill payment shows up in the checking account and on the card. The purchases on that bill are already counted, so the payment is not.
- **A decision covers a payee or a kind of transaction**, not a single row. The next payment to the same place costs nothing.
- **The model never writes a number of its own.** A paragraph is accepted only if every digit in it is one of the numbers the code computed.

[docs/architecture.md](docs/architecture.md) explains the parts, the database and how a figure is traced, in ten minutes. [docs/engines.md](docs/engines.md) compares this design with four others, from fixed rules to pure AI, and says where ours loses. The code is in [`cashflow/`](cashflow/). The decisions behind it are in [docs/decisions.md](docs/decisions.md).

## Run it

You need Python 3.9 or later. There is nothing to install. Run everything from the repo root.

**1. Try it without any data.** This small demo uses invented transactions and a fake model, so it is free.

```sh
python3 -m cashflow --user 1 --export-dir tests/fixtures --runs-root outputs/synthetic \
  --all-cuts --model fake:tests/fixtures/model_replies.json
```

Run it twice. The fake model is called in the first run and not in the second. `--runs-root` keeps this demo's store and results in a folder of its own.

The tests use invented data too. They need [uv](https://docs.astral.sh/uv/), which fetches pytest on first use:

```sh
uv run pytest -n auto     # a few seconds
```

**2. Look at the data.** The three exports are mocked data, committed as they were delivered:

```
data/openfinance/openfinance-1/connection_raw_snapshot/br:openfinance:connection/<uuid>/<uuid>/
    accounts.json  credit_cards.json  credit_operations.json  customer_data.json  exchanges.json
data/openfinance/openfinance-2/...    (U2)
data/openfinance/openfinance-3/...    (U3)
```

The folder names contain `:`, which Windows does not allow: use WSL there.

Each person also has a finished store in `storage/main/`: 13 months of bank replies, decisions and report paragraphs. A normal run never changes it. The first one copies it to `storage/work/`, and works there. To start again from the committed store, delete the copy.

**3. Re-run the months, then do a first run.**

```sh
python3 -m cashflow --user 1 --all-cuts                  # everything is already decided: 0 calls
python3 -m cashflow --user 1 --all-cuts --model claude --runs-root outputs/first-run   # from an empty store: about US$0.10
```

`--model claude` calls Claude through a logged-in [Claude Code](https://claude.com/claude-code) command line, not an API key. It stops at 1,200 calls or US$12. `--model none` is the default and is free: rules and stored decisions still apply, and everything else stays `unknown`. From an empty store that leaves 18.8% of U1's money unknown, against 2.1% with the model.

An empty store should start with `--all-cuts`. A first sync reaches back only 12 months, so starting at the last cut misses the first month's rows.

**4. Write the report.** The month must already have been run.

```sh
python3 -m cashflow --user 1 --report --cut 2026-08-31   # paragraphs already written are reused; new ones need --model claude
```

Output goes to `outputs/u1/report/analysis.md` and `.html`. `outputs/` is git-ignored and created on the first run. Each month also gets a page with its ledger and decisions, such as `outputs/u1/cut-2026-08-31/index.html`.

The two checks behind the report's stability figures are in the author's `outputs/`, so a report made on a fresh clone leaves them out. The committed analyses have them.

After a change to the ledger code, rebuild the three main stores at once. It counts the model calls first, on a throwaway copy, and stops if they are more than `--limit`:

```bash
python3 -m cashflow.rebuild --limit 8                  # count only: no call, nothing changed
python3 -m cashflow.rebuild --limit 8 --model claude   # back up to storage/backup-<time>/, count, rebuild
```

Stored decisions and cached paragraphs are reused. If it stops halfway, run it again: it keeps what was already answered. To undo it, copy the two folders in the backup over `storage/` and `outputs/`. The committed analyses are copies: after a rebuild, copy each `outputs/u<N>/report/analysis.md` to `analyses/u<N>.md`.

**5. Correct it, then move time forward.** This uses its own folder, so it does not touch the stores above.

```sh
python3 -m cashflow --user 1 --runs-root outputs/correction-demo --cut 2026-04-30
python3 -m cashflow --user 1 --runs-root outputs/correction-demo --cut 2026-04-30 \
  --correct reclassify --mcc 5812 --label eating_out
for cut in 2026-04-30 2026-05-31 2026-06-30 2026-07-31; do
  python3 -m cashflow --user 1 --runs-root outputs/correction-demo --cut $cut
done
python3 -m cashflow --user 1 --runs-root outputs/correction-demo --trace --label eating_out --month 2026-07
```

The last command traces a July total to its rows, the bank response each row came from, and the correction given in April.

Other corrections:

```sh
--correct reclassify --payee "<name>" --type PIX --label rent     # a monthly PIX to a person is rent
--correct spread --tx <ledger key> --months 12                    # spread an annual tax bill
--correct cancel --tx <ledger key> --tx <ledger key>              # two transactions cancel out
--correct track --theme dog --mcc 0742,5995                       # start tracking the dog
```

Each also needs `--user` and `--cut` (the latest month run). Ledger keys come from `--trace`. Run the month again to apply the correction.

A fifth kind, `view`, is a table you ask for, such as "spending on groceries by month". It has a filter, a grouping and a measure, is recomputed every month, and never changes a total. It is proposed only from plain language, on the page or with the command below.

In plain language, with a model: `--correct-text "<your words>" --model claude` prints a proposed correction, and `--confirm <id>` stores it.

**6. Check determinism.**

```sh
python3 -m cashflow --user 1 --warm-check --cut 2026-08-31    # runs the month twice and compares every byte
```

## How each property was approached

| Property | Approach | Where it falls short |
|---|---|---|
| **Cheap re-runs** | Only payees and transaction kinds not seen before can reach the model. Paragraphs are cached until their numbers change. | Sonnet is about 90% of the cost, because Haiku is unsure about half of its items. |
| **Determinism** | Decisions are replayed, never asked again. A label changes only through a new record in the log. | A wrong label is as stable as a right one, until someone corrects it. |
| **Flexibility** | Five kinds of correction, stored once and applied to past and future rows: relabel, spread, cancel, track a theme, and `view`, a custom table that changes no total. New labels and themes are allowed. | A request that fits none of the five is refused. |
| **Verifiability** | Raw responses are kept unchanged. Every total traces to rows, decisions and the original response. | The check on the paragraphs covers digits, not meaning. |

And the task requirements:

- **It runs, and takes a position:** use the model for judgment and code for everything repeated.
- **Each run takes in new data and updates the analysis.** A run asks the server only for recent data, with a few days of overlap.
- **Ambiguous transactions get a policy.** If neither model is confident, the label is `unknown`, and the report shows how much money that covers and which five answers would explain the most. Money sent to people is listed apart, as "purpose not stated".
- **Corrections arrive as text or as a command** and are not repeated by the person.
- **Time is simulated** with 13 monthly cuts per user.

## What was measured

Costs are the list price Claude Code reports per call, including its own overhead. They are not an API bill.

| | U1 | U2 | U3 |
|---|---|---|---|
| Transactions counted at the last cut | 3,351 | 1,781 | 3,218 |
| **First run, whole history at once** | 5 calls, US$0.063 | 4 calls, US$0.066 | 5 calls, US$0.057 |
| **First run, month by month** (13 cuts) | 24 calls, US$0.097 | 26 calls, US$0.101 | 21 calls, US$0.082 |
| Most expensive month | US$0.012 | US$0.015 | US$0.024 |
| Last month (new counted transactions / cost) | 92 / US$0 | 35 / US$0.004 | 219 / US$0 |
| **Re-run of a month** | 0 calls | 0 calls | 0 calls |
| Report paragraphs, first run / re-run | US$0.011 / US$0 | US$0.011 / US$0 | US$0.011 / US$0 |
| **Warm check** (same stored decisions) | identical | identical | identical |
| **Cold check** (two runs, each from an empty store, against each other): rows labelled differently | 24 of 3,329 | 40 of 1,673 | 11 of 3,806 |
| Cold check: share of money labelled differently | 6.9% | 0.5% | 0.3% |
| Each cold run against the stored labels: share of money labelled differently | 10.9% and 4.5% | 0.8% and 1.1% | 1.5% and 1.2% |
| **Flips** between months | 0 | 0 | 0 |
| **Unknown**, share of money | 2.1% | 28.2% | 8.4% |
| To or from people, purpose not stated, share of money | 10.6% | 36.3% | 34.0% |
| **Unexplained, excluding internal moves** (the two rows above, as a share of money that is not a move between the person's own accounts) | 21.7% | 96.5% | 86.4% |

How to read it:

- **Cost follows what is new.** The last month added 92 counted transactions for U1 and cost nothing, because no new payee needed the model.
- **Counted** leaves out pending rows, duplicates and rows that mirror another one, such as a card bill payment. The bank sent more records than that: 3,617, 1,836 and 4,025 in all, and 315, 63 and 343 in the last month.
- **The cold check shows what storing decisions buys.** Asked twice from scratch, the model gives up to 6.9% of a user's money a different label the second time. With stored decisions, nothing moves.
- **One payee explains most of that 6.9%.** Three transfers to the same payee are 60% of the disputed money and 86% of U1's transport category. One cold run put them under trips. The other, like the report, called them transport.
- **Zero flips is by design**, since decisions are replayed. U3 had one label change, on an item that also received a new transaction.
- **Most of U2 and U3 is unexplained.** Unknown alone is 3.6%, 42.3% and 17.1% of the money that is not an internal move. Transfers to or from people are 18.1%, 54.3% and 69.2%. The bank names the person but not the reason.
- **Warm checks on all three users used a fake model** that counts calls: one in the first run, none in the second. The check with Claude, on U1, had nothing new to ask.

Sources: [increment 2](docs/worklog/build/2026-12-14-increment-2-judgment.md) (labels, cost, stability), [increment 3](docs/worklog/build/2026-12-14-increment-3-analyses.md) (report). The per-run records are in the author's `outputs/`, which is not committed.

The benchmark measured an earlier version. The three bugs it found are fixed, and two features came after it: ranges of days, and asking back. It has not been run again (`docs/evaluation.md`).

## Corrections: what holds, what breaks

Eight example corrections were chosen by a script, not by a person. Each was given at 2026-04-30 and checked three cuts later; all eight held. They are left out of the main numbers in the analyses, and an appendix shows what each one changes.

| Example | U1 | U2 | U3 |
|---|---|---|---|
| A monthly PIX to a person is rent | yes, new months included | yes | no candidate found |
| Spread a tax bill over 12 months | yes | not tried | not tried |
| Two transactions cancel out | yes | yes | yes |
| Track spending on the dog | yes | yes | not tried |

These would defeat the current design:

- **Splitting one payment**, such as the dog's share of a supermarket purchase. The data has one amount and no items.
- **Cancelling two different amounts**, such as a partial refund. It is refused.
- **Undoing** a spread, a cancellation, a theme or a view. A label can be replaced, but these four cannot be undone one by one yet.
- **Changing the report itself**, such as a new section or another way of counting. The report's structure is code.
- **Naming someone who is not in the data, in plain-language text.** A name that matches a payee is swapped for its pseudonym before anything is sent. A name that matches nobody stops the request. The typed command never calls Claude.
- **In plain-language text, a small payee you only hint at.** Claude gets the 150 largest payees by value, plus those the request names or whose words it uses.

A refused correction changes nothing and says why.

## How I would evaluate it

**1. Is a run correct?** There are two separate questions.

- *Are the numbers right?* Code can check this. Category totals must add up to the ledger (`reconciles_with_ledger` in `analysis.json`), each payment must count once, and any total must trace to bank responses. Tests with invented data cover the counting rules.
- *Are the labels right?* This needs a person. I would label a sample by hand, weighted towards large amounts, and report accuracy by money as well as by row. I would score `unknown` separately from wrong, because a wrong guess costs more. **This has not been done**, so the prototype has no accuracy figure.

**2. Did a re-run silently change a settled conclusion?** Run the same month twice and compare every byte (`--warm-check`). Then compare labels between consecutive months (`flips` in `metrics.json`). A change is allowed only with a new transaction or a correction behind it, and the append-only log records which. Any other change fails. Totals of past months can still move when late data arrives, so the report lists each one with its cause.

**3. Does a correction still hold three runs later?** Give it at month *k*, run three more months, and check that the corrected rows, and new rows that match, still follow it. Also check that nothing else moved. Step 5 above does the first part by hand. The eight example corrections were checked this way.

The design makes this possible because judgment is data. Each decision is a stored record with a date, an author and a reason, so a test can compare it, trace it or replay it.

## Where the data goes

The exports are mocked. Masking names is a feature of the product, so it is built as if they were not.

**What Claude sees.** The product calls it in four places:

| Call | What is sent |
|---|---|
| Label a payee | Transaction type, direction, merchant code, an amount range, how many rows and how often, and the bank's description if it passes the filter |
| Write a report paragraph | Exact totals, counts, shares, months and category names, including any you made. No payee names and no list of transactions |
| Read a request in plain language | Your text with names swapped for pseudonyms, and a list of payees with type, direction, category and number of rows. On the page, also earlier requests and saved views |
| Word an answer in the chat | Your question, up to two earlier ones, and the exact amounts code computed for it. These can include single transactions and the largest payees, with people masked |

- **Withheld:** names of people, anything that might be one, the account holder's details, account numbers, transaction ids and the bank's raw replies. Those payees appear as "Person A" or "Business A". Names the filter recognises as companies are sent.
- **Digits:** any word with a digit is dropped from a bank description. In your own text, a number that looks like a CPF stops the request, and other numbers, such as an amount, are sent.
- **A last check** runs on the text before every label, request and answer call, and stops the call if a listed name or a CPF-like number is still there.
- **The comparison of approaches** (`cashflow/engines/engines.py`, not part of the product) sends more, because some approaches need it: transactions with their amounts and dates, with people masked the same way.

**While building this**, Claude Code agents read the exports. Any other provider or web tool gets a text only if it first passes a [privacy check](docs/worklog/process/scripts/privacy_gate.py). The exports and the stores are committed because the data is mocked, and only to a private repository ([D-014](docs/decisions.md)).

**One incident.** The mocked account holder's name for U1 got past the filter, because it was part of a company-style description. It was in 3 distinct prompts, sent 5 times in all, only to Anthropic. The holder's details are now masked before any prompt is built, and the stored copies of those prompts were blanked. A later scan found no holder values in the prompts or pages of the main runs.

**Two gaps remain.** A sole trader whose name looks like a company's, and who is not known from elsewhere in the data, could still be sent. So could a name typed in lower case that is in no list and on no transaction.

## Known limits

- **U2's and U3's analyses explain little.** Leaving out internal moves, 96.5% of U2's money and 86.4% of U3's has no stated purpose (21.7% for U1). Part of it is `unknown`, and the other part moved to or from people.
- **A few answers would fix most of the unknown part.** One payee holds 65.8% of U2's unknown value: answering that one question takes U2 from 28.2% unknown to 9.7%. Five answers would take U1 from 2.1% to 0.7%, U2 to 1.6% and U3 from 8.4% to 1.5%. Each report lists its five, with the command to run. Transfers to people need their own answers, one person at a time.
- **Unknown money and withheld names go together.** Rows whose name was withheld hold 62.6% (U1), 76.6% (U2) and 75.4% (U3) of the unknown value. That is an association, not a proven cause. I have not tested whether sending the names would settle them.
- **A stored `unknown` is never asked again**, even when later months add evidence. A stored label changes in only two ways: the person corrects it, or the bank marks that payee as the account holder, which makes it a move between own accounts.
- **No accuracy figure.** Nobody has labelled a sample to compare against.
- **The cold check is one sample per user.** It starts at the last cut, and a first sync reaches back only 12 months, so it misses some rows from the first month (27 for U1, 108 for U2, 39 for U3). U1's and U3's checks also ran before later fixes to duplicate counting.
- **Totals of past months can move.** The largest change at one cut was R$202,111.76 (U3). The report lists these changes, but does not mark recent months as provisional.
- **The last fixes were not reviewed again.** They answer the [final review](docs/worklog/verification/2026-12-15-submission.md): the list of answers, the shares above, the cold-check wording, instalment plans whose date moves each month, and traces for loan and exchange rows. The tests pass, and they changed no total in the three analyses. A later fix did: five overdraft charges were counted twice, so U1's spending fell by R$10.12 when its analysis was rebuilt on 2026-12-16.
- **Paragraph checks cover digits, not meaning.** A correct number described wrongly would pass.
- **Updates come only from dates inside one export**, such as pending rows that post later. No bank edit or deletion was simulated.
- **Some sources named in `analyses/` are files in `outputs/`**, which is not committed. The trace commands do work on a fresh clone, because the stores are.

## Working on the code

The checks use [uv](https://docs.astral.sh/uv/), which installs the pinned tools into `.venv` on first use. The project itself needs none of them.

```sh
uv sync                         # once: ruff, mypy, pytest, at the versions in uv.lock
uv run ruff check               # lint
uv run ruff format              # format; add --check to only look
uv run mypy                     # types
uv run pytest -n auto           # tests, a few seconds
uv run pytest -n auto --cov     # tests with coverage
```

GitHub runs the same checks on every pull request, on Python 3.9 and 3.13. They need no bank data and no Claude. Files not yet formatted, linted or typed are listed by name in `pyproject.toml`; take a file off the list when you clean it up.

## Where things are

| Path | What |
|---|---|
| [`analyses/`](analyses/) | The three generated analyses |
| [`cashflow/`](cashflow/) | The code |
| [`tests/`](tests/) | Its tests, on invented data |
| [`benchmark/`](benchmark/) | Five engines, 42 cases whose answers were locked first, and the [results](benchmark/results/) |
| [`data/openfinance/`](data/openfinance/) | The three exports |
| [`storage/main/`](storage/main/) | One finished store per person |
| `outputs/` | What runs write. Not committed. `engines/` and `benchmark/` there hold model replies that were paid for: do not delete them |
| [`docs/worklog/video-log.md`](docs/worklog/video-log.md) | Every path taken or rejected, with the reason |
| [`docs/worklog/build/`](docs/worklog/build/) | What was built and measured, with open problems |
| [`docs/README.md`](docs/README.md) | Index of all the documents |
