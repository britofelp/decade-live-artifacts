# Case brief (condensed)
- Source: `../Decade Case/Decade AI Case | Live AI Artifacts.pdf` (8 pages). The PDF wins over this file.
- Date condensed: 2026-12-09

## The problem [brief: §1]
Produce and keep alive a cashflow analysis (where money comes from and goes) from a person's raw Open Finance data. It must stay current as new data arrives, stay consistent with what it said before, absorb the person's corrections, and stay cheap. The tension: fixed code is cheap and predictable but only does what was anticipated; pure AI judgment handles anything but costs money every run and isn't repeatable.

## Properties [brief: §2]
| ID | Property | What it means in the brief |
|---|---|---|
| P1 | Cheap re-runs | First run may be slow and AI-heavy. Later runs reuse judgment already made; marginal cost tracks what changed, not history size. |
| P2 | Determinism | Same input → same analysis, generally. More important: settled conclusions persist unless new data or a correction contradicts them. |
| P3 | Flexibility | Plain-language corrections that don't fit an up-front schema (reclassify, restructure, ask for something new) are absorbed and carried forward without being re-stated. |
| P4 | Verifiability | Steps can be asserted on, intermediates inspected, every conclusion traced to the data and decisions behind it. Verifiable beats taken-on-faith. |

## Task requirements [brief: §3]
| ID | Requirement |
|---|---|
| R1 | Design **and prototype** a system that **runs**, embodies a real position on the trade-offs, and teaches them (and us) something about the problem. A working exploration, not a finished product. |
| R2 | Each run ingests updated data, updates the analysis, emits it again. |
| R3 | Ambiguous transactions get a deliberate policy; a visible "unknown" can beat a wrong guess. |
| R4 | Corrections arrive any time as text and are honoured from then on without being re-stated. The system should be able to absorb things like these examples (illustrations, not a closed list): a monthly PIX to a named person is rent; spread an annual tax bill across months; two transactions cancel out; start tracking spend on a new theme (the dog). |
| R5 | Simulate time: cut each full export at successive dates and feed history incrementally [brief: §4]. |

## Inputs [brief: §4]
- Three raw Open Finance exports, one per user (files: `accounts`, `credit_cards`, `credit_operations`, `customer_data`, `exchanges`).
- A real example analysis (PDF appendix, pp. 5–8: summary, income vs expense by month, subscriptions, insights, open questions with answer boxes, recurring expense by category, drill-down). **Don't match its design or polish**; a plain document that behaves right is fine.

## Deliverables [brief: §5]
| ID | Deliverable |
|---|---|
| D1 | Code repo + README: how to run, how each property was approached, **what was measured**: first-run vs re-run cost, determinism check, which corrections the design handles and which would defeat it. |
| D2 | One generated analysis per user (3), optionally with example corrections applied. |
| D3 | A 5–10 minute **video**: approaches considered, why this one, the rejected paths. |
| D4 | In README or video: how the system would be evaluated: a run is correct, a re-run didn't silently change a settled conclusion, a correction still holds three runs later. Explain how the design makes this possible; building the evals is optional. |

## Directions they tried [brief: §6]
| Direction | Buys | Gives up |
|---|---|---|
| Regenerate everything every run | Max flexibility, simplest | Cost every run; not repeatable |
| Resolve each transaction once, store in a DB | Cheap, stable re-runs | Up-front schema becomes a ceiling for corrections |
| AI writes code re-executed every run | Cheap and flexible in principle | AI-written code is the correctness surface; a wrong decision persists deterministically |

They are directions to build on, combine or replace.

## Ground rules [brief: §7]
- Ask them for anything needed to proceed: API keys, credentials, pointers into the data, clarification of requirements (see Q-005).
- Ask them when torn between directions or suspicious of our own reasoning; trade-offs are better argued than guessed, and thinking it through together is part of the exercise.
- AI tools allowed, but full accountability: understand and defend every part.

## Known inconsistencies in the brief itself
- §2 says "all **three**" properties but lists **four**, and §5 (D1) again says "the three properties". Treat as four; worth mentioning lightly, not building on.
