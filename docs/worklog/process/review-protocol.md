# Review protocol (shared by every phase command)

References: sections are `§N` (e.g. §3.5, §7); steps inside the review loop are `§4 step N`.

Every `/decade-*` command follows these steps. The command file says only what differs for its phase.

## 1. Load context (main loop, before spawning anything)

Read: `CLAUDE.md`, `docs/00-case-brief.md`, `docs/decisions.md`, `docs/open-questions.md`, `docs/README.md`, and every doc whose index line or title names the topic (list them in the doc's *Depends on*). Note which decisions are `accepted` (binding) vs `proposed`.

If the request is ambiguous in a way that changes the work, ask **one** question with AskUserQuestion before fanning out. Otherwise state the assumption in the output doc and go.

## 2. Fan out (parallel)

Spawn the phase's specialists in **one message** so they run concurrently. Each brief states: the goal, the files to read, what is already known (so it isn't redone), the evidence-tag rule, the output shape, and what's out of scope. A brief never contains the expected conclusion: give the question, not your hypothesis.

## 3. Synthesise a draft

Merge the specialists' reports into the phase's doc template. Where two specialists disagree, keep both positions with their evidence: don't average them.

## 3.5 Mechanical checks (before any reviewer)

- `python3 -I docs/process/scripts/check_citations.py <doc>` checks that every `[src: url]` resolves. Each URL it reports as `unverifiable` (PDF, JS-rendered or bot-blocked) gets one WebFetch from the main loop, and the result is recorded in the doc. A dead link the answer depends on is a **major**; any other is a minor.
- Scripts the doc cites are **not** re-run here: the verifier re-runs them independently in §4 step 1 (writer ≠ reviewer). A mismatch there is a **blocker**.

## 4. Review loop (max 2 rounds, D-007)

### Who reviews

| Doc type | Reviewers |
|---|---|
| Research, analysis, build, `/decade-verify` (except the final submission) | **Claude-only:** `oh-my-claudecode:critic` (opus) + `oh-my-claudecode:verifier` |
| **Plan docs and the final submission** (D-007) | **Mixed-model panel:** the two above, plus `openai/gpt-5.5` and `google/gemini-3.1-pro-preview` |

A panel round whose privacy gate failed also runs Claude-only, and the report says so (see below).

**The panel's external jurors are called by the main loop**, because subagents may not have the MCP server. The tool is deferred: load it first with ToolSearch (`select:mcp__vercel__generate_ai_gateway_text,mcp__vercel__list_ai_gateway_models`). Each juror is one call to `mcp__vercel__generate_ai_gateway_text` with:
- teamId from `CLAUDE.md`
- `maxOutputTokens: 16000`
- the rubric below as `system`

The message holds the draft, the citation-check output and `docs/decisions.md`, plus the *Review log* from round 2 on. A message can be at most 100k characters and a whole call 200k. Never send source texts or anything from `data/`.

**Privacy gate first** (D-006: only non-Anthropic models are gated). Write the exact message to a scratchpad file, run `python3 -I docs/process/scripts/privacy_gate.py <file>`, and on PASS send that file's contents **as read back from the file**, not retyped. `warn` lines don't block; glance at them. If it fails:
- A hit on a generic term (not a person, not a value from `data/`): add the term to `docs/process/allowlist.txt`, note it in the *Review log*, re-run the gate. Never allowlist a name or a number.
- Anything else: send nothing. That round runs Claude-only, the *Review log* says so, and the §7 report counts gate-failed rounds, so the panel never vanishes silently.

Schemas sent to an external model are written as prose or a table (`transactionName (string)`), never as JSON, which the gate rejects by design.

**Blinding** (before the gate). Strip agent names and the *Agents* header line, and replace the owner's name with "the owner" (it also occurs in the exports, so the gate blocks it by design). Present the draft as "a document by an unknown author".

**Failed juror.** A reply with `finishReason: length`, or one that is cut off or not in the format, counts as a failed juror, not as "no findings". Retry once with a shorter message. If it fails again, record it and continue with the others.

**Model IDs.** Check them once per session with `mcp__vercel__list_ai_gateway_models` before the first call. If a model returns 403 (free tier), fall back to `openai/gpt-5-mini` + `google/gemini-2.5-flash`, and note the fallback in the *Review log*.

### Rubric (same for every reviewer)

> You review a document for a take-home engineering case. For each problem return: `severity` (blocker | major | minor), `location`, `finding`, `evidence`. A blocker or major MUST carry evidence: a failing command or mismatch, a quote with its URL, or a pointer to a decision or brief ID (decisions are `D-001`…, with a hyphen and three digits; brief IDs are `P1`–`P4`, `R1`–`R5` and deliverables `D1`–`D4`). Without it, label the finding `opinion`. Also flag claims with no evidence tag, numbers not tied to a script, and conclusions that don't follow from the evidence. From round 2: for each item in the review log, say `fix confirmed`, `fix wrong`, `rejection accepted` or `rejection refused`. End with exactly one line: `EXIT: yes` (no blocker or major left) or `EXIT: no`.

