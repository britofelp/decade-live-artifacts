# Architecture

For a reviewer with ten minutes. Checked against the code on 2026-12-16. This is a prototype that runs on one machine, with Python's standard library and one SQLite file per person. How to run it is in the [README](../README.md).

## 1. The idea

Code owns the facts and the maths: what was paid, what counts once, and every total. Claude only interprets, such as deciding what a payee is, and it is asked once per payee or kind of transaction, not once per run. Each answer is saved as a record with its author, date and reason, so it can be checked, replayed or corrected.

## 2. The parts

Claude is called only in the four orange boxes. Everything else is code.

```mermaid
flowchart TD
    EXP["Open Finance exports<br/>data/openfinance/"] --> BANK["Simulated bank server<br/>ofb_mock/server.py<br/>shows only what existed on a date"]
    BANK -->|"HTTP, recent dates only"| SYNC["Sync<br/>sync.py"]
    SYNC --> RAW[("Raw store<br/>every reply, byte for byte")]
    RAW --> LED["Ledger<br/>ledger.py<br/>counts each payment once"]
    LED --> DEC["Decisions<br/>judgment.py<br/>replay stored ones, then rules"]
    DEC -->|"payees no rule settles"| AI1["CLAUDE 1: label them<br/>Haiku, then Sonnet if unsure"]
    AI1 --> LOG[("Decision log<br/>append-only")]
    DEC <--> LOG
    DEC --> ANA["Analysis<br/>analysis.py<br/>every total"]
    ANA --> REP["Report<br/>report.py"]
    ANA --> PAGE["Page and chat<br/>server.py"]
    REP -->|"totals"| AI2["CLAUDE 2: write paragraphs<br/>Haiku or Sonnet"]
    AI2 -->|"numbers checked by code"| REP
    PAGE -->|"typed request, names masked"| AI3["CLAUDE 3: turn it into one operation<br/>corrections.py, Haiku"]
    AI3 -->|"answers a question"| AI4["CLAUDE 4: word the answer<br/>questions.py, Haiku"]
    AI4 -->|"numbers checked by code"| PAGE
    AI3 -->|"correction, once the person confirms"| LOG
    classDef ai fill:#ffd8a8,stroke:#d9480f,color:#000
    class AI1,AI2,AI3,AI4 ai
```

File names are under `cashflow/`, one folder per step: `ingest`, `decide`, `analyse`, `chat`, `web`, and `engines` for the comparison. Two details the diagram leaves out:

- The page works on its own copy of each person's store, in `storage/page/`. A normal run works on `storage/work/`, copied from the committed store in `storage/main/`. Only `rebuild.py` changes the committed ones.
- `engines/compare.py` compares this design with others. Its prompts are an experiment, not part of the product ([how it was built](worklog/build/2026-12-15-increment-5-engines.md)).

## 3. What happens on each kind of run

Every run of a month does the same steps:

1. Ask the bank server for recent dates, with 4 days of overlap. The first sync goes back 365 days.
2. Save each reply unchanged.
3. Rebuild the ledger from all saved replies.
4. Apply the person's corrections, then reuse stored decisions, then try the rules.
5. Ask Claude about what is left, up to 40 payees per call.
6. Add up the totals, and stop if they do not match the ledger.

What differs is how much is left for step 5. These are logged runs for U1:

| Run | Calls to the bank | Calls to Claude | Cost | Reused |
|---|---|---|---|---|
| **First run**, 13 months, one at a time | 357 | 24 (12 Haiku, 12 Sonnet) | US$0.097 | nothing at the start; each month reuses the ones before |
| **Same 13 months again** | 317 | 0 | US$0 | all decisions |
| **New month, 2026-07**: 209 new records, 31 new keys, 10 of them sent to Claude | 29 | 2 | US$0.006 | 367 of 398 keys |
| **New month, 2026-08**: 315 new records, 5 new keys, all settled by rules | 29 | 0 | US$0 | 396 of 401 keys |
| **Four typed corrections**, then 2026-04 again | 25 | 0 | US$0 | all earlier decisions |

