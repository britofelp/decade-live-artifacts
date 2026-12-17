# Decade AI Case: Live AI Artifacts (cashflow)

Take-home case: design and prototype a system that produces and **maintains** a cashflow analysis from raw Open Finance data, trading off cheap re-runs, determinism, flexibility and verifiability. Summary in `docs/00-case-brief.md`; the PDF is the source of truth.

## Deadline and time budget

Due **≈2026-12-16**. Building starts early: the brief rewards "something that runs" plus measured cost and stability, not a perfect doc set.

| Dates | Work |
|---|---|
| 2026-12-09 → 12-10 | Process setup (≤ 0.5 day) |
| 12-10 → 12-12 | Research + spikes |
| from 12-11 | Walking-skeleton prototype on one user's time cuts, in parallel with analysis |
| 12-14 → 12-16 | README, the video, final verify (the 3 analyses must exist by 12-14) |

Milestones: **12-11** `/decade-build` walking skeleton starts · **12-12** `/decade-plan` the prototype + deliverables (orders the increments, owners and dates for D1–D4) and the skeleton runs on one user's cuts with ledger + warm determinism · **12-13** flips + cost-vs-change measured · **12-14** corrections holding + the 3 analyses (D2) exist · **12-15** README (D1, D4) and video script; video recorded · **12-16 morning** `/decade-verify submission`, re-record the video only if verify changed something, then submit.

**Review rounds:** at most 2 per command run; when a doc is `reviewed` vs `reviewed-with-unresolved` is defined once, in `docs/worklog/process/review-protocol.md` §4 step 6. Process changes after 2026-12-10 need Felipe's OK.

## Layout

This folder is the project root and the future deliverable repo: open Claude Code here so the commands load.

| Path | What it holds |
|---|---|
| `docs/case/decade-ai-case.pdf` | Original brief (source of truth) |
| `data/openfinance/openfinance-{1,2,3}/connection_raw_snapshot/br:openfinance:connection/<uuid>/<uuid>/*.json` | One user each (U1, U2, U3): `accounts`, `credit_cards`, `credit_operations`, `customer_data`, `exchanges`. **Read-only. Committed to the private repository only (D-014).** Quote paths: they contain `:` |
| `docs/` | Brief, research, analysis, plans, verification, decisions. Index: `docs/README.md` |
| `docs/worklog/research/scripts/` | Every script that produced a cited number |
| `docs/worklog/process/` | Review protocol, privacy allowlist, checker scripts |
| `docs/worklog/spikes/` | Throwaway experiments |
| `cashflow/` | The prototype (`/decade-build`); tests in `tests/`, synthetic fixtures only |
| `storage/` | Databases: `main/` (committed, D-014), `work/` and `page/` (git-ignored) |
| `outputs/` | Run outputs: ledgers, generated analyses. **Git-ignored** (D-008) |
| `docs/worklog/build/` | One doc per build increment |
| `.claude/commands/` | `/decade-research`, `/decade-analyze`, `/decade-plan`, `/decade-build`, `/decade-verify` |

## How work flows

Research (+ spikes) → Analysis → Plan (with pre-mortem) → Verify, with **Build running in parallel from 12-11** (D-002: something that runs beats a perfect doc set). Each command fans out to its OMC group and runs `docs/worklog/process/review-protocol.md`. Felipe decides; agents propose.

| Group | OMC agents | Command |
|---|---|---|
| Pesquisa e Busca | `explore`, `document-specialist`, `scientist` (+ `executor` runs the data scripts: `scientist` only computes on numbers pasted into its brief) | `/decade-research` |
| Análise | `architect`, `tracer`, `debugger` | `/decade-analyze` |
| Planejamento e Produto | `planner`, `analyst` | `/decade-plan` |
| Execução + Teste | `executor`, `test-engineer` (+ `debugger` on failures) | `/decade-build` |
| Verificação | `verifier`, `critic` | `/decade-verify` (and the review pass of every command) |

**Mixed-model panel** (plan docs and the final submission only, D-007): `critic` + `verifier` plus `openai/gpt-5.5` and `google/gemini-3.1-pro-preview`, called by the main loop via `mcp__vercel__generate_ai_gateway_text`, teamId `team_EwRJF2OW8ZXj72IKGTWA6NZo` (billed to that team's AI Gateway credits). **Status 2026-12-09:** credits topped up; smoke test passed (GPT-5.5 $0.021, Gemini 3.1 Pro $0.042 per short review). Fallback on 403: `openai/gpt-5-mini` + `google/gemini-2.5-flash`. Details in the protocol.

## Rules

- **Decisions live in one place:** `docs/decisions.md`. Only Felipe moves one to `accepted`. Nothing may contradict an accepted decision without flagging it.
- **Open questions live in** `docs/worklog/open-questions.md`. Propose answers; don't silently settle them. **Ask Felipe first** (AskUserQuestion); whether anything goes to Decade, and how, is his call: never draft or plan outreach unasked.
- **Evidence tags on every claim:** `[data: <file>#<field or query>]`, `[src: <url>]`, `[brief: §n]`, `[dec: D-xxx]`, `[doc: <path>#<section>]`, `[inference]`, `[guess]`. Decision IDs have a hyphen and three digits (`D-002`); brief deliverables don't (`D2`).
- **Numbers are preliminary until reproduced** by a saved script in `docs/worklog/research/scripts/`, or by a logged prototype run (`outputs/` ledger, command in the build doc), run by `executor` or the main loop. Spike numbers can be cited only after their script moves there and is re-run.
- **Writer ≠ reviewer.** The drafter never approves its own doc.
- **Rejected paths are a deliverable** (video, D3): append every path taken or rejected to `docs/worklog/video-log.md`.
- **Privacy:**
  - The exports hold real-shaped personal data. Docs carry **aggregates and counts**, not payee names; CPFs are fully masked (`***.***.***-**`, no digits); never copy `customer_data` fields.
  - **Data position (D-006):** raw data goes **only to Anthropic**: Claude Code agents reading `data/`, and the prototype's own model calls (D-004), which send only the fields a decision needs (minimised). **Nothing reaches a non-Anthropic model or web tool** unless it passes `docs/worklog/process/scripts/privacy_gate.py` first; if it fails, nothing is sent. The README states this position.
  - `data/` and `storage/main/` go to a private repository only (D-014).
- **Dates:** absolute (`2026-12-09`).
