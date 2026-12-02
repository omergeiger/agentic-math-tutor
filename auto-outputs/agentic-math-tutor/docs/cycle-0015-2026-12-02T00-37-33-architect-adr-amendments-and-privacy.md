# Architect turn - ADR amendments, data-handling ADR, privacy summary

- ADR-0007 Amendment 1: event names follow logging.events kinds (interaction, answer_submitted, step_completed, reset; stored: artifact_shown, artifact_event, artifact_failed); six reason codes; `reveals_method` and optional `min_rung` flags; Q-E recommendation (number line).
- ADR-0004 Amendment 2: v0.4 blocks, validator checks, teacher-view labels are string-table entries.
- ADR-0010 (new, Proposed): LLM provider data handling, terms T1-T6 unverified (read via summarising fetch), gate before any real call, budget guard ($30 cap, $8 reserve).
- docs/privacy-design-summary.md (new); ADR-0003 linked.
- Wireframes v0.3: voice control moved to end of input row (W2, W3, W5), W7 redone as P05, W15 open points resolved, LD review resolution table.
- Artifacts README v0.2, equation-balancer and number-line Q-E notes.
- Remaining gaps: teacher-view data-source ADR and NFR-5/D-11 guardrails, W8 reread, ADR-0002/0008 retention wording, no ADR Accepted yet.
