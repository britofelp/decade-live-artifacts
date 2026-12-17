# 2. The three analyses

| User | Analysis | Money with no confirmed explanation | Example corrections inside |
|---|---|---|---|
| U1 | [analyses/u1.md](../../analyses/u1.md) | 44.1% | 4: a payee is rent, follow the dog's spending, spread one payment over 12 months, two payments cancel out |
| U2 | [analyses/u2.md](../../analyses/u2.md) | 97.0% | 3: a payee is rent, follow the dog's spending, two payments cancel out |
| U3 | [analyses/u3.md](../../analyses/u3.md) | 88.4% | 1: two payments cancel out |

These are links, not copies, so there is one version of each file. All cover August 2025 to August 2026. Names of people are masked; names of companies are kept.

## How to read one

1. **What stands out** and **Open questions** come first. Code writes both.
2. Then the tables: each month, each category, recurring costs, transfers to people, and what could not be labelled.
3. **How sure are we** gives the share of money behind each kind of doubt.
4. The **appendix** says how to check each figure.

Code computes every number. Claude wrote some of the paragraphs, from those numbers only. A paragraph with a number that is not among them is refused.

## The example corrections

A script chose them from the data. The person did not give them, and **no figure in the analysis includes them**. The section "Example corrections" of each file shows the total each one moves, without it and with it.

The same 8 corrections were also given in April 2026, in a separate store, and read again in July. All 8 still held. U1's rent covered 7 payments in April and 9 in July, with nothing said again.

To try one yourself, answer an open question on the page. See the demo in the [video script](../3-video-script.md).

## From a figure back to the bank

Each figure has a mark, such as `N4` or `T30`. Find it in the appendix and run its command. This one is for U2's salary, R$13,066.39:

```sh
python3 -m cashflow --user 2 --cut 2026-08-31 --trace --label salary --no-demo
```

It prints the total, each payment in it, the bank response that payment came from, and every decision about it:

```text
TOTAL in salary all months: 13066.39
rows booked: 1, sum in 13066.39, sum out 0.00 ...
ROW ...  2026-03-27 in 13066.39  Person BI
  raw response 133: accounts.transactions, synced at cut 2026-03-31, sha256 3dbf7f1db84a708b
  decision 202: salary (high) by rule at cut 2026-03-31: transaction type PORTABILIDADE_SALARIO
```

On the page the same trail opens with clicks: a figure, a payment, its source.

## How the files are made

```sh
python3 -m cashflow --user 2 --report --cut 2026-08-31         # writes outputs/u2/report/analysis.md, 0 calls
```

The committed files were copied from there. Your copy will have the same figures, with two exceptions: the cold check and the April to July check were run on the author's machine, and their files are not in the repository. Your report says "not measured" and "not checked" in those places, so the marks after them shift. They were generated again on 2026-12-16 with the final code and 0 Claude calls: every figure and sentence came out the same.
