# The conversation benchmark: running it

The same conversations, turn by turn, on five engines. The cases, the expected answers and the
scoring are in [`../conversations/`](../conversations/), written by someone else. The engines get
only what the person does: the words, the day, and whether it is a new conversation.

```
export BENCHMARK_DATA=<the folder with openfinance-1, -2 and -3>
export BENCHMARK_BUDGET=<the project's model_budget.json>
python3 -m benchmark.talk.run prepare  --stores DIR --model claude --max-calls N
python3 -m benchmark.talk.run estimate --stores DIR --runs 3
python3 -m benchmark.talk.run run      --stores DIR --model claude --name first --runs 1 --max-calls N --max-cost US$
python3 -m benchmark.talk.run pages    --name first
```

Without `--model claude` everything runs on fakes. `prepare` copies the stores of the three given
people (`--main`) and builds the invented one's, which asks the model about each payee the rules do
not know. `run` shows its estimate and stops if that is above its limits. Every reply of the model is
kept in `runs/benchmark-conversations/`, which git ignores. The same command goes on where it stopped.

## The engines

| | Reads | Keeps from turn to turn | Cannot do, by construction |
| --- | --- | --- | --- |
| `ours` | the store, through the functions behind the page's API | corrections, views, its conversation | |
| `regenerate` | every row and the conversation, at every turn | the words said and the changes confirmed | Use earlier work: every answer costs a whole reading, and nothing makes two answers agree. Its figures are the model's own sums. |
| `ai_code` | a list of payees and 12 sample rows; its function reads every row | the same, and its functions | Use a function for other words: only the same question (letter case and punctuation aside) with the same changes in force finds it. The categories are rules it writes again in each function. |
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

## How our reply is put in the contract

- The text is what the page shows before anything is opened, from top to bottom: the answer, what it
  covers, its limits, a suggested view, and the lines of a preview. The folded table of figures under
  an answer and the page's fixed captions are not in it.
- An amount has rows if it is what opens under the answer: the whole, one month, the monthly average
  or one row. Any other amount has none, and so do the figures of a preview.
- A confirmation also keeps the view an answer offers, as its button does.
- Whatever the page was given is kept in `replies.json`, under `page`.

## The pages

One per property and a summary, with no overall score. The verdicts are the author's
([`scoring.py`](../conversations/scoring.py)). How they are shown was decided before any run, and is
the same for every engine:

- Where a figure is expected, the headline is whether the reply **leads with the right figure**. Beside
  it stands how often the right figure is stated anywhere. That alone says little: a made-up engine
  that lists every amount gets 171 of 174.
- Wordings that agree are shown apart from wordings that are right.
- A cost is never shown without how many of the answers were right.

## What is not covered

No conversation uses U3. No figure about U3 passed the author's check against the raw files, because
its purchases come up under several ids. So these results say nothing about U3.
