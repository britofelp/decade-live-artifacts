# 3. Video script

Read the plain paragraphs aloud. Lines that start with **On screen** are cues, not speech.

About 8 minutes 45 seconds: 1,153 spoken words at 140 words a minute, plus 30 seconds of waiting for replies in the demo.

| Starts at | Section | Words |
|---|---|---|
| 0:00 | 1. The problem | 72 |
| 0:30 | 2. The approaches I considered | 173 |
| 1:45 | 3. How it works | 128 |
| 2:40 | 4. What I rejected | 163 |
| 3:50 | 5. Demo, with User 2 | 137, and 30 s of waiting |
| 5:20 | 6. What I measured | 249 |
| 7:05 | 7. Where mine loses | 166 |
| 8:15 | 8. What I would do next | 65 |
| 8:45 | End | |

Each "why" below comes from the [decision log](../docs/decisions.md) or the [log of paths](../docs/worklog/video-log.md). Change any sentence that is not how you would say it.

**Before recording**

1. Start the page with `python3 -m cashflow.web.server --model claude --reset` and choose EN. `--reset` removes answers given on the page before.
2. Say each demo message once, to see the replies. Then press "Back to the original".
3. If a reply differs from the script, read what is on the screen.

## 1. The problem

> **On screen:** `/app`, User 2, August 2026. Scroll slowly from the cards to the monthly chart.

Hi, I'm Felipe. This is a cashflow analysis built from raw Open Finance data: where the money came from, and where it went.

Producing it once is not the hard part. The hard part is the next month. New data arrives, and the person corrects something: that transfer is my rent. The analysis has to update without paying for everything again, without changing its mind, and without forgetting what the person said.

## 2. The approaches I considered

> **On screen:** `/explore`, section "Five engines".

I saw five ways to do it, from fixed rules to pure AI.

At one end, only rules. They are free and always give the same answer, but the first request nobody planned for is the end of the road.

At the other end, the model redoes everything, every month. It is very flexible. But you pay for the whole history each time, and it can give a different answer each time.

In between, there are two. The model can decide each payee once and save it. That is cheap and stable, but the categories are fixed. Or the model can write code that runs every month. New months are free, and it takes many kinds of request. But now the code itself has to be checked.

Mine starts from saving decisions. One decision covers a payee, not a single payment. And I added corrections as stored operations, so a person can change more than a category.

I didn't want to only argue about this, so I built all five and compared them.

## 3. How it works

> **On screen:** the diagram under "How it works" in `README.md`.

A small server plays the bank. I give it a date, and it shows only what existed then. That is how I simulate thirteen months.

Every bank response is saved exactly as it came. From those, code builds a ledger that counts each payment once. That matters, because a card bill shows up in the checking account and again on the card.

Then each payee needs a category. The person's correction wins. Then a stored decision. Then a rule. Only what is left goes to Claude: the cheap model first, the stronger one if the first is unsure. If both are unsure, the answer is "unknown", and the page says so.

Code computes every number. Claude only interprets and writes sentences, and code checks the digits in them.

## 4. What I rejected

> **On screen:** `docs/worklog/video-log.md`. Scroll to each row as you name it.

Some paths I rejected, and why.

Asking the model for the whole report. The cost grows with the history, and nobody can check its sums.

Reusing a decision because something looks similar. July and June look similar too. A wrong match is hard to see, so I use exact matches only.

Sending people's names to the model. The labels might be better. But it is personal data, so names are masked, and I accept more unknowns.

Trusting the bank's labels. On a card, "pagamento" looks like paying the bill. It is actually a purchase. And for User 1, 188 purchases came twice, under two ids.

My first determinism test. It allowed any change that was newly decided, so it could never fail. Now there are two checks: one that can fail, and one that measures.

And showing a large guess as a fact. User 1's two biggest categories turned out to be guesses. Now they are marked "not confirmed", and the page asks.

## 5. Demo, with User 2

> **On screen:** `/app`, User 2, April 2026, "Open questions". Point at the R$1,861,262.64 received from "Business I".

This is User 2 in April. Ninety-seven percent of the money has no explanation, and the page says so at the top. This question covers fourteen payments. Let's say I know it is other income.

> **On screen:** choose "Other income". The page shows money not explained going from 97.0% to 69.3%.

One answer, and the unexplained share drops to sixty-nine percent.

> **On screen:** move to July 2026. The answer now covers 17 payments. Open one, then its source. Then go to March and back.

Now it is July. Three more payments arrived, and they follow my answer. I said nothing again. Each one shows who decided, and the bank response behind it. If I go back to March, the question is open, because in March I had not answered yet.

> **On screen:** move to August. Type "How much did I spend on shopping in July 2026?" (R$4,623.25, in 22 payments). Open "How this was answered". Send the same message again and open it again.

I can also ask. Under the reply, this log shows each step, its time, each Claude call and its cost. Here is the same question again: no calls.

> **On screen:** type "Start tracking how much I spend on my dog". Show the preview, then confirm.

And a correction in plain words. It shows me what would change, and nothing changes until I confirm.

## 6. What I measured

> **On screen:** the table under "What was measured" in `README.md`.

Labelling thirteen months cost eight to ten cents of a dollar per user. Running a month again costs zero, and every byte is the same. When I emptied the store and asked twice, up to seven percent of one user's money got another label. That is the drift that stored decisions prevent. And I gave eight example corrections in April. All eight still held in July. A script picked them, so that is the easy case.

> **On screen:** the table under "Conversations" in `deliverables/4-evaluation.md`.

Then I tested conversations: eighty-two of them, with the right answers locked before any engine ran. I ran my engine against two that lean on the model: one redoes everything each time, the other writes code.

Mine was the steadiest. It gave the same answer in all three runs on seventy-seven questions of eighty-four. The others did that on sixty-seven of eighty-four, and sixty-three of seventy-nine. It also cost less than half, not counting the labelling done before.

But it was not the most often right. On corrections and odd requests, mine got thirty replies of forty. The others got thirty-six and thirty-two. On checking figures, mine got fifteen of twenty-five, against eighteen and nineteen. And when the same question came in other words, mine did worst. The largest single cause is my own code: it sometimes takes an ordinary word for a name.

My first comparison was unfair: my masking hid some information from the other two. I fixed that and ran it again. They got better, and these are those numbers.

## 7. Where mine loses

> **On screen:** `/explore`, section "Where each one breaks".

Mine loses on requests nobody planned for. In my first benchmark there were seventeen requests. Code written by the model did twelve. Mine did seven, then eight after a fix.

Why not choose that one? With mine, a person reads "this is rent, you said so in April". With a script, the reason is inside the code, and each request rewrites the script. That is my judgment, not a result.

Mine can't split one payment in two, leave something out of a total, or match a refund to its purchase.

It also can't explain what the bank doesn't say. For User 2, most of the money goes to or from people, with no reason given. Only the person can answer that. And part of it is my choice: I hide names that may be a person's, so the model can't use them.

And stable is not the same as correct. Nobody has labelled these three users by hand, so I have no accuracy figure for them.

## 8. What I would do next

> **On screen:** back to `/app`, User 2, "Open questions".

First, label a sample by hand, starting with the large amounts. Second, combine the two ideas: keep stored decisions, and when no operation fits, let the model write one small function that only reads. The person checks the result before saving it.

So my position is this. Use the model for judgment, write the judgment down, and let code do the rest. Thanks for watching.
