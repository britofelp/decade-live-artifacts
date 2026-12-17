# 1. The solution

The system turns a bank export into a cashflow analysis, then keeps it current month after month. Claude decides once what a new payee is. The answer is stored, and plain code reuses it on every later run.

The code is in [`cashflow/`](../cashflow/). This page answers the brief's questions about it, with numbers. U1, U2 and U3 are the three users.

## How to run it

```sh
python3 -m cashflow.web.server                                 # the pages, with Claude off
python3 -m cashflow --user 2 --all-cuts                        # 13 months again: 0 calls
python3 -m cashflow --user 2 --warm-check --cut 2026-08-31     # one month twice, compared byte by byte
```

The [root README](../README.md) has the rest: a run from nothing, a correction from the command line, and the conversation with Claude on.

A "cut" is a month end. The export is served as it looked on that date, so 13 cuts play 13 months passing.

## How each property was approached

**Cheap re-runs.** Only a payee or kind of transaction that no stored decision and no rule covers goes to Claude. Haiku, the cheaper model, is asked first. Sonnet, the stronger one, gets only what Haiku is unsure of. Report paragraphs, readings of questions and worded answers are stored too.

**Determinism.** A stored decision is applied again, never asked again. It changes only through a new record in a log where nothing can be edited or deleted.

**Flexibility.** A request in plain words becomes one of five operations: give another category, spread over months, cancel two payments out, follow a theme, or keep a table. The person sees the effect first and confirms. From then on code applies it every month.

**Verifiability.** Code computes every number. Each total opens into its payments. Each payment shows who decided its category and the bank response it came from.

The price of this choice is in the last section: a request that fits none of the five operations is refused.

## What was measured

### First run against re-run

| | U1 | U2 | U3 |
|---|---|---|---|
| Labels, first run, 13 months one at a time | 24 calls, US$0.097 | 26 calls, US$0.101 | 21 calls, US$0.082 |
| Report paragraphs, first time | 7 calls, US$0.011 | 7 calls, US$0.011 | 7 calls, US$0.011 |
| The same months again | 0 calls | 0 calls | 0 calls |
| Last month: payments counted for the first time | 92 | 35 | 219 |
| Last month: cost of their labels | US$0 | US$0.004 | US$0 |

The last two rows matter most: cost follows new payees, not new payments and not the length of the history. In U3's last month, 219 payments cost nothing, because stored decisions and rules covered them all.

Costs are the list price Claude Code reports, not an invoice. Sources: [labels](../docs/worklog/build/2026-12-14-increment-2-judgment.md#measurements), [paragraphs](../docs/worklog/build/2026-12-14-increment-3-analyses.md#measurements). The label calls are also in the committed stores, table `llm_calls`. It holds one more call for U1 and one for U3, made after the first run.

A shared limit stops all real calls at 7,000 or US$15.

### The determinism check

Two checks, because one is not enough.

| Check | What it does | U1 | U2 | U3 |
|---|---|---|---|---|
| **Warm**: pass or fail | Runs a month twice from the same store and compares every byte | pass, 0 calls | pass, 0 calls | pass, 0 calls |
| **Cold**: a measurement | Empties the store, asks Claude everything twice, compares the labels | 6.9% of the money differs | 0.5% | 0.3% |

- The warm check was run again for all three on 2026-12-16, at the cut of 2026-08-31, with Claude off, where 0 calls is automatic. With Claude on, it was run for U1, which had nothing new to ask: 0 calls. The test that means more is U2, which has new payees that month, with a fake model: 1 call in the first run, 0 in the second, every byte the same.
- The cold check shows what storing decisions protects from. It is one sample per user, taken before later fixes to the counting, so read it as an indication.
- Between one month and the next, no settled label changed without a new payment or a correction behind it.

### Corrections it handles

The brief's four examples are tests. Each is given in March and checked again in June, after three more months of payments ([test_flexibility.py](../tests/properties/test_flexibility.py)).

| The brief's example | What is stored | What happens later |
|---|---|---|
| "that monthly PIX to Maria is my rent" | another category for that payee, with an amount limit if given | new payments follow it; a small PIX to the same person does not |
| "spread that annual tax bill across the months" | 12 parts, exact to the cent | each month keeps its part |
| "those two transactions cancel each other out" | the pair | neither counts |
| "start tracking how much I spend on my dog" | a theme, across categories | it grows by itself |

It also takes a category nobody planned, and a table such as "groceries by month".

On real data, a script picked 8 examples and gave them in April: all 8 still held in July. That is the easy case, because the script chose among things our operations can do. They are shown in the [three analyses](2-analyses/README.md).

The harder case is a benchmark whose requests were written by an agent that had not seen our engine. Ours carried out 7 of 17 requests, then 8 after a fix. Code written by the model carried out 12 ([evaluation.md](../docs/evaluation.md#requests-17-requests-in-15-cases)).

### Corrections that would defeat it

| Request | What happens |
|---|---|
| "What share of my **salary** goes to this payee?" | A share can only be of all income, not of one kind |
| "The payment of the 12th was wrong", in one message | It does not pick a payment by date or amount. It may ask which one, but often refuses; the command line takes the payment's key |
| "Leave work expenses out of my spending" | No operation takes something out of a total |
| "Set this refund against its purchase" | Two equal amounts can cancel out. A partial refund, or one that should count in the month of the purchase, cannot |
| "Half of that supermarket bill was for the dog" | One payment has one category |
| "Undo only the spread" | A category can be replaced. The rest goes back only all at once, on the page |

Two more ways to defeat a correction after it was accepted:

- **The bank changes the name.** If a payment has no id and the bank words it differently, code no longer knows it is the same payee. The page now asks. In the benchmark, before that fix, the correction was lost.
- **The meaning changes and the amount does not.** If the monthly transfer stops being rent but keeps its size, nothing in the data says so. A payment over twice, or under half, what the rule has covered is asked about, if it is large enough to matter.

## What it does not explain

A stable analysis can still say little. Leaving out moves between own accounts, the share of money with no confirmed explanation is **44.1% for U1, 97.0% for U2 and 88.4% for U3**. Most of it moved to or from people. The bank gives the person, not the reason, so the system says "not stated" and asks. Part of it is our own doing: about three quarters of the money with no category (77% for U2, 75% for U3) is with payees whose names we withheld from Claude, because they may be a person's. We have not measured how many the names would settle.

[4-evaluation.md](4-evaluation.md) covers how each of these claims is checked, and what the checks miss.
