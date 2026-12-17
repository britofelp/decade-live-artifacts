# 4. Evaluation

The brief asks three questions. For each: the check, how to run it, what it showed, and what it cannot catch. Some checks are built. The largest missing one, accuracy on the three users, is not.

Run the tests from the repo root with `uv run pytest`. No test calls a real model.

## 1. How do I know a run is correct?

Two halves: the numbers and the labels. Code can check the first. Only a person can settle the second.

### The numbers

| Check | Run it | What it showed |
|---|---|---|
| **A second opinion.** Separate code reads the raw exports and works out income and spending without using ours | `uv run pytest tests/integration/test_second_opinion.py` | Equal for all 13 months of all three users |
| **Totals match the ledger.** A run stops if its categories do not add up | every run | All 39 runs, 13 months for each user, finished on 2026-12-16 |
| **Figures open.** Each month's figures are opened into their payments and added up again. For the latest complete month, every payment is followed to its decision and its bank response | `uv run pytest tests/properties/test_verifiability.py` | Passes for all three users |
| **Would a test notice?** The code was broken on purpose in 21 places, one at a time | [tests/README.md](../tests/README.md#would-a-mistake-be-noticed) | 3 breaks went unnoticed. All 21 now have a test that fails |

**Why the design allows it.** Claude never adds anything up, and the bank responses are kept unedited.

**What this cannot catch.** A misunderstanding shared by both readers. It happened in the benchmark: overdraft charges that the bank lists twice were counted twice by our ledger and by the benchmark's own reader. The agent that wrote the benchmark found it by reading the raw rows. It was R$10.12 for U1, and is fixed ([how](../benchmark/README.md#changes-to-the-key)).

### The labels

| Check | Where | What it showed |
|---|---|---|
| **Invented users with known answers**, locked before any engine ran | [docs/evaluation.md](../docs/evaluation.md#categories-invented-users-share-of-rows-three-runs) | Of 1,029 labels in three runs, 94.8% were right, 1.3% were wrong and stated as fact, and 3.9% were left open though the data says |
| **The three provided users** | not done | **No accuracy figure.** Nobody has labelled them |

For the three users I would label a sample by hand, with large amounts more likely to be picked. I would report three numbers apart: right, wrong but stated, and honestly unknown. Wrong but stated matters most, because the reader gets no warning.

Until then, the page shows doubt instead of hiding it. The share with no confirmed explanation is 44.1%, 97.0% and 88.4%, and a large guess is marked "not confirmed".

**What this cannot catch.** The invented users are small and easier than real life. And a paragraph is checked for its digits, not its meaning: a right number in a wrong sentence can pass.

## 2. How do I know a re-run didn't silently change a settled conclusion?

| Check | Run it | What it showed |
|---|---|---|
| **Warm check.** The same month twice, every byte compared. Any Claude call in the second run is a failure | `python3 -m cashflow --user 2 --warm-check --cut 2026-08-31 --model fake:tests/fixtures/model_replies.json` | U2 has new payees that month. With this fake model: 1 call in the first run, 0 in the second, every byte the same. It also passes for all three users with Claude off, where 0 calls is automatic |
| **Flips.** Every payment's label is compared from one month to the next. A change with no new payment and no correction behind it is a flip | `flips` in `outputs/u<N>/metrics.json`, written by each run | 0 over 12 month changes, for each user |
| **Claude changes its mind.** A fake model starts giving other answers | `uv run pytest tests/properties/test_determinism.py` | Settled labels stay. Only the new payee gets the new answer |
| **Closed months in the benchmark** | [docs/evaluation.md](../docs/evaluation.md#sums-counting-stability-trace) | 0 of 4,119 settled items changed without a cause |
| **Cold check.** Two runs from an empty store | `--cold-check`, which costs money | 6.9%, 0.5% and 0.3% of the money got another label |

The cold check is a measurement, not a pass or fail. It shows how much would move if decisions were not stored.

**Why the design allows it.** A label changes only by adding a record that points to the one it replaces. The database refuses edits and deletions. So a change is never silent: it has an author, a date and a reason.

**Past totals can move, and that is shown.** Banks send some payments late. The largest change to a closed month at one cut was R$202,111.76, for U3. The report lists each such month with its cause.

**What this cannot catch.**

- A wrong label that stays wrong. It passes every check here.
- A payee whose meaning changes slowly. Code asks again only when its money becomes large, its usual amount changes at least five times, or it starts to flow the other way.
- A change in our own code. That needs a comparison before and after, which `python3 -m cashflow.rebuild` prepares by keeping a backup.

## 3. How do I know a correction took hold, and still holds three months later?

| Check | Run it | What it showed |
|---|---|---|
| **The brief's four examples.** Given in March, checked in June after new payments, alone and all together | `uv run pytest tests/properties/test_flexibility.py` | All hold, and a smaller payment to the same person stays out of "rent" |
| **Eight corrections on the real exports.** Given in April, read in July | "Example corrections" in each [analysis](2-analyses/README.md) | 8 of 8 hold. A script chose them, so this is the easy case |
| **Requests written by a separate agent**, checked again in later months | [docs/evaluation.md](../docs/evaluation.md#requests-17-requests-in-15-cases) | 8 of 12 later checks were right, then 12 of 14 in a second run |
| **By hand, on the page** | U2, April: answer the question about "Business I" | 14 payments in April, 17 in July. In March the question is open again, because the answer did not exist yet |

The check has three parts, and all three are needed:

1. The payments the correction named have changed.
2. Later payments that match follow it, with nothing said again.
3. Nothing else moved.

**Why the design allows it.** A correction is one stored record, applied by code every month. It outranks everything, and the database refuses to let code or Claude replace it.

**What the failed checks taught.** No stored correction was lost or changed. In the first run the four failures had three causes: the model set an end month nobody asked for, a share was taken of all income instead of salary, and the bank reworded a payment with no id. The share is still a limit. The other two were fixed later, and that benchmark has not been run again since.

**What this cannot catch.**

- A payment of the usual size that now means something else.
- A correction that was understood wrongly and confirmed anyway. The preview is the only defence.

## Conversations

The checks above test months and corrections. A second benchmark tests what a person meets: 82 conversations, grouped by the brief's four properties, played on three engines. The right answers were locked before any engine ran, and code does the scoring. [How it works](../benchmark/conversations/README.md).

It was first run on 2026-12-16. That run was unfair: masking hid from the two AI engines that some transfers went to the person's own account, while our own rule could read it. The results below are from a run after that was corrected.

| Replies right | Ours | AI redoes everything (`regenerate`) | AI writes the code (`ai_code`) |
|---|---|---|---|
| Determinism, three runs of 84 | 71, 71, 71 | 79, 80, 78 | 80, 70, 77 |
| Cheap re-runs, of 48 | **46** | 36 | **46** |
| Flexibility, of 40 | 30 | **36** | 32 |
| Verifiability, of 25 | 15 | 18 | **19** |
| Same answer in all three runs | **77 of 84** | 67 of 84 | 63 of 79 |
| Same question in other words, every wording right | 15 of 30 | **25 of 30** | 22 of 30 |
| Cost of one run, 197 messages | **US$0.19** | US$0.43 | US$0.44 |

**Ours is the steadiest and the cheapest. It is not the most often right.** It had the fewest right replies on determinism, flexibility and verifiability. Being steady includes repeating the same mistake: 11 of the 84 determinism messages were wrong in all three runs. The cost leaves out labelling the payees beforehand, about US$0.008 for these two invented people.

**Other words for the same question are the weakest point.** Ten questions were each asked in 4 to 6 ways, in three runs. Ours got every wording right for five of the ten, the same five each time. The largest cause of its mistakes is our own code: it looks for payees' names in the message and sometimes takes an ordinary word for one. [All the reasons, the limits and what changed between runs](../docs/evaluation.md#conversations).

The [first benchmark](../docs/evaluation.md) has that same masking fault in its category figures, for 8 of 343 payments in each run ([details](../docs/evaluation.md#a-fault-in-the-category-figures)). It was not run again.

## What I would build next

1. The hand-labelled sample, so that "correct" has a number.
2. A name lookup that never overrules what Claude understood. It caused the most wrong replies in the conversations.
3. Decide whether a month is complete by the day of the import, not by the last payment. It was the second cause.
4. An alert when a month has an unexplained label change, a failed check, or a jump in the unexplained share. Today these are written down, and nobody is told.
5. Real corrections from real people. Every example here was written by us or by an agent.