A key is a payee or a kind of transaction. Calls to the bank leave out extra pages. Costs are the list price that Claude Code reports.

Where each row comes from. `outputs/` is not in git, so these files exist only on the author's machine:

| Row | File and lines | Command |
|---|---|---|
| First run | `outputs/u1/ledger.jsonl`, 1–13 | `python3 -m cashflow --user 1 --cut <month end> --model claude`, month by month |
| Same again | same file, 14–26 | `python3 -m cashflow --user 1 --all-cuts` |
| New months | same file, 12 and 13 | as the first run, with `2026-07-31` and `2026-08-31` |
| Corrections | `outputs/corrections-check/u1/ledger.jsonl`, 10 | `python3 -m cashflow --user 1 --runs-root <its own folder> --cut 2026-04-30` |

The log records the kind of run but not the `--model` setting. The proof with Claude switched on is `outputs/u1/warm-check/cut-2026-08-31/result-claude.json`, from `python3 -m cashflow --user 1 --warm-check --cut 2026-08-31 --model claude`: two runs, 0 calls in each, identical output.

**After a correction**, only the person's new records are added. One of the four moved a payee to a new label: it wrote 7 decisions in April, then 1 in May and 1 in June as new rows arrived. Nobody had to repeat it.

- A typed command (`--correct`) never calls Claude.
- A request in plain language takes one Haiku call to become a proposal. Nothing changes until the person confirms.

**Report paragraphs** are stored too, under a key made of the prompt, its version, the model and the numbers. A paragraph is written again only when one of those changes. U1's report took 7 calls (US$0.011), and the next run took 0 (`outputs/u1/report/runs.jsonl`, lines 8 and 9; `python3 -m cashflow --user 1 --report --cut 2026-08-31 --model claude`).

**Every reply on the page keeps a log** ([`cashflow/chat/steps.py`](../cashflow/chat/steps.py)): its steps, their times, what each Claude call cost and wrote, and why a check turned a text down. The page shows the current step while it works, and the log under the reply.

**A question on the page** takes two calls: one to read it into a plan, one to word the answer. Both are used again ([`cashflow/chat/reuse.py`](../cashflow/chat/reuse.py)):

| Asked with Claude, U1, 2026-12-16 | Calls | Cost |
|---|---|---|
| A question for the first time | 2 | US$0.0010 |
| The same again right away, in capitals and with no question mark | 0 | US$0 |
| Other words, same plan and figures | 1 | US$0.0002 |
| The first one again, a month later | 1 | US$0.0005 |

These are single runs. Other words save a call only when Claude reads them into the same plan; in another try it did not, and the answer took two.

- **A plan is stored** under the message, the language, the prompts and what Claude read beside it: saved views, categories the person made, and the payees the message names. A message that leans on the conversation ("and in April?") is stored with the messages before it, up to four. So is one that names no subject ("how much did I spend in July?"): repeated right away it takes no call, however long the conversation is, but after a different question it is read again, one call. One that speaks of a period holds only for its month. Payees are kept by their own key.
- **Code reads the periods and the days, not Claude.** "This year", "last month" and "the last 3 months" are counted from the month on screen ([`intent.py`](../cashflow/chat/intent.py)). Weekends, Monday to Friday and single days of the week limit the rows by the day of the purchase ([`dates.py`](../cashflow/chat/dates.py)). Comparing all seven days, and leaving a group out of a sum, are still not done.
- **"Why is this payee in this category?" is answered from the stored decision**: the person, a rule, or Claude. A text that names another is turned down.
- **What a text says a figure covers is checked against the facts** ([`scope.py`](../cashflow/chat/scope.py)): "investments are left out" passes, "groceries are left out" of a total of everything does not, and money that was short is never "left over".
- **A number asked for decides the list**: "my three biggest expenses" gives three, to Claude, in the table and in the text; ten at most.
- **If Claude calls a plain question about money unrelated**, code reads it ([`plain.py`](../cashflow/chat/plain.py)): how much came in or went out, to a payee or category of this person, or in a period. What it does not recognise, it asks back.
- **What cannot be answered comes first.** A question only about a balance, a limit or an investment gets the reason and one month's money in and out, with no call to word it.
- **Only case, accents, spaces and final punctuation are ignored.** Nothing is matched by similarity.
- **No figure is stored as an answer.** Code checks a stored plan again and computes the facts from today's data. A text is used only if the facts sent would be exactly the same, and it goes through the same checks. A text that says yes or no is used only for its own question.
- **Never stored:** a request for a change or a view, a plan or text the checks refused, and a plan with a payee the message does not name.
- **Emptying the conversation keeps them. Going back to the original data sets them aside** with everything in the copy, and undoing that brings them back.
- The answer says when something was used again, and the page counts it beside the calls made.

