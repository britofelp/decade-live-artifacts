# Five ways to do it, from fixed rules to pure AI

For a reviewer. We built five engines for the same job: take a month of bank data, label it, add it up, and carry out what the person asks. This page says when each one makes sense. There is no overall winner.

**Where the numbers come from.** Every figure is from [evaluation.md](evaluation.md), in the section named in brackets. It is our own benchmark: 42 cases whose answers were locked before any engine ran, including 17 requests. We built all five engines; a separate Claude Code agent, which had not seen them, wrote the cases and the scoring.

**A second benchmark, of 118 conversations, ran on 2026-12-16 and 2026-12-17** with ours, `ai_code` and `regenerate`, three runs each. On the first 82 cases, after two fixes to ours, ours was level with the best AI engine (175 right of 197 messages in run 1, against 177 and 169), and gave the same answer in every run most often (82 of 84, against 63 of 79 and 67 of 84). The fixes were shaped by those cases, so part of that is fitted. On the 36 cases about U1, U2 and U3, written after, ours was clearly behind: 129 of 222, against 215 and 208. It stayed the cheapest, at about a third of the cost (labelling payees beforehand not included). Across all 118 it gave the same answer in every run most often (101 of 113) only because of the first 82; on the 36 real-user cases it was the least steady (19 of 29, against 25 and 25). [Conversations] The rest of this page is about the first benchmark.

**The first benchmark is older than the code.** The three bugs it found in ours are fixed, and three features were added after the measurement: a request can cover a range of days, it can be about weekends or days of the week, and ours can ask back when a request is unclear. It has not been run again, so nothing here shows whether any of this helps.

**The label figures of the two AI engines may be too low.** Masking took out the bank's words for "same holder" before the AI engines read the rows, while our rule reads them. That is 24 of 1,029 rows, more than the gap between `regenerate` and ours. [A fault in the category figures]

| | `rules_only` | `resolve_once` | `ours` | `ai_code` | `regenerate` |
|---|---|---|---|---|---|
| Who labels | code | AI once, then code | AI once, then code | code the AI wrote | AI, every time |
| Rows labelled right, invented users | 83.1% | 95.3% | 94.8% | 91.7% | 93.4% |
| Requests done, of 17 | 0 | 3, then 4 | 7, then 8 | **12** | 10 |
| Cost of a new month | US$0 | US$0.0007 | US$0.0008 | US$0 | US$0.0087 |
| Cost of a request | US$0 | US$0.0006 | US$0.0007 | US$0.0076 | US$0.0055 |

[Categories; Requests; Cost and time.] "Then" is a second run of `resolve_once` and `ours`, after a fault in their name lookup was corrected. The AI engines also had a second run, after a fault in our instructions to them was corrected. The table shows that second run; in the first, `ai_code` did 6 and `regenerate` 3.

## 1. Fixed rules (`rules_only`)
**How it works.** Code reads the transaction type, the merchant code and the bank's wording. What no rule covers stays `unknown`.

- **Good at:** being free, repeatable and easy to explain. Its sums were all right. [Sums]
- **Bad at:** coverage and requests. It left open 15.7% of rows that the data could settle, and has no way to read a request. [Categories; Requests]
- **A new month:** US$0, about 1 second. [Cost and time]
- **Choose it when** no data may reach a model, or as the first layer of something else. Ours uses it that way.

## 2. Ask once per payee (`resolve_once`)
**How it works.** AI puts each new payee in a fixed category, once, and code reuses that answer. The only change a person can make is to move a payee to another existing category.

- **Good at:** categories. It had the highest share of rows right, 95.3%, level with ours because they share that part. [Categories]
- **Bad at:** anything beyond a relabel. It refused 13 of 17 requests that could be done, then 12. [Requests]
- **A new month:** US$0.0007, about 2 seconds. [Cost and time]
- **Choose it when** the categories are fixed and nobody asks for more. It is simpler than ours and as good at that.

## 3. Ours (`ours`)
**How it works.** It labels like `resolve_once`, then turns a request into one of a few typed operations that code carries out. Each decision and each request is a stored record that code applies every month.

- **Good at:** keeping its word and showing its work. The same input gave the same answer 8 times of 8, no closed item changed without cause, and every total tested opened into its rows (25 of 25). [Sums]
- **Bad at:** requests with no operation for them. [Requests; Where ours loses]
- **A new month:** US$0.0008, about 2 seconds. [Cost and time]
- **Choose it when** people rely on the figures, correct them, and ask where they came from.

## 4. AI writes the code (`ai_code`)
**How it works.** AI sees a sample of rows and writes one script that labels and adds up. The script runs every month without AI, and a request means asking AI for a new version.