### Steps

1. **Run the reviewers.**
   - Spawn the critic and the verifier in one message. The verifier recomputes or re-runs the doc's numbers and runnable claims independently.
   - For plan docs and the final submission (D-007), call the two external jurors in parallel.
   - Each reviewer gets the draft, not your opinion of it.
2. **Merge the findings.**
   - A finding is **binding** if 2 or more reviewers raise it, or if 1 raises it with executable evidence (a failing command or a number mismatch).
   - **Claude-only rounds** (see *Who reviews*): there are only two reviewers, so a finding is also binding if the critic or the verifier raises it with any evidence the rubric accepts (quote with location, decision or brief ID).
   - **Command-defined blockers:** a finding that a command file explicitly defines as a blocker (e.g. `decade-plan.md`'s pre-mortem and traceability rules) is binding when any one reviewer raises it with a quote.
   - **Dedupe:** the main loop merges duplicates; when unsure whether two findings are the same, it keeps both (never splits one to dodge the 2-reviewer test).
   - Findings labelled `opinion` go to Felipe in the report, not into fixes. Non-binding findings with evidence go to *Unresolved* with a one-line note; they never block exit.
3. **Settle disputes.** A dispute over a **fact** is settled only by running code or fetching the primary source; if neither is possible, Felipe decides. A dispute over **judgment** goes to Felipe through AskUserQuestion. A tie-break agent never settles it, because same-family samples share errors.
4. **Fix.**
   - Fix every binding blocker and major.
   - A rejected finding gets a one-line reason in the *Review log*.
   - You never lower a severity yourself.
5. **Review the review log (round 2 on).** All reviewers see the *Review log*. A rejected blocker or major stays open until the reviewer that raised it accepts the reason, or Felipe overrides it.
6. **Exit and status** (the only rule; `CLAUDE.md` points here). Reviewers' `EXIT` lines are advisory; the binding test decides.
   - **`reviewed`**: a round found **no** binding blocker or major, and every earlier fix was confirmed by the reviewer that raised it (`fix confirmed`). Stop.
   - **A round that led to fixes forces another round**, so a reviewer, not the writer, confirms each fix (writer ≠ reviewer).
   - **`reviewed-with-unresolved`**: that next round would be round 3, or round 2 still has something binding open. Stop; list every open item and every unconfirmed fix in *Unresolved* and in the report, never hidden. A third round needs Felipe's OK (D-007).
   - A binding **blocker** still open after round 2 also goes to Felipe with AskUserQuestion (fix now, accept the risk, or drop the doc) before anything builds on the doc.
7. **Record cost.** For each external juror call, note the dollar cost the gateway reports in the reply (fall back to tokens × the price from `list_ai_gateway_models`) in the *Review log*.

## 5. Inconsistency sweep (always, even if the review was clean)

Check the new doc against, and list every conflict in its *Inconsistencies* section:

- `docs/00-case-brief.md` (does it still answer what the brief asks?)
- `docs/decisions.md` (does it contradict an accepted decision, or quietly assume a proposed one?)
- the other docs on the topic (same number, same name, same definition everywhere?)
- itself (a figure or term used two ways)

An inconsistency is fixed in place if it's this doc's error; otherwise it's reported, and a proposed fix goes to `docs/open-questions.md`.

## 6. Write and index

- Save to `docs/<phase>/YYYY-MM-DD-<slug>.md` using the header below (`/decade-verify` uses its own header; its command file says which bullets of this step apply).
- Add a line to `docs/README.md`.
- Proposed decisions → `docs/decisions.md` with status `proposed`. New questions → `docs/open-questions.md`.
- Keep scripts that produced numbers in `docs/research/scripts/` and name them in the doc.
- For every path the doc takes or rejects, append a row to `docs/video-log.md`: date, path, taken or rejected, why, evidence.

```markdown
# <Title>
- Phase: research | analysis | plan | build | verification
- Date: YYYY-MM-DD
- Status: draft | reviewed | reviewed-with-unresolved
- Question / scope: <one line>
- Depends on: <docs and decision ids>
- Agents: <who ran, review rounds>

## Answer (3–6 lines, the conclusion first)
## Body
## Inconsistencies
## Unresolved
## Review log (round, finding, severity, fix or reason rejected)
```

## 7. Report to the user

Three to six lines: the answer, what changed in decisions/questions, anything unresolved, the number of gate-failed (Claude-only) panel rounds, the doc path. Then, if there is a decision only the user can make, ask it with AskUserQuestion (2–4 options, recommended first).