**If the counting code changes**, rows can move and new keys can appear. This happened on 2026-12-16: after a fix to the ledger, the rebuild needed 4 calls (US$0.01) for U1, because four of its paragraphs had new numbers, and none for U2 and U3. No label was asked again. `python3 -m cashflow.rebuild --limit 4` counts the calls without making any.

## 4. Who decides a label

Highest authority first:

1. **The person's correction.** Among corrections, the latest one that covers the row wins. The database refuses any attempt by code or Claude to replace it.
2. **The stored decision.** It is replayed, never asked again. One exception: if the bank later marks a payee as the account holder, a rule records a move between own accounts.
3. **A rule.** Plain code over the transaction type, the merchant code and bank vocabulary.
4. **Haiku**, if it is at least medium sure.
5. **Sonnet**, for what Haiku marked low.
6. **`unknown`**, if Sonnet is unsure too, or if Claude is switched off.

Three consequences:

- `unknown` from a model is also stored and not asked again. Only the person, or the same-holder rule above, changes it.
- A call that fails is not an answer. If `claude` is missing, times out or the limit is reached, nothing is stored, the run says what was not judged, and the next run asks again. An item with an invalid answer in a good reply is asked once more, then goes to Sonnet; if Sonnet's answer is invalid twice, it stays undecided. Until 2026-12-16 such items were stored as `unknown` with the reason "invalid model reply". A run lists any that are left and asks again, adding a record that replaces the old one.
- With Claude switched off, nothing is stored for what the rules cannot settle, so a later run with Claude can still ask.

**Large guesses are shown as guesses.** A label that Claude gave at medium confidence is provisional when its payee is large: all its money in one direction, up to the month, is at least 5% of the spending of an average complete month. That is the same line that makes a payment one-off; it was not chosen for these payees. Such money appears as "not confirmed" with the likely category beside it. It is in no category, counts as not explained, and raises an open question with the likely category as the first choice. If the same bank id also moves money the other way, the question says so; code finds that, not Claude. The stored decision and its confidence do not change, and neither do the totals of money in and out. The code is in [`cashflow/analyse/unsure.py`](../cashflow/analyse/unsure.py).

**A label is never judged again by itself.** Claude sees a payee once, and its answer then covers every later payment. Code flags such a label for the person, without changing it, if the payee is large now and one of these is true: it was not large when it was judged; its usual amount is now at least 5 times larger or smaller, over 3 or more new payments; or the same bank id has started to move large sums the other way. Nothing else starts a second look. A small payee whose meaning changes, or a wrong label that was large from the start and marked high confidence, stays as it is until the person corrects it.

**A rule the person taught is not stretched.** "The monthly PIX to this payee is rent" was said of the payments seen then. A later payment is far from the rule when it is more than twice the largest one the rule has settled, or less than half of the smallest: up to twice the usual can still be two usual payments in one, and beyond that most of the money is of a size the rule never covered. The line was chosen before any data was tried. A far payment still counts in the month's totals, but it is "not confirmed", with the taught category as the likely one, and the page asks about it. A followed theme leaves it out and says how much. Code finds it, with no call to Claude.