- **Good at:** requests. It did 12 of 17, said "done" wrongly on none, and all 21 later checks held. Its sums were all right. [Requests; Sums]
- **Bad at:** labels, a little: 91.7% of rows right, against 94.8% for ours, with 7.6% left open that the data settles. Our masking may explain up to three quarters of that gap. Its totals do not open into rows with a reason. [Categories; Sums]
- **A new month:** US$0, about 1 second. The first month is the slowest of the five, at 88 seconds. [Cost and time]
- **Choose it when** requests are varied, someone can review code, and you can run untrusted code safely.

## 5. AI does everything (`regenerate`)
**How it works.** AI gets every row each month and returns the whole analysis, sums included. Nothing is stored; a request is text added to the prompt.

- **Good at:** flexibility, and reading plain data. It did 10 of 17 requests, got every row of the easy user right, and stated no wrong label for the invented users. [Requests; Categories]
- **Bad at:** arithmetic and staying put. It said "done" wrongly on 3 requests. On the provided users, 63 of 76 monthly totals were right. It changed 98 of 4,119 closed items without cause, and gave fully the same answer to the same input 3 times of 8. [Requests; Sums]
- **A new month:** US$0.0087 and 57 seconds, about ten times ours, because it reads everything again. [Cost and time]
- **Choose it when** you need a one-off look, not a record that others will check next month.

## Why we chose ours
The direction was proposed on 2026-12-09 and accepted on 2026-12-14, before this benchmark ([decisions.md](decisions.md), D-001). The case asks for an analysis that is cheap to repeat, gives the same answer, accepts corrections and can be checked. Only ours and `resolve_once` carried out requests and also opened their totals into rows with a reason behind each, and `resolve_once` stops at relabels.

The benchmark supports part of that choice:

- **Against `regenerate`:** right sums, stable months and a tenth of the cost.
- **Against `rules_only`:** 94.8% of rows right instead of 83.1%.
- **Against `resolve_once`:** nothing on categories. The gain is requests, 8 instead of 4 in the second run.
- **Against `ai_code`:** a record of why each row has its label. On requests, ours loses. Ours also got a few more rows right, but our masking may explain most of that.

The conversations support the same part of the choice, stability and cost. They do not show that ours is more often right: on the cases about the three real users it was right least often. [Conversations]

## What ours gives up
- **Other words for the same question, and the real users' own words.** On the first 82 cases, all wordings of a question agreed 21 times of 30 for ours after its fixes, 23 for `regenerate` and 21 for `ai_code`; on the 36 about the real users, 6 of 12, 7 and 9. There, a bank's card label such as "Restaurante" was sometimes read as our own category of that name, and corrections for one payment picked by its amount or date, or for one label in a month, were refused. [Conversations]
- **Requests nobody planned for.** All 7 wrong refusals in the second run have one cause: there was no operation for them at the time. Examples are weekends against weekdays, leaving some spending out, and setting a refund against its purchase. [Where ours loses]
- **A perfect promise.** 8 of 12 later checks held in the first run and 12 of 14 in the second. One failed because the bank reworded a payment. One request in the second run was reported as done and was wrong. [Requests; Where ours loses]
- **Free new months.** Ours pays a little when a new payee appears; `ai_code` pays nothing. [Cost and time]
- **Simplicity.** Each new kind of request is code that we have to write and test.

## Why not let the model write the code?
On this benchmark's requests, it is the better engine. It did 12 of 17 against our 7, or 8 in the second run. Its new months cost nothing, its sums were right, and what it accepted kept holding. We looked for a failure there and did not find one.

Our reasons for not choosing it are about what surrounds the answer. They are judgments, not results:

- **Checking it means reading code.** With ours, a person sees "this payee is rent, you said so in April". With a script, the reason is somewhere inside it. We never asked it for a trace, so the benchmark does not show that it could not give one. [Sums]
- **A request replaces the whole script.** Ours adds one record and leaves the others alone. The new script could change something nobody asked about, so each version needs a full comparison with the last.
- **It is code nobody wrote, running on bank data.** For this comparison it ran in a restricted process ([sandbox.py](../cashflow/engines/sandbox.py)), which is not a full security boundary. A product would need one.

The gap is large enough to act on. The next thing we would try is both together: keep our stored labels and records, and when no operation fits, let the model write one small read-only function for that request. The person would see its result and its rows before saving it. **This is not built or tested.**

## What these numbers cannot tell you
- The AI engines used Haiku, and ours could also use Sonnet for labels. The requests were not run with the model-written code on Sonnet.
- The version measured is from before the changes of 2026-12-16. It was not run again.
- 17 requests with one wording each are few. One of ours changed its result between runs with nothing else changed.
- The labelled users are invented and small. Nobody has labelled the three provided users, so there is no accuracy for them.
- All five engines got rows already counted once by our ledger. Nothing here shows that AI would count right from the bank's raw files.

The full list is in [evaluation.md](evaluation.md#what-cannot-be-concluded).
