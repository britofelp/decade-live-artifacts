---
description: Research phase (Pesquisa e Busca) — explore, document-specialist and scientist (with executor running the data scripts) answer a question with evidence, then critic + verifier review loops
argument-hint: <research question, e.g. "how ambiguous are PIX transfers across the 3 users?">
---

# /decade-research

Research question: **$ARGUMENTS**

If the question is empty, ask for one with AskUserQuestion, offering the top 3 open items from `docs/worklog/open-questions.md` and the brainstorm's unverified claims as options.

Follow `docs/worklog/process/review-protocol.md` end to end. What is specific to this phase:

## Specialists (spawn in one message, run in parallel)

Give each only the parts of the question it owns. Skip a specialist only if the question plainly has no part for it, and say so in the doc.

| Agent | `subagent_type` | Owns |
|---|---|---|
| Explorer | `oh-my-claudecode:explore` | Where things are: which files/fields in `data/openfinance/openfinance-*` carry what (descriptions, PIX counterparties, installments, bills, dates), and what in `docs/` already covers the question. Locates; doesn't conclude. |
| Doc specialist | `oh-my-claudecode:document-specialist` | **Starts from `docs/worklog/02-prior-art.md`** (seed bibliography) and extends it. External knowledge: Open Finance Brasil API specs (field meanings, `creditDebitType`, `transactionType` enums, bill vs transaction), papers and prior art (ALCHEmist, FrugalGPT, LLM caching, event sourcing, entity resolution), model pricing. Every claim gets `[src: url]`; any number quoted from a paper is checked against the paper itself, not a summary; secondary write-ups (e.g. ZenML summaries) are labelled `secondary`. |
| Scientist | `oh-my-claudecode:scientist` | The analysis design: which measures answer the question, how to define them (what counts as "recurring", "ambiguous", "duplicate"), what would make a result misleading. Then interprets the numbers the data runner returns. Its python_repl can't open files and it must not run Python through Bash, so it computes only on numbers pasted into its brief and never touches `data/`. |
| Data runner | `oh-my-claudecode:executor` | Turns the scientist's measure definitions into Python, saves each script to `docs/worklog/research/scripts/<slug>.py`, **runs** it with `python3 -I "<script>" "<data paths>"` over the three exports, and returns the outputs with the exact command. Masks CPFs in output. |

The scientist runs first (definitions), then the data runner, then the scientist again on the results; explorer and doc specialist run in parallel with that chain.

**Spikes are allowed.** When running something settles a question faster than reading (e.g. "does key X keep the mortgage stream together?"), `executor` may build a throwaway in `spikes/<slug>/`. A spike's number is citable only after its script is moved to `docs/worklog/research/scripts/` and re-run.

Brief each with: the question, the evidence-tag rule from `CLAUDE.md`, the privacy rule, what's already known (cite docs), and "report what you found and what you could not determine; don't recommend a design".

## Review loop specifics

- `oh-my-claudecode:critic` checks: does the answer follow from the evidence? Are sources primary? Any claim missing a tag? Any number from the brainstorm repeated without being checked?
- `oh-my-claudecode:verifier` re-runs every script in `docs/worklog/research/scripts/` the doc cites and confirms the numbers match. A mismatch is a blocker.
- **Cross-model recompute** of the **one or two numbers the answer rests on**. Different model family, same local data: GPT gets definitions and field names only, never values from `data/` (D-006).
  1. The main loop sends `openai/gpt-5.5` (via `mcp__vercel__generate_ai_gateway_text`, teamId in `CLAUDE.md`) **only** the measure definitions and the field schema: field names and types written as prose or a table (`transactionName (string)`, never JSON), **no values**. That message passes the privacy gate first (protocol §4).
  2. Save the returned script as `docs/worklog/research/scripts/<slug>-xcheck.py`.
  3. **Read it before running:** no network, no subprocess, no writes outside the scratchpad. Fix or refuse anything else.
  4. `oh-my-claudecode:executor` runs it with `python3 -I`.
  5. A disagreement with the first script is a blocker until explained.

## Inconsistency focus

Contrast findings with `01-brainstorm-state.md`: list each brainstorm assumption the data **confirms**, **contradicts** or **can't settle**. That table is required in the doc.

## Output

`docs/worklog/research/YYYY-MM-DD-<slug>.md` per the protocol template, plus the scripts. Research proposes no decisions; it may add questions to `open-questions.md` and note which proposed decision (`D-xxx`) its findings strengthen or weaken.