- The rule stays in force. What was there when it was given does not move, and each later payment is compared once, in order of date, with those settled before it, so the result is the same at every later month.
- The answer covers that payment and later ones to the same payee between half and twice its size. It is stored as one more correction, or as a `theme_part` record for a theme.
- Amounts the person stated ("above 1000", a range, "any amount") are kept exactly. A limit that Claude chose while reading the message is not one the person stated.
- It does not ask when the rule has settled fewer than 3 payments, or when the payment is under 5% of the spending of an average month before it. Such a payment follows the rule.
- It does not see a payment of the usual size that had another purpose, sizes that grow in small steps, or a payment the bank delivers late with a date before the rule.

On the stores of 2026-12-16 it changes nothing, because every correction in them was given at the newest month. As a trial, the category of every payee with 3 or more payments was taught at November 2025: of 1,309 later payments it would ask about 3, all of U1, in 2 questions (R$477,973.22). The code is in [`cashflow/decide/stretched.py`](../cashflow/decide/stretched.py), the trial in [`rule_stretch_trial.py`](worklog/research/scripts/rule_stretch_trial.py).

## 5. The database

One SQLite file per person: `storage/main/u<N>.sqlite`, as committed. "Locked" means that database triggers reject every UPDATE and DELETE.

| Table | What it holds | Changes allowed |
|---|---|---|
| `raw_responses` | Each reply from the bank, unchanged, with its SHA-256 | Locked |
| `sync_log` | Each sync: dates asked for, calls used, monthly limit | **Nothing enforces append-only here.** The code only adds rows to the store |
| `ledger_entries` | One row per transaction, with its status and whether it counts | Dropped and rebuilt from the raw replies on every run |
| `ledger_links` | Pairs of rows that are the same payment, such as a card bill seen twice | Same |
| `decisions` | Each label: confidence, reason, example rows, author, month, and the decision it replaces | Locked, plus the two rules below |
| `corrections` | What the person asked for, as a typed operation and in their own words | Locked |
| `llm_calls` | Each labelling, request and answer call: prompt, reply, tokens, cost | Locked |
| `pseudonyms` | "Person A" and similar, so a name is masked the same way every month | Locked |
| `prose_cache` | Report paragraphs, with the numbers they were written from and their cost | Locked; older stores get the lock at their next report |
| `readings` | The plan of each question already read, under its message and context, in the page's copy only | Locked |
| `wordings` | The text of each answer, under the facts it was written from, in the page's copy only | Locked |
| `reused` | One row each time one of the two above saved a call | Locked |
| `correction_proposals` | Requests waiting for a yes or no, and their outcome | Status and arguments are updated |
| `chat_messages` | The conversation on the page, in the page's copy only | Edited, and cleared when the person asks |

Two more triggers guard `decisions`:

- `decisions_chain`: a key that has a decision changes only through a new record that points to the latest one.
- `decisions_user_wins`: only the person can replace a decision made by the person.

Every table is in `cashflow/schema.sql`, one section for each module that creates it. Six later columns of `llm_calls` (timing and tokens) are added in `decide/decisions.py`, the same way for old and new stores.

**What the lock does not cover.** It stops mistakes in the code, not someone with access to the file, who could drop a trigger. The code does that itself in three places, always on a copy: to show a past month on the page, to leave the example corrections out of a report, and in the engine comparison.

## 6. Tracing a figure

Every total leads to its rows, every row to its decision and to the reply it came from. You can try this without the exports, on the invented user the tests use:

```sh
X="--user 1 --export-dir tests/fixtures --runs-root outputs/example"
python3 -m cashflow $X --all-cuts
python3 -m cashflow $X --cut 2026-03-31 --correct reclassify --key 'desc:e844a090baea|PIX|out' --label rent
python3 -m cashflow $X --cut 2026-03-31
python3 -m cashflow $X --cut 2026-03-31 --trace --label rent
```

(In zsh, write `${=X}` instead of `$X`.) The last command prints:

