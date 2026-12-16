# Build increment 10: three bugs, day ranges, asking back, and what the chat can do
- Phase: build
- Date: 2026-12-15
- Status: draft
- Question / scope: Fix three faults the benchmark found, and let the conversation handle a range of days, ask what an unclear request means, turn an answer into a view, and say what it can do.
- Depends on: D-003, D-004, D-006; `build/2026-12-15-increment-4-ui.md`, `build/2026-12-15-increment-6-benchmark.md`
- Agents: executor (builder: code, tests, this doc); review rounds: none yet

## Answer
All of it works in views and questions, in both languages. The benchmark measured the version before this increment and has not been run again.

## The three bugs
- **A payment the bank rewords.** A corrected payment with no id that comes back under other words gets a question, yes or no, and stays unresolved until it is answered. With every such payee assumed corrected, over 39 user-months, this asks once. `docs/research/scripts/reworded_payments_check.py` prints it.
- **Where a spread starts.** The preview now gives the month the first part really counts in. No part counts before the month of payment: that rule was kept, so a request for an earlier start still begins at the payment.
- **A view that stopped by itself.** An end month that the request does not name is dropped.

## How it works
- **Days** (`prototype/dates.py`). Code reads the range from the words and the model's dates are ignored. A card purchase counts on the day it was made if the bank gives it, otherwise on the posting day; the answer says how many rows used each. A year that is not given is the latest one in the data, and the answer says so. Monthly totals still follow D-003, so a range can differ from a month. A saved view of fixed days changes only if rows for those days arrive late, and says when that happened.
- **Asking back** (`prototype/asking.py`). The model says which payees, payments, categories or meanings a request fits. Code keeps those that exist and shows at most four and "something else". The choice binds the reply to the original request. The model may not ask twice in a row.
- **A change that does not say which payment** (`prototype/pointing.py`), such as "fix that payment". Code asks, with no model call: first which one, then what it should be if that is still missing. The choices are the payments of the answer before, or else the largest ones nobody has explained, one of each payee first. An answer can be picked or typed, and an amount finds the payment. The same question is never asked twice in a row. It also steps in when the model turns such a request down.
- **Language.** A reply is in the language of the message. If that is not clear, it is in the language selected on the page, which every request carries in the `X-Lang` header; the body is not read for it. Short messages typed without accents are now recognised.
- **A view of the answer before** (`prototype/followup.py`). Code reads the stored plan of that answer; no model call. One-off payments use the answer's own rule (`prototype/oneoff.py`), worked out again at every cut, so that view can shrink.
- **What the chat can do** (`prototype/helping.py`). The reply is built from the definitions requests are checked against. A test fails if an operation, filter or fact has no entry, and another runs every example. An example only fills the box.
- **Refusals** carry none of the model's words, and say what to do next.

| Answer | As a view |
|---|---|
| One-off payments, a category, a payee, a range of days, largest categories or payees, fixed and average costs, above average, subscriptions | The same rows |
| Money with no explanation, or a question about both directions | What went out only |
| Overview, changes | Nearest: spending by category |
| Income minus spending | Nearest: spending by month |
| Open installments | Nearest: what those payees were already paid |
| Fees | Nearest: the whole taxes and fees category |

## Checks
- `prototype/tests/`: `test_dates.py`, `test_days.py`, `test_asking.py`, `test_followup.py`, `test_helping.py`, `test_reworded.py`, `test_previews.py`, and 24 turns in both languages in `chat_questions.py`.
- 35 real Haiku calls on a throwaway copy of U1, each reply read. They showed four faults, now corrected: a journey given by its days was counted in one category only; a text gave the month for a range of days; an amount was written in the other language's format; and one payee with two means of payment was asked about twice.
- `test_pointing.py`: 22 vague changes and 10 other vague requests, with a fake model that turns everything down. None ends in a bare refusal. 12 more real Haiku calls on a copy of U1 showed three that still went wrong: two statements of what a payment was, and "clean up my categories". They are corrected, and were checked again with the fake model only.
- `python3 docs/research/scripts/chat_questions_check.py --talk en` counts the calls of these turns; `--yes` makes them.

## Limits
- Not done: weekends, the share of one income, picking a payment by amount or date in one message (a change that names only an amount is now asked about), matching a refund to its purchase, leaving something out of a sum.
- The committed `analyses/u1.md` is older than a counting fix already merged, so a new U1 report differs from it. This increment does not change any of the three reports.

## Correction: one-off payments and the cost answer (2026-12-15)

**What was wrong.** The months in which a payee was paid were counted by decision key, which includes the payment type. A company paid by PIX in January and June and by TED in June had its TED called one-off. Months are now counted by payee: the bank id, or the description where there is no id. Two ids are never joined because the names match.

One-off payments, sum of the period, latest month [data: `docs/research/scripts/one_off_check.py`]:

| User | Before | After |
|---|---|---|
| U1 | 4, R$185,015.12 | 3, R$151,401.86 |
| U2 | 11, R$2,487,745.33 | 10, R$2,404,509.54 |
| U3 | 9, R$342,623.66 | 9, R$342,623.66 |

Earlier months also had a wrong one: U1 from 2026-06, U2 from 2025-11 (two in 2026-03), U3 in 2026-03 and 2026-04. The money moves from one-off to variable; income, spending and every category stay as they were. No report and no saved benchmark result has these figures.

**Every place that counts payees:**

| Place | State |
|---|---|
| `oneoff.split`: page, chat, views of one-off payments | fixed |
| `analysis.view`, by payee: one id under several descriptions was several groups | fixed; two ids printed with the same name still share a group |
| `ui_data.insights`, the largest payee of a category (U1: 67.6% is 86.1%) | fixed |
| `helping`, the payees in the examples | fixed |
| `questions` rankings and repeated payments, `ui_data.asks`, `asking`, `pointing` | right, already by payee |
| `report.commitments`, `ui_data.subscriptions` | right, by charge: one payee can have a fixed bill and other purchases. By payee, real fixed bills disappear and no new one is found |
| `report.open_plans` | right: a plan is one purchase |
| `report.top_unknown`, `run.py` | right: they list decision keys, which is what one answer covers |

**The average of all spending** was sent to the model as "recurring", so a reply called it recurring and typical. Its name now says that it includes one-offs, and a reply that calls it recurring, fixed or typical is turned down.

**A cost answer** has at most five sentences, with those added by code. The other figures stay in the list under it.

`test_oneoff.py` checks every month of the three users when the exports are there (`BENCHMARK_DATA`), and an invented one always. Six real Haiku calls on a copy of U1, three questions about costs: each had four sentences, and none was turned down.
