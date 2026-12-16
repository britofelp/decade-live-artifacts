---
description: Analysis phase (Análise) — architect, tracer and debugger weigh designs and competing hypotheses from the research, then critic review loops
argument-hint: <topic, e.g. "how corrections are stored and replayed" or "why PIX X looks like a loan">
---

# /decade-analyze

Topic: **$ARGUMENTS**

If empty, ask with AskUserQuestion, offering the proposed decisions in `docs/decisions.md` that have the least evidence.

Follow `docs/worklog/process/review-protocol.md` end to end. What is specific to this phase:

## Precondition

Analysis stands on research. List the research docs it uses. If a claim the analysis needs has no research behind it, either run a small scoped check via `oh-my-claudecode:executor` (script saved in `docs/worklog/research/scripts/` and run, as in `/decade-research`) or stop and recommend the `/decade-research` question to run first. Never fill the gap with a guess dressed as a finding.

## Specialists (one message, in parallel)

| Agent | `subagent_type` | Owns |
|---|---|---|
| Architect | `oh-my-claudecode:architect` (opus) | Design options for the topic: at least **three** genuinely different ones, including the three directions in the brief's *Directions they tried* table (`00-case-brief.md`, `[brief: §6]`) where relevant. Score each against P1–P4 and R1–R5 with evidence; name what each makes impossible. Interfaces and data shapes, not code. |
| Tracer | `oh-my-claudecode:tracer` | Competing hypotheses where the question is "what is this / why": e.g. a recurring PIX is rent vs loan vs family support. For each: evidence for, against, what data would settle it, confidence. Used also to trace how one transaction would flow through each design. |
| Debugger | `oh-my-claudecode:debugger` | Failure modes: for each design, the concrete inputs that break it (a correction it can't absorb, a re-run that flips a label, a model upgrade, dedupe across cuts, a reversed transaction, the four example corrections in R4). Once code exists, it also reproduces real failures. |

## Review loop specifics

- Reviewed **Claude-only** (critic + verifier, D-007); the mixed-model panel is kept for plan docs and the final submission.
- `oh-my-claudecode:critic` (opus) attacks the recommended option: the strongest case **for a rejected option**, hidden assumptions, and whether the scoring was rigged by the framing. A recommendation that doesn't survive this is downgraded to "leaning".
- Each design is also checked against the data traps in `docs/worklog/03-data-reality.md` (unstable counterparty IDs, card-bill payments counted 2–3 times, category-label merchants, a single snapshot). Each design is checked against all four R4 example corrections; a table of handles / partially / defeats is required (it feeds D1 "which corrections would defeat it").

## Inconsistency focus

Same term, same meaning across docs (e.g. "rule", "decision", "settled", "key"). Add or fix definitions in a *Glossary* section of the doc when a term drifts.

## Output

`docs/worklog/analysis/YYYY-MM-DD-<slug>.md`. It may propose decisions (`proposed`) in `docs/decisions.md` with the rejected alternatives and why: the rejected paths are a deliverable (D3). Append each one to `docs/worklog/video-log.md`.
