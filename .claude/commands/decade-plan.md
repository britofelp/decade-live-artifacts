---
description: Planning phase (Planejamento e Produto) — analyst and planner turn accepted decisions into a traceable plan, then critic review loops until approved
argument-hint: <what to plan, e.g. "the prototype end to end" or "the video script">
---

# /decade-plan

Plan for: **$ARGUMENTS**

If empty, ask with AskUserQuestion (prototype build, evaluation harness, README, video).

Follow `docs/worklog/process/review-protocol.md` end to end. What is specific to this phase:

## Precondition

A plan builds on decisions. List the `accepted` decisions it uses. If it depends on a decision that is only `proposed`, stop and ask Felipe with AskUserQuestion to accept, reject or let the plan carry it as an explicit assumption. Missing research or analysis → name the `/decade-research` or `/decade-analyze` run needed, don't improvise it.

## Specialists, in sequence (the planner needs the analyst's output)

1. **Analyst** — `oh-my-claudecode:analyst` (opus). Turns the goal into requirements: maps every relevant brief ID (P1–P4, R1–R5, D1–D4) to concrete, **testable** acceptance criteria; finds gaps, edge cases, unstated assumptions and scope creep; lists the questions only Felipe or Decade can answer.
2. **Planner** — `oh-my-claudecode:planner` (opus). Writes the plan from the analyst's criteria: ordered steps, each small enough to verify, each with its done-check (a command, a test, a number to compare), dependencies, risks with mitigation, and what is explicitly out of scope. Time-boxed: mark what gets cut first if time runs short. Its brief must say: **write only to `docs/worklog/plans/<file>` and `docs/worklog/open-questions.md`, never to `.omc/`** (its default). After each planner run, check where it wrote and move anything that landed in `.omc/plans/`.

3. **Pre-mortem** (analyst again, before review): "It's 2026-12-16 and the submission failed. Why?" List at least 8 causes: technical, time, misreading the brief, the video, data traps from `docs/worklog/03-data-reality.md`. Each cause maps to a plan step or a risk row. A cause with no step or risk row is a blocker.

## Review loop specifics

- Plan docs get the **mixed-model panel** from the protocol (D-007).
- `oh-my-claudecode:critic` (opus) reviews the plan **and** the analyst's criteria: missing steps, unverifiable done-checks, steps that don't serve any requirement, requirements no step serves, and optimistic estimates. Exit by the protocol's exit and stop rules; the planner (not the main loop) revises.
- The doc must contain a **traceability matrix**: requirement ID → acceptance criterion → plan step(s) → verification method. Any requirement row without a step, or step without a requirement, is a blocker.

## Inconsistency focus

The plan against `decisions.md` (no step quietly reverses an accepted decision), against `00-case-brief.md` deliverables (all of D1–D4 covered or explicitly deferred with reason), and against earlier plans (supersede them explicitly rather than leaving two).

## Output

`docs/worklog/plans/YYYY-MM-DD-<slug>.md`. New decisions the plan needed → `proposed` in `decisions.md`. Paths chosen or dropped → `docs/worklog/video-log.md`. Every step's date must fit the time budget and the **milestones** in `CLAUDE.md`; each deliverable D1–D4 gets an owner command (`/decade-build`, `/decade-plan`, `/decade-verify`) and a date. Report ends with the first step to execute and its done-check.
