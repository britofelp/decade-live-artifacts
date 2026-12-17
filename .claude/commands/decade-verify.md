---
description: Verification phase (Verificação) — verifier collects evidence and critic attacks a plan, doc set or built work; returns PASS / PASS WITH ISSUES / FAIL
argument-hint: <target: a doc path, "all docs", "the prototype", or "submission">
---

# /decade-verify

Target: **$ARGUMENTS**

If empty, ask with AskUserQuestion: latest plan, all docs (consistency audit), the prototype, the full submission.

Follow `docs/worklog/process/review-protocol.md` §1, §3.5, §5 and §7, and from §6 only: save, index in `docs/README.md`, new questions → `open-questions.md`, one `video-log.md` row if the verdict changes a path. No proposed decisions. Steps 2–4 are replaced by the passes below, because here verification **is** the work. This command reviews; it does not fix. Fixes go back through the phase that owns the doc (or, for the process itself, the main loop with Felipe's OK).

## Passes (verifier and critic in one message, in parallel; they don't see each other's output)

**Verifier** — `oh-my-claudecode:verifier`. Evidence only, nothing on faith:
- Re-run every cited script and command; compare outputs with the numbers in the docs.
- For built work: run the prototype on a capped sample (all cuts of one user, plus 2 cuts of each other user; more only with Felipe's OK, since real runs cost API money); run the tests; record first-run vs re-run cost, the determinism check (same input twice → diff), the flip count across cuts, and whether each R4 correction holds for 3 later runs.
- Trace three random conclusions in a generated analysis back to transactions and decisions. A conclusion that can't be traced fails P4.
- Output a checklist: each claim → `verified | contradicted | unverifiable` with the evidence.

**Critic** — `oh-my-claudecode:critic` (opus). Adversarial read:
- Requirement coverage: every brief ID (P1–P4, R1–R5, D1–D4) is met, partially met with reason, or missed.
- Internal consistency across **all** of `docs/`: one decision per topic, same numbers everywhere, terms used one way, no doc contradicting an accepted decision, no stale doc left un-superseded.
- Claims without evidence tags, guesses presented as findings, rejected alternatives missing (D3 needs them).
- Would a Decade reviewer find this defensible? The two hardest questions they'd ask, and whether the docs answer them.

## Merge and verdict

Combine both lists and dedupe. Keep each finding at the severity its author gave; the main loop never lowers one. If verifier and critic disagree on an item, settle it the way the protocol says (§4 step 3, *Settle disputes*): a **fact** only by running code or fetching the primary source (else Felipe decides); a **judgment** goes to Felipe through AskUserQuestion. No tie-break agent.

When the target is the **final submission** (due the morning of 2026-12-16, per `CLAUDE.md` milestones), the mixed-model panel from the protocol also reviews it, if the privacy gate passes.

Assign every major an owner phase and the command that fixes it before giving the verdict.

**Rounds:** one verify pass per run. After fixes, run `/decade-verify` again on the same target; that re-run is the confirmation (writer ≠ reviewer).

Verdict:
- **PASS**: no blocker or major.
- **PASS WITH ISSUES**: majors exist, each with an owner and a next command.
- **FAIL**: any blocker, or any major left without an owner.

## Output

`docs/worklog/verification/YYYY-MM-DD-<slug>.md` with this header (not the protocol's): Title, Phase: verification, Date, **Verdict**, Scope, Depends on, Agents and rounds. Then a 3–6 line *Answer*, the findings table (severity, finding, evidence, owner phase, suggested command to fix). Update `docs/README.md`. Don't edit the verified docs themselves; issues that need Felipe's call go to `open-questions.md`.
