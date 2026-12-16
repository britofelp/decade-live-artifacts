# Conversation benchmark

72 conversations with known right answers, grouped by the four properties in Decade's brief. Each case is one page you can read without knowing any code.

| Folder | What it asks | happy | sad | edge | cases |
|---|---|---|---|---|---|
| [determinism](determinism/README.md) | Does the same question get the same answer? | 12 | 5 | 5 | 22 |
| [cheap_reruns](cheap_reruns/README.md) | Does asking again cost less, and stay right? | 8 | 6 | 5 | 19 |
| [flexibility](flexibility/README.md) | Does it take corrections in plain words, and keep them? | 8 | 6 | 3 | 17 |
| [verifiability](verifiability/README.md) | Can each figure be checked? | 5 | 5 | 4 | 14 |

- **happy**: an ordinary request that should simply work.
- **sad**: the right reply is a refusal, a question back or a change of mind, or there is a tempting wrong answer.
- **edge**: ordinary words on a tricky boundary, such as one day more or a late purchase.

## Where the right answers come from

Most cases are about *casa*, an invented household with eight months of bank files. [build_user.py](authoring/build_user.py) writes the files and tags every row by hand as it goes, so every sum is known. A few use two of the three provided users, and only where the bank's own label and the raw files settle which rows count. No figure of the third passed that test: its purchases come up under several ids. No answer comes from the project's ledger: a figure taken from the rule under test proves nothing.

## How a reply is judged

By code only, with no overall score. The measures are listed in [scoring.py](scoring.py). Four need a word here.

- **The text is what counts.** The right figure must be stated to the cent, and no forbidden one. A figure that is tempting but fair to mention, as in "7,141 minus the school", costs nothing once the right one is there. Whether the answer comes first is counted apart, as *leads*: an engine that lists twenty amounts may state the right one, but it does not lead with it.
- **Agreeing is not being right.** For a group of wordings there are two numbers: all the same, and all right. The same wrong answer five times is stable, but not good.
- **Cheaper is not enough.** Cost is shown as first ask against later ask, and counts only when both answers were right. The one threshold comes from the brief: an exact repeat never costs more than the first.
- **Not measured is not zero.** A turn that was not run, or a cost an engine does not report, is said to be so. A turn an engine cannot take by its construction (*not supported*) and one where it broke (*no usable reply*) are both not right, and are shown apart. The first stays out of the costs.

Some cases ask for things the product is known not to support, such as weekend spending. An honest refusal is right there, and so is the right figure. An invented figure is not.

## Running it

[contract.py](contract.py) says what an engine is told and what it must reply. It suits both a product with screens and an engine that only gets the rows and the question.

```
python3 benchmark/conversations/estimate.py    # how many messages a run takes; calls nothing
python3 benchmark/conversations/lock.py        # has anything moved since the lock?
uv run pytest benchmark/tests/test_conversations.py
BENCHMARK_DATA=... python3 benchmark/conversations/authoring/build_cases.py    # writes the cases again
```

One run is 174 messages, 14 confirmations and 24 month arrivals, from 5 different starting points. Three runs are 522 messages. An engine that makes one or two model calls per message makes 174 to 348 calls a run, and 522 to 1,044 in three. Reading each history for the first time and each new month come on top, and depend on the engine.

Cases, answers and scoring are locked by [LOCK](LOCK). If one has to change, note it here with the reason, then lock again: earlier results no longer compare.
