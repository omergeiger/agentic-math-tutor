# QA-engineer: PRD v0.3 AC review (O8c)
Report: `projects/agentic-math-tutor/tests/reports/prd-v0.3-ac-review.md` (review only, no gate run).
- About 60 ACs; about 30 OK, rest GAP; 6 blocking for test authoring: AC-04.4 (help-request count), AC-04.7/07.3 (equal-or-easier source), AC-06.3 (mastery), AC-06.2 (track persona pair), AC-09.3 (Web Speech third-party), AC-10 vs PR-3 (event record lifetime).
- Major/minor wording gaps and coverage holes (threshold_adjusted, try_alone, de-escalation, restart_after_return, check failure, thumbs, NFR-5) were fixed by the PM or moved to Deferred definitions with owners.
