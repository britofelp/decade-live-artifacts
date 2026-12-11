# Video log: paths taken and rejected

The backbone of the 5–10 minute video (D3: "the paths you rejected are as interesting to us as the one you took"). Append one row per path. Never edit old rows; if a decision changes, add a new row that supersedes the old one.

| Date | Path | Taken / rejected / open | Why | Evidence |
|---|---|---|---|---|
| 2026-12-09 | Regenerate the analysis with an LLM every run | rejected (proposed) | Costs money every run and isn't repeatable; even temperature 0 isn't deterministic | `[brief: §6]`, `02-prior-art.md` (Thinking Machines) |
| 2026-12-09 | Hand-written rules only | rejected (proposed) | Breaks on the first case nobody planned for; fails flexibility (P3) | `01-brainstorm-state.md` |
| 2026-12-09 | "Compile judgment": the AI decides once, stores a rule, code replays it | open (D-001 proposed) | Best fit on paper. Data shows counterparty IDs and merchant names are weaker keys than assumed | `01-brainstorm-state.md`, `03-data-reality.md` |
| 2026-12-09 | Installments parsed from "03/10" text | rejected | Structured fields `chargeIdentificator`/`chargeNumber` exist; text form is rare and often a date | `03-data-reality.md` (preliminary) |
| 2026-12-09 | Similarity (embedding) cache as the decision key | rejected (proposed) | False positives break determinism | `02-prior-art.md` (GPTCache) |
| 2026-12-09 | Verify the process before any solution work | taken | A blind critic and verifier found the process reviews docs well but has no step that builds or measures the prototype, which is what the brief grades | `verification/2026-12-09-process.md` |
| 2026-12-09 | Build the prototype in parallel from 12-11 instead of after an accepted plan (`/decade-build`, D-002 accepted) | taken | The brief grades running code and measured cost; waiting for research → analysis → plan left no time to build | `verification/2026-12-09-process.md` M1, M2 |
| 2026-12-09 | Mixed-model panel on every decision doc, 3 review rounds | rejected | Time, not money: ~4 working days; panel kept for the plan and the final submission (D-007) | `verification/2026-12-09-process.md` O1 |
| 2026-12-09 | "No data leaves the machine" | rejected | Contradicted D-004; replaced by an honest scope: Anthropic only, minimised, gate for everything else (D-006) | `verification/2026-12-09-process.md` M5 |
| 2026-12-09 | Determinism as "diff must be empty for everything not newly decided" | rejected | Can't fail: a warm re-run measures the cache, a cold one excuses every change. Replaced by warm byte-identical + 0 calls (pass/fail) and a cold differing-label rate (measured) | `verification/2026-12-09-process.md` R2-2 |
| 2026-12-09 | Privacy gate denylist of words from one user only, dictionary words exempt | rejected | Let common shared names through; replaced by fail-closed: every export name word is denied unless a human allowlists it as generic | `verification/2026-12-09-process.md` R2-4 |
