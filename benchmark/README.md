# Benchmark: five cashflow engines, the same 42 cases

The answers were fixed and locked before any engine ran, by an author who had not seen the engines.
No model judges anything: scoring is plain code that compares counts and cents.

## Run it
```
export BENCHMARK_DATA=/path/to/openfinance   # holds openfinance-1, -2, -3; default: data/openfinance
python3 benchmark/run.py --engine perfect --case all --runs 3 --model none
python3 benchmark/run.py --engine <name> --case c03-spread-a-yearly-tax --model claude --max-calls 50 --max-cost 2
uv run --offline pytest benchmark/tests
python3 benchmark/authoring/check_key.py     # the key against the raw files and the ledger
python3 benchmark/lock.py                    # has any answer changed?
python3 benchmark/estimate.py                # calls and tokens for a full run
```
Results go to `runs/benchmark/` (git-ignored). The same command continues where it stopped; delete the engine's folder
to start again, which you must do after changing an engine. Without the provided exports, cases on U1 to U3 are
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
  months; another agent found the December one; the author then confirmed it from the raw rows.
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
- Card rows belong to the month of `billPostDate` (decision D-003). Every engine is told so in writing.
- Accuracy says nothing about the provided users: no one has labelled them.
- One wording per request. An engine may do better or worse with another.
- Cost relies on what the adapter reports; a number it leaves out shows as "not reported".
