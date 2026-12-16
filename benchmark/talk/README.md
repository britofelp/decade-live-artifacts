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

A turn an engine cannot take is recorded as **not supported**. It is not a wrong answer and is in no
average. `resolve_once` knows a message with a question mark is not for it without asking. For any
other message it has to ask once, and that cost stays in its record.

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

- The page does not mark which amounts are the answer, so all are listed as they are read.
- An amount has rows if it is what opens under the answer: the whole, one month, the monthly average
  or one row. Any other amount has none, and so do the figures of a preview.
- Whatever the page was given is kept beside it in `replies.json`, under `page`.

## The pages

One per property and a summary, with no overall score. Wordings agree if all gave the same outcome
and the same expected amounts. If a reply gave none of those, all its amounts are compared.
