# Why the review process looks the way it does
- Phase: research (seed, about our method)
- Date: 2026-12-09
- Status: **unreviewed**. Claims marked `unverified` need a quote check before being repeated anywhere else.
- Question / scope: which review mechanisms actually reduce errors in LLM-assisted research and decisions?
- Agents: Explore (web), 2026-12-09

## Answer
- **Checks that run code, the decision log, the human final call and a 3-round cap are well supported.** Keep them.
- **A critic from the same model family as the writer is the weak point.** It favours its own family's output and shares its errors. A critique with no outside evidence adds little.
- Hence: a mixed-model panel for plan docs and the final submission (D-007), evidence required for every blocker or major, a mechanical link check, cross-model recomputes, and disputes settled by running code or by Felipe rather than by a tie-break agent.

## Mechanism by mechanism
| Mechanism | Verdict | Evidence |
|---|---|---|
| LLM critique without outside feedback | Weak | Huang et al. 2023 [src: https://arxiv.org/abs/2310.01798]; Kamoi et al. 2024 (TACL) [src: https://arxiv.org/abs/2406.01297]. Self-Refine [src: https://arxiv.org/abs/2303.17651] gains are on generation tasks, not fact checking. |
| Same-family judge | Needs change | Self-preference: Panickssery et al. 2024 [src: https://arxiv.org/abs/2404.13076]. A diverse panel (PoLL) beats a single judge, with less bias and lower cost: Verga et al. 2024 [src: https://arxiv.org/abs/2404.18796]. Judge biases: Zheng et al. 2023 [src: https://arxiv.org/abs/2306.05685]. |
| Correlated errors across models | Needs change | Kim et al. 2025 (ICML) [src: https://arxiv.org/abs/2506.07962]: models agree on about 60% of their errors, more so within the same provider. **unverified**: exact wording and scope of the 60%. |
| Debate / tie-break agent | Replace with vote or run | Choi et al. 2025 "Debate or Vote" [src: https://arxiv.org/abs/2508.17536]: majority vote explains most gains attributed to debate. Smit et al. [src: https://arxiv.org/abs/2311.17371]. Same-family votes stay correlated, so prefer running code. |
| Executable verification | Strongly supported | CRITIC (ICLR 2024) [src: https://arxiv.org/abs/2305.11738]: tool-grounded critique helps, while tool-free critique is marginal or harmful. AlphaCodium [src: https://arxiv.org/abs/2401.08500]: pass@5 19% → 44%. |
| Citations written by agents | Needs a mechanical check | Rao et al. 2026 [src: https://arxiv.org/abs/2604.03173]: **unverified** exact range, about 3–13% of URLs never existed. Wu et al. 2024 [src: https://arxiv.org/abs/2402.02008]: many cited statements are unsupported. |
| Decision records / pre-mortem | Supported as practice | Nygard 2011 [src: https://cognitect.com/blog/2011/11/15/documenting-architecture-decisions]; Klein, HBR 2007 [src: https://hbr.org/2007/09/performing-a-project-premortem]. Empirical effect sizes not verified. |
| Number of review rounds | 3 is fine | Self-Refine iteration tables show diminishing returns. Without outside feedback, later rounds can make things worse. |

## Where each finding landed
- **Mixed-model panel, evidence required for findings, no tie-break agent:** `process/review-protocol.md` §4.
- **Link check:** `process/scripts/check_citations.py` (§3.5).
- **Cross-model recompute:** `/decade-research`.
- **Pre-mortem:** `/decade-plan`.
