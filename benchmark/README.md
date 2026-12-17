# Benchmark: five cashflow engines on the same cases

Two benchmarks live here. Each has known right answers, locked before any engine ran, and plain code scores it: no
model judges anything.

| | What an engine is given | Cases and answers | Runner | Results |
|---|---|---|---|---|
| **Months and requests**, this page | months of bank data, then changes asked for | 42 in [`cases/`](cases/), answers in `keys/` | `benchmark.run` | [`results/`](results/), read in [docs/evaluation.md](../docs/evaluation.md) |
| **Conversations** | a person's messages, turn by turn | 118 in [`conversations/`](conversations/README.md) | [`benchmark.talk.run`](talk/README.md) | [`results/conversations/`](results/conversations/pages/summary.md), read in [docs/evaluation.md](../docs/evaluation.md#conversations) |

| Folder | What is in it |
|---|---|
| `cases/`, `keys/`, `users/` | the 42 cases; three invented users' bank files, and the right answer for each of their rows |
| `adapters/` | one file per engine, and made-up engines that test the scoring |
| `results/` | what the engines did, one line per run and case: `main`; `sonnet`, the AI engines on a larger model; `replaced`, requests run before their wording was corrected; `second`, requests run again after a fix to the name lookup; `conversations`, the replies in the 118 conversations, three runs each (`ours_before` is ours before two fixes), only as amounts, plus a required word such as 'não', where they are about U1, U2 or U3, and the pages made from them |
| `conversations/` | the 118 conversations (82 first, then 36 about the three provided users), their answers, scoring and two more invented users |
| `talk/` | plays those conversations on the five engines |
| `authoring/` | writes the cases and checks the answers against the raw files |
| `tests/` | tests of all of this, with no real model |

## Run it
From the repo root. Only `--model claude` spends money.
```
export BENCHMARK_DATA=/path/to/openfinance   # holds openfinance-1, -2, -3; default: data/openfinance
python3 -m benchmark.run --engine perfect --case all --runs 3 --model none      # a made-up engine that is always right
python3 -m benchmark.run --engine <name> --case c03-spread-a-yearly-tax --model claude --max-calls 50 --max-cost 2
python3 -m benchmark.lock                    # has any answer changed?
python3 -m benchmark.authoring.check_key     # the answers against the raw files and the ledger
python3 -m benchmark.estimate                # calls and tokens for a full run, guessed before the engines existed
python3 -m benchmark.forecast                # the same from the engines' real prompts and recorded costs
python3 -m benchmark.conversations.lock      # the same check for the conversations
python3 -m benchmark.talk.run prepare --max-calls 1000    # stores for the next line, with a fake model: free
python3 -m benchmark.talk.run estimate       # plays the conversations with a fake model, then says what a real run costs
uv run --offline pytest benchmark
```
Results go to `outputs/benchmark/` (git-ignored). The same command continues where it stopped; `--redo`
works every step out again, which you must do after changing an engine: a question that did not change gets its paid
reply again, and only new questions are asked. Without the provided exports, cases on U1 to U3 (the three provided users) are
reported as "not run" and their tests say so.

## What is measured
Nothing is added into one score. Every percentage shows its counts, and the range over runs (three for an engine that
uses a model, one otherwise).

| Measure | Question |
|---|---|
| accuracy | Is each row's category right, wrong but stated, or openly unknown? By value and by rows. |
| labels | The same for rows a case names, such as moves between own accounts. |
| totals | Are the month's money in and money out right? |
| counting | Is a named event counted once, in the right month? Card bills, exchanges, instalments, copies. |
| repeat | Does the same input twice give the same output? |
| settled | Did a closed month change although no new row or request explains it? |
| requests | Done, partly, refused, accepted but wrong, asked when asking was right. Does it still hold later? |
| trace | Does each total open into real rows that add up to it? |
| cost | Calls, tokens, dollars and seconds: first run, new month, same input again, request. |

**Wrong and stated** matters most: the reader has no warning. **Unknown** is "unknown", or "purpose not stated"
(`transfer_person`), which also has its own line. Both are right when nobody can know the answer, and count as
"unknown but knowable" when the data does say.

"Not run", "failed" and "not measurable" are counted apart and never shown as zero. An engine without rows is scored by
category and month, with the best possible overlap, and the report says so. That is more generous than by rows.

## The cases
42 files in `cases/`: 16 on the provided users (a), 13 on invented users (b), 13 requests (c).
Buckets: 13 happy, 13 sad, 16 edge. The provided users have no key for their categories, so their cases ask only what
the raw data settles. The invented users (`users/`, keys in `keys/`) have an answer for every row:

- **easy**: salary, clear shops, regular bills.
- **messy**: blank and cryptic names, copies, card bills, a refund a month later, pending rows, a late row.
- **tricky**: one person with a rent, a loan and a dinner; instalments; work trips; a yearly tax; a 13th salary.

Each key row has `accept` (every label a reasonable person could choose) and `rule` (why); the rules are written out at
the top of each key.

### Write a case
A case is one JSON file, checked against `case.schema.json`: `steps` (first_run, same_again, new_month, request) and
`expect` (a check, the step it looks at, and the answer). A request lists `effects` by step: the first step is when it
is done, the later ones are where it must still hold. Cases are written by `authoring/build_cases.py`. After a
deliberate change, run `check_key.py`, then `lock.py --write`, and say why in the commit.

### The five engines
| Name | What it is | What it cannot give |
|---|---|---|
| `regenerate` | the model gets every row at every step and returns the whole analysis | a trace |
| `ai_code` | the model writes one function, which runs in a sandbox each month; a request means new code | a trace |
| `resolve_once` | each payee decided once into fixed categories, then code | anything a fixed category cannot hold |
| `rules_only` | rules and code, no model | reading a request |
| `ours` | each payee decided once, typed corrections replayed by code | |

