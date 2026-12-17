# The conversation benchmark: running it

The same conversations, turn by turn, on five engines. The cases, the expected answers and the
scoring are in [`../conversations/`](../conversations/), written by someone else. The engines get
only what the person does: the words, the day, and whether it is a new conversation.

```
export BENCHMARK_BUDGET=<the project's model_budget.json>
python3 -m benchmark.talk.run prepare  --model claude --max-calls N
python3 -m benchmark.talk.run estimate
python3 -m benchmark.talk.run pilot    --model claude --name first --max-calls N --max-cost US$
python3 -m benchmark.talk.run run      --runs 1 --more determinism --more-runs 2 --model claude --name first --max-calls N --max-cost US$
python3 -m benchmark.talk.run pages    --name first
```

Without `--model claude` everything runs on fakes. `prepare` copies the stores of the given people from
`storage/main/` (`--main`) and builds those of the two invented ones, which asks the model about each payee the
rules do not know. Everything is kept in `outputs/benchmark-conversations/`, which git ignores.

`pilot` plays four cases on every engine: one per property, with a happy, a sad and an edge case among
them. A `run` with the same `--name` takes them over and does not pay for them again, as long as
nothing in `cashflow/` or `benchmark/` was committed in between. The pilot has its own limit, and its calls count
towards the limit of the run.

`run` shows its estimate and stops if that is above its limits. It also stops at the limits of the
campaign and of the project. The same command then goes on: finished cases are kept, and the calls of
an unfinished one are replayed and not paid again. Only a call that was out when the process was
killed is asked again, since its reply was lost.

## The engines

| | Reads | Keeps from turn to turn | Cannot do, by construction |
| --- | --- | --- | --- |
| `ours` | the store, through the functions behind the page's API | corrections, views, its conversation, its checked readings and texts | |
| `regenerate` | every row and the conversation, at every turn | the words said and the changes confirmed | Use earlier work: every answer costs a whole reading, and nothing makes two answers agree. Its figures are the model's own sums. |
| `ai_code` | a list of payees and 12 sample rows; its function reads every row | the same, and its functions | Use a function for other words: only the same question with the same changes in force finds it. The categories are rules it writes again in each function. |
| `resolve_once` | the store | one category per payee | Answer a question, show a view, spread or cancel a payment, or make a category. |
| `rules_only` | the rows | nothing | Read any message. |

A turn an engine cannot take is recorded as **not supported**, with no model call. It is not a wrong
answer and is in no average. For `resolve_once` that is a message with a question mark, or with none
of the words our product knows a change by. It has to ask the model about any other message, and
refuses if that is no change of category.

## The same for every engine

- The same counted rows, with purchase dates, instalments and the charges listed for later months.
  The first benchmark's AI engines had no purchase dates.
- The counting rules of the contract. The AI engines also get the report's own definitions
  (categories, averages, fixed and one-off spending), built from the product's constants, and no rule
  written for a case.
- Names are masked by the product's own lookup before any model sees them.
- The model is Haiku. Our conversation has no other choice, so there is no Sonnet pass. The
  categories that `ours` and `resolve_once` start from were decided earlier, partly by Sonnet. Those
  calls are part of `prepare` and not of a turn's cost. The AI engines do not get those categories.
- A reply that cannot be used is asked for once more, with the reason in the AI engines. `ours` does
  what its page does and nothing else.
- Confirming and a new month ask no model in any engine.
- An outage or a spent budget stops the run and is never scored. A timeout counts as a reply that
  cannot be used. A fault in an adapter also stops the run.

## What may be used again

Reuse is part of two engines, and both have it on the same terms. `ours` keeps readings and texts as its
page does, in the person's own copy of the store. `ai_code` keeps its functions. Both compare questions in
the same way (letter case, accents and final punctuation aside), and one that leans on the
conversation is found only after the same conversation. What is kept lasts through a new session
inside a case. It never goes to another case, person or run.

So determinism has two parts, shown apart:

- **Asked again inside a case:** the answer may come from reuse.
- **The same turn in every run:** each run starts cold, so this does not measure an engine's own cache.

One thing differs by design. A function runs again in a later month. Our reading of a question about a
period holds for its month only, and a text only while its figures are the same.

The estimate counts this reuse. Its fake reads each new wording as a new plan, so it asks rather too
often for other words, and it counts no reply that has to be asked for again.

## How our reply is put in the contract

- The text is what the page shows before anything is opened, from top to bottom: the answer, what it
  covers, its limits, a suggested view, and the lines of a preview. The folded table of figures under
  an answer and the page's fixed captions are not in it.
- An amount has rows if it is what opens under the answer: the whole, one month, the monthly average
  or one row. Any other amount has none, and so do the figures of a preview.
- A confirmation also keeps the view an answer offers, as its button does.
- Whatever the page was given is kept in `replies.json`, under `page`.

## What is said when a month arrives

The contract has no text for a month that arrives, and no case scores one. If a case wants something
pointed out, it has to be said in reply to a message, for every engine. Only `ours` says something by
itself then: its page shows findings and questions for the person. Every line is kept under
`on_arrival` in `replies.json`, and the pages list those that are new that month. The other engines
are not asked anything.

## The pages

One per property and a summary, with no overall score. The verdicts are the author's
([`scoring.py`](../conversations/scoring.py)). How they are shown was decided before any run, and is
the same for every engine:

- Where a figure is expected, the headline is whether the reply **leads with the right figure**. Beside
  it stands how often the right figure is stated anywhere. That alone says little: a made-up engine
  that lists every amount gets 171 of 174.
- Wordings that agree are shown apart from wordings that are right.
- 36 cases about the three provided users were added after the first results were seen, for the
  reason given on the summary and in [LOCK-HISTORY](../conversations/LOCK-HISTORY.md). They are marked,
  and each table they change is also given without them, that is on the first 82. The ten cases added
  on 2026-12-16, before any run with a model, count with the first 82.
- A cost is never shown without how many of the answers were right.

## What is not covered

No conversation asks about a category of U3's card purchases: the bank lists many of them under a
second id as well, so no such figure passed the author's check against the raw files. U3's twelve cases
use its account, its mortgage, the card's annual fee and the tax on foreign purchases.