```text
TOTAL out rent all months: 45.00
rows booked: 1, sum in 0.00, sum out 45.00 (a spread or cancelled row differs from the total, see flag)
ROW acc|acc-synth-A|a-06  2026-02-03 out 45.00  Person E
  raw response 15: accounts.transactions, synced at cut 2026-02-28, sha256 d85729aa806f7051
  decision key desc:e844a090baea|PIX|out
  decision 7: transfer_person (high) by rule at cut 2026-02-28: transfer with a person; purpose not stated
  decision 9 supersedes 7: rent (high) by user at cut 2026-03-31: user correction #1
```

Read from the top:

1. The total for `rent` is R$45.00, from one row.
2. The row's payee is masked. The filter does not know the words in its name, so it treats it as a person.
3. Saved reply 15 is the bank reply the row came from.
4. A rule first said "transfer with a person". The person's correction replaced that record, and both are still there.

To see the bank's own words:

```sh
sqlite3 outputs/example/storage/work/u1.sqlite "SELECT body FROM raw_responses WHERE id=15" | python3 -m json.tool
```

Transaction `a-06` in that reply is a PIX of `45.00` on 2026-02-03. The SHA-256 of the reply matches the one in the trace. Reports print trace references beside their tables, and the page opens the same trail with a click.

## 7. What is sent to Claude

| Call | Sent | Saved in |
|---|---|---|
| 1. Labels | For each payee: type, direction, merchant code, an amount range, how many rows and how often, and the description if it passes the filter | `llm_calls` |
| 2. Paragraphs | Totals, counts, months and category names, including any you made, with a definition of each | `prose_cache` (the numbers, not the full prompt) |
| 3. Typed request | The request with names swapped for pseudonyms; up to 150 of the largest payees, plus any the request points to, under masked names; and on the page, recent requests and saved views | `llm_calls` |
| 4. Answer | The question, masked, and the figures code computed for it, which can include exact amounts of single transactions | `llm_calls` |

In this table, "masked" means that people and possible people are replaced by "Person A" or "Business A". Names the filter recognises as companies are sent.

**Never sent by these four calls:**

- The bank's raw replies, account numbers and transaction ids.
- `customer_data.json`. It is read into memory only to mask the account holder's details.
- Any word with digits in a bank description. In a typed request, a number that looks like a CPF stops the call; other numbers, such as an amount, are sent.
- A name the filter recognises as a person's, or cannot rule out as one. The person's original words stay in the local store.

Before calls 1, 3 and 4, `privacy.assert_clean` checks the text again and stops the call if something slipped through. Call 2 accepts only labels, months and numbers.

**The filter is not perfect.** The data here is mocked, but the filter is built as if it were not. The mocked account holder's name once got through, inside a company-style description, and was sent only to Anthropic. That is fixed, but two gaps remain: a sole trader whose name looks like a company's, and a name typed in lower case that is in no list and on no row. [Where the data goes](data-handling.md) describes the incident.

Calls go through the `claude` command line with its tools switched off. A shared budget stops them at 4,300 calls or US$15.

## 8. What would change in production

**None of this is built.** It is where I would start:

| Today | In production | Why |
|---|---|---|
| A SQLite file per person | Postgres, or DynamoDB, for the ledger and decisions | Many people at once. Postgres keeps the triggers; DynamoDB would need conditional writes instead |
| Raw replies inside SQLite | S3 with object lock, and the SHA-256 in the database | They are most of the size, and a lock that code cannot drop |
| A command that syncs one person | A queue, such as Kafka, with one event per person and account | Retries, bank call limits, and no two syncs of one person at once |
| A folder per person | Per-user isolation: row-level security, an encryption key per person, and deletion on request | Today, anyone with the disk can read everyone |
| Log files and a local budget | Monitoring of cost per person, share of `unknown`, label changes without a cause, and failed checks | The measures exist; nobody is alerted |

The order in section 4 and the append-only log would stay. They are the design; the rest is where it runs.
