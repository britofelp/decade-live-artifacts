# Brainstorm state (from the claude.ai whiteboard)
- Phase: input snapshot
- Date: 2026-12-09
- Source: claude.ai chat "Brainstorming ideas and slides" (`31799a31-…`) and its whiteboard "Decade AI Case · cashflow challenge brainstorm". The board is the live version; this is a frozen copy for the commands to check against.
- Status: **unreviewed**. Nothing here is decided; see `decisions.md`. The board content below is frozen; corrections live in `02-prior-art.md` and `03-data-reality.md`.

> **Contradicted or qualified since 2026-12-09:**
> - The stable PIX key is partial: IDs churn.
> - The merchant fallback fails on cards: names are mostly category labels.
> - Installments come from structured fields, not "03/10".
> - Rent detection: few such streams, and money often flows both ways.
> - Card-bill payments are counted 2–3 times.
> - There is only one snapshot per user.
> - ALCHEmist and FrugalGPT figures are best-case.
>
> See `03-data-reality.md` and `02-prior-art.md`.

## Working hypothesis
"Compile judgment": AI decides once per new situation, the decision is stored as a rule, plain code replays it every later run. Combines *LLM writes the rules* (ALCHEmist) with a *model cascade* (FrugalGPT). Claimed: all four properties hold in steady state; only first sight of something new costs a model call. [inference: not yet measured]

## Options considered (spectrum)
1. Hand-written rules: free, testable; breaks on the first unplanned case.
2. Trained classifier: cheap to run; needs labels, hard to explain, retrain for new categories.
3. LLM writes the rules (ALCHEmist): board cites "$1,200 → $0.70" from the paper [src: ALCHEmist paper, **unverified**]; rules readable; only as good as cases seen.
4. Model cascade (FrugalGPT): "up to 98% cheaper" [src: FrugalGPT paper, **unverified**]; still a model call per new row.
5. LLM on every row: handles anything; pays every run, not repeatable.

## Why the properties conflict
Flexibility pulls against the other three; cost, determinism and verifiability reinforce each other (anything written down is cheap to replay, repeatable, testable). The real question: how fast does new judgment become something written down?

## Pipeline sketch
1. Ingest & normalise (dedupe across cuts by ID, parse installments like 03/10, match own-account transfers)
2. Stable key (PIX → counterparty CPF/CNPJ; else clean merchant + type + amount band)
3. Resolve new keys, cheapest first: existing rules → person's past labels → cheap model → frontier model → "unknown" + reason. A model answer becomes a rule.
4. Decision log: append-only; what, scope, who, confidence, evidence, model version, what it replaces
5. Compute analysis in plain code
6. Model writes the prose only from computed numbers; cached per section

Side notes: PIX rent vs loan heuristics; corrections → typed operations (reclassify, split, merge, rename, add_view) confirmed by the person, with model-written new operations gated by tests; "settled stays settled" reopening triggers.

## Evaluation sketch
Time-cut runs are the test suite. Measure per cutoff: cost per run vs rows changed; flip rate (target 0); correction persistence; unknown rate and accuracy vs a hand-labelled sample; traceability.

## Ideas parked
Event-sourced decision log · hysteresis on settled labels · cache model calls by input hash + model version · shared CNPJ→category registry (never CPFs) · ask the single most valuable question · snapshot diff as regression test · rule coverage % as health metric · frozen test set before a model upgrade.

## Conflicts with the brief already visible
- Board's open question "prototype or design only?" with guess "design, plus one small run on one user": **conflicts with R1 and D2** (a running prototype and an analysis for all three users are required).
- Board talks about a **deck/slides**; the brief asks for a **video** (D3) and a README (D1). Slides can support the video but aren't a deliverable.
