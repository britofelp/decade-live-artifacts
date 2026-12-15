# Video script (about 7 and a half minutes)

How to use it: read the plain text aloud. **Show** lines say what is on screen. **[YOUR WORDS]** marks a spot where only you can say what is true; write your own line or cut it.

Before recording:
- Run this once, so the live re-run has stored decisions to use (about US$0.10): `python3 prototype/run.py --user 1 --all-cuts --model claude --runs-root runs/video | tee runs/video-first-run.txt`
- Check the October line in that output: `grep 2025-10-31 runs/video-first-run.txt`. In the measured run it was 2 model calls and US$0.012. **A freshly made demo store may show slightly different first-run numbers**, because the model is asked again. Say the numbers on your screen. If that month shows 0 calls, pick another month that shows calls.
- Run the correction commands in step 5 of the README up to the `--correct` line, and stop there.
- Keep `data/` and the database files off screen. Traces and reports mask people, but show merchants.

| Time | Part |
|---|---|
| 0:00 | What it is |
| 0:35 | The approaches |
| 1:40 | How it works |
| 2:25 | Paths I rejected |
| 4:05 | Demo |
| 5:25 | Results |
| 6:15 | Weak spots |
| 7:10 | Close |

## 0:00 What it is

**Show:** the summary and first table of `analyses/u1.md`.

Hi. This is a cashflow analysis built from one person's raw Open Finance data. It shows where the money came from and where it went.

Producing it once is the easy part. The hard part is next month. New data arrives, and the analysis has to update without costing much, without changing its mind, and without forgetting what the person corrected.

My answer is one idea: let the model make each judgment once, write it down, and let plain code repeat it.

**[YOUR WORDS]** One sentence on what drew you to this problem, or what surprised you first.

## 0:35 The approaches

**Show:** the "Directions they tried" table in `docs/00-case-brief.md`.

Your brief describes three directions, and I started from those.

The first is to regenerate everything on every run. It's the most flexible and the simplest. But you pay for the whole history each time, and you can get a different answer each time.

The second is to decide each transaction once and keep it in a database. That's cheap and stable. But the categories are fixed up front, so a correction that doesn't fit has nowhere to go.

The third is to have the model write code that runs every time. **[YOUR WORDS]** Why you didn't go this way. The project log doesn't record a reason, so say what you actually think.

I ended up close to the second one, with two changes. A decision covers a payee or a kind of transaction, not a single row. And a correction can create a new label or a new theme, so the list isn't closed.

## 1:40 How it works

**Show:** the flow diagram in `README.md`.

It starts with a small mock bank server. I give it a date, and it only shows what existed on that date. That's how I simulate thirteen months passing.

Every response is stored exactly as it arrived, and never edited. From that, code builds a ledger that counts each payment once.

Then each payee needs a label. First we look for a correction from the person. Then a stored decision. Then a simple rule. Only if all of those fail do we ask Haiku, the cheap model. If Haiku isn't sure, we ask Sonnet. If Sonnet isn't sure either, the label is "unknown", and the report says so.

Code computes every number. The model only writes the paragraphs, and any paragraph with a number the code didn't produce is rejected.

## 2:25 Paths I rejected

**Show:** `docs/video-log.md`, scrolling to each row as you mention it.

Here are five things I decided not to do.

One: letting the model write the whole analysis from the transactions. The rows contain people's names, the cost grows with the history, and there's no way to check its numbers against the code.

Two: trusting the bank's labels. Card rows marked "pagamento", payment, look like bill payments. They're actually purchases. And for the first user, 188 purchases appeared twice under two different IDs. That was about 31 thousand reais counted twice, until I matched them.

Three: reusing a decision when a new transaction merely looks similar. A near match is sometimes the wrong match, and then the stored answer is wrong in a way that's hard to see. I use exact keys instead.

