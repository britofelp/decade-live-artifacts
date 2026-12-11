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
| 2026-12-11 | Read card `PAGAMENTO` rows as bill payments (the label) | rejected | The spec has no bill-payment `transactionType`; `PAGAMENTO`+`DEBITO` rows are purchases (1,879 / 1,005 / 1,093). Payments are identified by `bill.payments[]` + direction + amount | `research/2026-12-11-q008-count-once.md` §3 |
| 2026-12-11 | Count a bill payment once, as the `bill.payments[]` entry; checking debit and card credits are its mirrors | taken (research finding, not a decision) | A naive checking + card total double-counts 2.5–12.1% of outflow (union of card lists) (checking debits that are bill payments: 4.4–13.9%) | `research/2026-12-11-q008-count-once.md` §2 |
| 2026-12-11 | Card spend from one list only (CC or BT) | rejected | Neither list contains the other for U1/U3; summing both double-counts. Union by transaction ID instead | `research/2026-12-11-q008-count-once.md` §4 |
| 2026-12-11 | Exchanges summed per event | rejected | Events 1 and 4 carry the same value; the unit is the operation (7/7 mirrored by one account debit) | `research/2026-12-11-q008-count-once.md` §6 |
| 2026-12-11 | Model the system as fetch-on-demand from the bank APIs | rejected | OFB call caps (as low as 8 full-history calls per customer per month) and the aggregators' practice (Pluggy, Belvo, Plaid) point to incremental sync into an own store | `research/2026-12-11-q016-sync-model.md` |
| 2026-12-11 | Mock Open Finance transmitter as a local HTTP server + incremental sync into a raw, never-edited landing store (D-009) | taken | Mirrors how receivers really work (Q-016); raw kept byte-for-byte so every number traces to what the bank sent | `research/2026-12-11-q016-sync-model.md`; D-009 |
| 2026-12-11 | Inject synthetic edits/deletions into cuts | rejected | Would alter the sample; updates come from changes already in the data (D-010) | D-010 |
| 2026-12-11 | Serve pending rows flagged, replace when posted (D-012) | taken | Resolves the D-003 / D-010 tension; gives a real update path without altering data | D-012; `research/2026-12-11-q016-sync-model.md` |
