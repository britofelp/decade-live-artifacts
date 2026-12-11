# Open questions

A proposed answer is a guess until Felipe confirms it. "Ask Felipe" marks questions for Felipe first; he decides whether any go to Decade.

| ID | Question | Proposed answer | Status | Raised by |
|---|---|---|---|---|
| Q-001 | Who is the audience: Decade's team judging a case submission, or wider? | Decade's team, as a case submission | open | whiteboard |
| Q-002 | Prototype on the 3 exports, or design only? | Moved to decision D-002 | closed → D-002 | whiteboard; conflicts with brief |
| Q-003 | What cost per user per month counts as "cheap"? | A few cents after the first run | closed → D-005 | whiteboard |
| Q-004 | Structure of the video (and any supporting slides) | Why not all four properties → pipeline → evaluation plan → rejected paths | open | whiteboard (was "Part 2 slides") |
| Q-005 | Which LLM(s) and budget may the prototype use? Do they provide API keys? | Claude Haiku for cheap tier, Sonnet/Opus as frontier; Felipe's own Anthropic key | closed → D-004 | project setup, 2026-12-09 |
| Q-006 | How do we simulate time cuts from one snapshot per user? Cut by `billPostDate` for cards (installments repeat the purchase date)? How do we handle `transactions_current`, forecast dates and `0001-01-01` sentinels? | Cards by `billPostDate`, accounts by transaction date; pending and future items excluded until posted | closed → D-003 | `03-data-reality.md` |
| Q-007 | A card transaction appears in both cc.tx and bill.tx with different date fields: which copy wins? | cc.tx for amounts and FX; bill.tx for bill membership | open, research | `03-data-reality.md` |
| Q-008 | How do we count card-bill payments once (checking debit + card PAGAMENTO credit + bill rows), plus exchanges and loan payments mirrored in account rows? | Card spend counted from card rows; bill payments and mirrors treated as internal transfers | open, research (**first run**) | `03-data-reality.md` |
| Q-009 | What is the counterparty identity key, given the ID churn (same person under several IDs, payees switching CNPJ)? | ID as a strong signal plus name and amount-stream linking; low confidence becomes a question to the person | open, research | `03-data-reality.md` |
| Q-010 | Is one snapshot per user intended, or will there be successive snapshots? | Ask Felipe | closed → D-003 (simulate); asking Decade stays Felipe's call after the first research run | `03-data-reality.md` |
| Q-011 | Apply the 8 process fixes from `verification/2026-12-09-process.md` before the 12-10 freeze? Includes writing `/decade-build` now and accepting D-002 (M1), and restating the data position (M5) | Yes, all; build command now; data stays with Anthropic only, minimised | closed → D-002, D-006 (fixes applied 2026-12-09) | `/decade-verify`, 2026-12-09 |
| Q-012 | Which over-engineering cuts to take (O1)? | Panel on the plan and the final submission only; 2 rounds; recompute only for disputed or headline numbers | closed → D-007 (2 rounds; panel on plan + final only; recompute and blinding kept) | `/decade-verify`, 2026-12-09 |
| Q-013 | Where do the D2 outputs (the 3 analyses) live in the repo, and may they show payee names? R4's example is "a monthly PIX to a named person", but docs carry no payee names | Generated analyses stay git-ignored in `runs/`; the submitted copies mask person names ("Person A") and keep merchant names | closed → D-008 | `verification/2026-12-09-process.md` (M8) |