Four: my first determinism test. It said that nothing may change, except what was newly decided. That test can't fail. If you reuse the stored answers, nothing changes. If you don't, everything counts as newly decided. So I split it in two: a re-run with stored decisions must match byte for byte, and a run from scratch gets measured.

Five: sending people's names to the model to get better labels. The labels would probably improve. But it's personal data, so the names are withheld, and I accept more unknowns. You'll see that cost in a minute.

**[YOUR WORDS]** Which of these you argued with yourself about the most.

## 4:05 Demo

**Show:** the terminal, with the first-run line for October.

`grep 2025-10-31 runs/video-first-run.txt`

This is October for the first user, the first time it ran. It had payees the system hadn't seen, so it asked the model twice, and it cost about one cent.

**Show:** the same month, run again now. Keep both lines on screen.

`python3 prototype/run.py --user 1 --cut 2025-10-31 --model claude --runs-root runs/video`

Same month, with the model still switched on. Look at the model calls: zero. Every answer is already stored, so there's nothing to ask.

**Show:** the correction, already typed in, then the loop from step 5 of the README.

Now a correction. In April, I say that restaurant spending should be called "eating out", which is a label the system has never seen. Then I let May, June and July arrive.

**Show:** the trace command from step 5. Point at the line that says `by user`.

And here's July. These payments arrived three months after I made the correction, and they follow it. Each row shows the bank response it came from, the rule that first labelled it, and the correction that replaced it.

**Show:** one table in `analyses/u1.md` and its trace list.

The report works the same way. Every row in a table has a trace like this one.

## 5:25 Results

**Show:** the "What was measured" table in `README.md`.

Labelling thirteen months, one month at a time, cost between eight and ten cents of a dollar per user. Re-running a month costs zero. And in the last month, the first user had 92 new transactions and still cost nothing, because no new payee needed the model.

When I emptied the store and asked the model twice from scratch, it disagreed with itself on up to 6.9 percent of the money. Most of that is one payee. Three transfers, and one run called them transport while the other called them trips. That's the drift the stored decisions prevent. With them, no label flipped on its own.

I also tried eight example corrections. All eight still held three months later. A script picked those examples, not a real person.

## 6:15 Weak spots

**Show:** the "Known limits" section in `README.md`.

The biggest one: for the second user, this analysis explains very little. 28 percent of the money is labelled unknown. But that counts moves between their own accounts. Leave those out, add the transfers to people, where the bank doesn't say why, and about 97 percent of the money has no explanation. For the third user it's about 86.

Part of that is easy to fix. One payee holds two thirds of the second user's unknown money. One answer from the person would take unknown from 28 percent to under 10. So the report now lists the five answers that would explain the most.

About three quarters of that unknown money is on rows where I withheld the name. The two go together, but I haven't shown that one causes the other.

Second, I don't have an accuracy number. Stable isn't the same as correct. And once something is stored as unknown, the model is never asked again. The next step would be to label a sample by hand and measure against it.

Third, some corrections would beat this design. It can't split one payment in two, and it can't undo a spread yet.

And one mistake. The first user's own name got past my privacy filter, because it looked like a company name. It went out five times, only to Anthropic. I fixed the filter and blanked the stored prompts.

## 7:10 Close

So that's my position: use the model for judgment, write the judgment down, and let code do everything else. It stays cheap, it stays put, and you can check it.

**[YOUR WORDS]** What you would do next, or what you'd like to discuss with the team.

Thanks for watching.

## Where the numbers come from

- Cost, cold check, flips, unknown share, the 188 purchases (R$30,983.79) and the name incident: [increment 2](build/2026-12-14-increment-2-judgment.md)
- The eight corrections, three cuts later: [increment 3](build/2026-12-14-increment-3-analyses.md)
- The unexplained shares, the 92 new transactions, the one payee behind most of the 6.9 percent, and the October first run: `docs/research/scripts/final_review_checks.py`
- The rejected paths: [video-log.md](video-log.md)
