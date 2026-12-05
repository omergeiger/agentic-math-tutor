# ADR index

| Number | Title | Status |
| --- | --- | --- |
| 0001 | Technology stack (S1: Python FastAPI + TypeScript React/Vite) | Accepted |
| 0002 | Agent topology, deterministic orchestrator and LLM provider abstraction with mock | Accepted (human, 2026-12-04) |
| 0003 | Student model and privacy (session-scoped, no PII, no audio, anonymized aggregates) | Proposed (demo design accepted 2026-12-04; pending OQ-06 legal review) |
| 0004 | Curriculum storage, validation and version selection (Amendments 1-3: ladder config versioned per curriculum; v0.4 blocks and checks; v0.5 is the active reference) | Accepted |
| 0005 | RTL/LTR and math rendering (segmenter, KaTeX, isolates, fixture spike; Amendment 1: symmetric student-language rule) | Accepted (human, 2026-12-04) |
| 0006 | Voice pipeline (push-to-talk, free Hebrew ASR candidates, spike gate, live voice out of MVP; Amendment 1: voice is Next for the MVP build) | Accepted (human, 2026-12-04) |
| 0007 | Artifact template library (SVG/React templates, parameters-only insertion, content-free events; Amendment 1: event names, reason codes, `reveals_method`; Amendment 2: Q-E closed, OQ-31) | Accepted (human, 2026-12-04) |
| 0008 | Hosting and deployment (local run, offline mock fallback, real model only for the free try) | Accepted (human, 2026-12-04) |
| 0009 | Engineering toolset (D12: CI, lint, tests, evals, OpenTelemetry content-off, scanning, logging, config; free first, paid items pending human) | Accepted (human, 2026-12-04) |
| 0010 | LLM provider data handling (Anthropic API terms, what may be sent, gate before the first real call) | Accepted for demo scope only (2026-12-05, Amendment 2: T1-T5 verified, $5 per day and $22 cumulative caps; real classes blocked by Q-TEL-1, OQ-06) |
| 0011 | Teacher view data source and guardrails (single-session content-free events, aggregates only at k = 10, switched off; D4 and D9 events) | Accepted (human, 2026-12-04) |

Status review, cycle 16: 0001 and 0004 proposed as Accepted (no open dependency). Staying Proposed: 0002 (real provider gated by 0010), 0003 (OQ-06 legal), 0005 (spike R-1, Architecture approval), 0006 (spike, OQ-16, OQ-21), 0007 (Q-E human answer), 0008 (live mode gated by 0010), 0009 (OQ-26 to OQ-29), 0010 (T1-T5), 0011 (new, needs learning-designer review of item 9).

Status review, 2026-12-04 (human answers to the Architecture review): 0002, 0005, 0006, 0007, 0008, 0009 and 0011 are Accepted by the human. Still Proposed: 0003 (demo design accepted, pending the OQ-06 legal review) and 0010 (demo design accepted, pending Q-TERMS: real model calls blocked until the human verifies T1-T5; $8 reserve confirmed, live calls stop at $22 cumulative of the $30 cap). ADR-0005: the R-1 fixture spike runs before any chat UI work. ADR-0006: voice is Next for the MVP build. ADR-0007: Q-E closed (OQ-31, number line). ADR-0007 Amendment 3 (2026-12-05): session event carries the full allow-list, teacher row shows name and result only; `min_rung_free_response` confirmed; D4 worked-example flag specified. ADR-0007 Amendment 4 (2026-12-05): `interaction` and `step_completed` produce no teacher-view row; ADR-0011 carries a matching clarification note.

Status review, 2026-12-05 (O14(a)): 0010 is Accepted for demo scope only. Gate met: T1-T5 verified 2026-12-04, Console retention check done 2026-12-05, model `claude-sonnet-5-5` configurable, caps $5 per day and $22 cumulative of the $30 cap (whichever first; on cap the tutor says so politely and stops calling the model). Scope: local loopback, adult-typed or synthetic input, nothing persisted. Real classes stay blocked (Q-TEL-1, OQ-06). API key sourcing: `ANTHROPIC_API_KEY` env, else `a local key file outside the repo` outside the repo, never read or printed by agents; this supersedes the earlier "process environment only" wording of ADR-0008 (see ADR-0010 Amendment 2).
