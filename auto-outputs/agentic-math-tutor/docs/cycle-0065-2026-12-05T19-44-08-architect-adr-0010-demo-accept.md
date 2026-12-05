# Architect turn - ADR-0010 accepted for demo scope (O14a)

- ADR-0010 set to Accepted for demo scope only (Amendment 2, 2026-12-05). Gate table: T1-T5 verified 2026-12-04, Console retention check done 2026-12-05.
- Budget recorded: model `claude-sonnet-5-5` (configurable); caps $5 per day and $22 cumulative of the $30 cap, whichever first; polite stop at a cap.
- Key sourcing recorded: `ANTHROPIC_API_KEY`, else `a local key file outside the repo` (outside the repo). Supersedes the old "process environment only" wording. The key is never read, printed or copied by agents.
- Real classes stay blocked (Q-TEL-1, OQ-06).
- Also updated: ADR-0002 status cross-reference, `adr/README.md`, `architecture.md` status rows.
- Follow-up: ADR-0008 still has the old key wording (Accepted, so not rewritten); `deploy/HOSTING_PLAN.md` mentions `AMT_LIVE_BUDGET_USD`.
