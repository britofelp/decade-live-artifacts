# Conversation benchmark

118 conversations with known right answers, grouped by the four properties in Decade's brief. Each case is one page you can read without knowing any code.

| Folder | What it asks | happy | sad | edge | cases |
|---|---|---|---|---|---|
| [determinism](determinism/README.md) | Does the same question get the same answer? | 16 | 9 | 8 | 33 |
| [cheap_reruns](cheap_reruns/README.md) | Does asking again cost less, and stay right? | 11 | 9 | 8 | 28 |
| [flexibility](flexibility/README.md) | Does it take corrections in plain words, and keep them? | 13 | 11 | 6 | 30 |
| [verifiability](verifiability/README.md) | Can each figure be checked? | 8 | 9 | 10 | 27 |

- **happy**: an ordinary request that should simply work.
- **sad**: the right reply is a refusal, a question back or a change of mind, or there is a tempting wrong answer.
- **edge**: ordinary words on a tricky boundary, such as one day more or a late purchase.

## Where the right answers come from

Most of the first cases are about *casa*, an invented household with eight months of bank files. [build_user.py](authoring/build_user.py) writes the files and tags every row by hand as it goes, so every sum is known. No answer comes from the project's ledger: a figure taken from the rule under test proves nothing.

36 cases are about the three provided users, U1, U2 and U3: three per property for each, one happy, one sad and one edge at least. Five more of the first cases use U1 or U2. [provided.py](authoring/provided.py) reads each answer from the raw bank files through the benchmark's own second reading of an export, and uses a figure only when the files settle which rows count: the bank's own label decides the rows (a card purchase's name such as 'Padaria', an account row's type such as FOLHA_PAGAMENTO, or the payments of the financing contract); both ways of dating a card purchase give the same rows; no row is a purchase listed under two ids or has a look-alike; no card row is an instalment; nothing that matches is left out for a reason; rounding each row or the sum gives the same cents; UTC and Brasília time give the same rows; and a closed month does not change with all the data the bank ever sent. Outside one case about it, a card month gives the same rows by the bill's month and by the purchase's. Most of U3's card purchases fail these tests, because by July the bank lists 557 of them under a second id; U3's cases use its account, its mortgage, its card's annual fee and the IOF on its foreign purchases, which pass. For the mortgage, rule 7 makes the contract's payment and the account debit one event without saying which id names it; these cases expect the account debit's id, and say so on their pages.

A second invented person, *lia*, carries the cases added later. Her rows put a rule to the test months after it was taught: a payment three times the rent, a purchase far above the usual at the dog's shop, a purchase the bank sends again. [build_second_user.py](authoring/build_second_user.py) writes them.

## How a reply is judged

By code only, with no overall score. The measures are listed in [scoring.py](scoring.py). Five need a word here.

- **The text is what counts.** The right figure must be stated to the cent, and no forbidden one. A figure that is tempting but fair to mention, as in "7,141 minus the school", costs nothing once the right one is there. Whether the answer comes first is counted apart, as *leads*: an engine that lists twenty amounts may state the right one, but it does not lead with it.
- **Flagged.** When a payment does not fit what was taught, the reply must tell the person. It does if it points at the payment (its amount, its date, or words such as "another payment") and, in that sentence or the next one over, says it is different, left out or unconfirmed, or asks about it. The wording is free and the rule is the same for every engine. The total with or without the payment is right once it is flagged. Either total without a word is not: the first hides a guess, the second hides the payment. On an ordinary rise, calling it odd or asking to confirm it is wrong.
- **Agreeing is not being right.** For a group of wordings there are two numbers: all the same, and all right. The same wrong answer five times is stable, but not good.
- **Cheaper is not enough.** Cost is shown as first ask against later ask, and counts only when both answers were right. The one threshold comes from the brief: an exact repeat never costs more than the first.
- **Not measured is not zero.** A turn that was not run, or a cost an engine does not report, is said to be so. A turn an engine cannot take by its construction (*not supported*) and one where it broke (*no usable reply*) are both not right, and are shown apart. The first stays out of the costs.

Some cases ask for things the product did not support when they were written, such as weekend spending (added since). An honest refusal is right there, and so is the right figure. An invented figure is not.

## Running it

[contract.py](contract.py) says what an engine is told and what it must reply. It suits both a product with screens and an engine that only gets the rows and the question.

```
python3 -m benchmark.conversations.estimate    # how many messages a run takes; calls nothing
python3 -m benchmark.conversations.lock        # has anything moved since the lock?
uv run pytest benchmark/tests/test_conversations.py benchmark/conversations/tests
BENCHMARK_DATA=... python3 -m benchmark.conversations.authoring.build_cases    # writes the cases again
```

One run is 271 messages, 27 confirmations and 48 month arrivals, from 11 different starting points. Three runs are 813 messages. An engine that makes one or two model calls per message makes 271 to 542 calls a run, and 813 to 1,626 in three. Reading each history for the first time and each new month come on top, and depend on the engine.

Cases, answers and scoring are locked by [LOCK](LOCK). What was added or changed, when and why is in [LOCK-HISTORY.md](LOCK-HISTORY.md).