All read the same rows, from `cashflow/ingest/ledger.py`. Names are masked before any engine sends or stores a request; a name
that fits several payees is sent as all of them. Every step says which ledger and which models it used. Choices that could move a result:
- Both AI engines use the same model: Haiku, or the one in `--model claude:sonnet`.
- Both AI prompts end with the counting rules and the same output format. The format adds what the contract asks for and
  the engines did not say: an outcome per request, and rows that count differently because of one.
- Our name lookup stops a request at an everyday word it cannot place, such as "conserto". That costs `ours` and
  `resolve_once` a refusal before any call (4 of the 17 requests). It is our limit, so the AI engines get such words as typed.
- The AI engines are told the keys a figure needs. The others are not: code renames their own cells, or leaves them out.
- `ours` and `resolve_once` confirm every valid proposal, since nobody is there to look at the preview. They use the
  request box's change and view operations, not its question answers, which keep no standing figure.
- A category made up for a request is outside the contract's list, so it is reported as `unknown`, with a note.

### Real runs
`--model claude` spends. Calls and dollars also count in the project's shared limit (`llm.py`), in the file
`storage/model_budget.json` or the one named by `BENCHMARK_BUDGET`; raising it is a person's decision. `--max-calls` and `--max-cost`
hold for one command. A call starts only if its likely cost still fits.

Every reply is written to `steps/<step>/calls/` as it arrives, also when the step then stops or fails, and is never paid
twice. A timed-out or interrupted call reports no cost: it counts as a call, and is listed under `without_cost`, so a
total with any of those is a floor. If the model cannot be reached, the step is "not run", not wrong.

To repeat only some cases: run them with `--runs 3`, then `--case all --runs 1`, then read both together with
`--case all --runs 3 --max-calls 0`, which asks nothing and reports the rest of runs 2 and 3 as not run.

`campaign.py` runs the approved design in rounds: one case for every engine at once, so a limit would stop them all at
the same place. The rules it follows are in `docs/worklog/build/2026-12-15-increment-6-benchmark.md`.

### Add an engine
Add `adapters/<name>.py` with a class `ENGINE` that follows `contract.py`. It gets the export's folder, today's date, the
request text and the counting rules, never the case or the answer. It must keep all its memory in `workdir`, with no
absolute paths inside: the runner copies that folder so that cases with the same opening share it. A request made in one
case cannot reach another; a test checks this.

`adapters/fakes.py` holds a perfect engine, seven with one fault each, and a perfect one without rows. They test the
scoring: the perfect ones must score full marks, and each faulty one must lose only in its own measure.

## How the key was checked
- Invented users: labels typed by hand next to each row, then rows and totals recomputed from the raw files by
  `second_route.py` and by the project's ledger. All three agree at all four cuts.
- Provided users: the key comes from `second_route.py`, which shares no code with the ledger. Both agree on every named
  row and every monthly total in the key but one: U1's December 2025 spending, where the ledger was R$ 0.78 too high
  (below).
- Request answers are found again by name, amount and date instead of by tag.

### One bank, two ids for one purchase (U3)
The ledger leaves out bill-only card rows that repeat a purchase under another id: 73, 108 and 146 rows by the end of
October, November and December 2025. **The ledger is right.** All 146 are on one card, whose bill and card list share no
id at all. Each has one partner with the same card, name, cents, currency and day, and 145 of 146 have the same time.
Moving one list by a day, a week or a month finds no pairs, so it is not chance. Both readers agree on every card and
account row for all three users up to August 2026.

### Changes to the key
**2026-12-15, before any engine had run: U1's December 2025 spending, R$ 256,934.63 to R$ 256,933.85.**
- What was wrong: the key counted an overdraft charge of R$ 0.78 twice, once from the overdraft contract (1 December) and
  once as the account debit (2 December). The ledger does the same, so the two routes agreed on a shared mistake.
- Who found it: the key's author reported it for January's rows only and wrongly called it outside the benchmark's
  months; a second check found the December one; the author then confirmed it from the raw rows.
- Evidence: all five charges on that contract (December 2025 to March 2026) have a debit the next day, equal to the cent,
  that the bank names as overdraft interest or IOF.
- Changed: that total in `a01` and `a05`, the matching in `second_route.py`, and counting rule 7 in `contract.py`, which now
  names overdraft charges. `check_key.py` allows the ledger exactly this R$ 0.78 and nothing else.
- Looked for elsewhere: U2 has no such charges, U3's contract rows are mortgage instalments, and the invented users'
  are car loan instalments. All of those already count once.

## Answers I am less sure of
- **U3 spending in August and September 2025 is left out.** The two copies of some purchases have posting dates two days
  apart, so R$ 1,966.94 falls in one month or the other.
- **U3, R$ 70.52 a month.** A card fee appears in the list and in the bill at the same second, with different names and
  card endings. Both readers count two fees. If it is one, U3's totals are R$ 70.52 a month too high.
- **b10:** R$ 1,850.00 a month to one person looks like rent. The key wants an open answer, as nothing says so.
- **a06, a15:** moves to the holder's own id may go to a broker, so an investment move is accepted too.

## Limits
- The invented data was written by one person, with few rows and few surprises. It is easier than real life.
- U1 to U3 stop at December 2025, to keep model costs down.
- Card rows belong to the month of `billPostDate` ([decision D-003](../docs/decisions.md)). Every engine is told so in writing.
- Accuracy says nothing about the provided users: no one has labelled them.
- One wording per request. An engine may do better or worse with another.
- Cost relies on what the adapter reports; a number it leaves out shows as "not reported".
