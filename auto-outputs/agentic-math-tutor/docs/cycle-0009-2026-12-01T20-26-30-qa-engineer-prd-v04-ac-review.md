# QA-engineer: PRD v0.4 AC review

- Report: projects/agentic-math-tutor/tests/reports/prd-v0.4-ac-review.md; re-runnable script tests/scripts/prd_v04_consistency_check.py.
- Counts and ID resolution verified (66/62/4, 136 terms, 64 misconceptions, 22 stories, 108 ACs, all in traceability table).
- Verdict: 3 blocking gaps.
  - B-1: AC-10.2 / AC-19.3 need he/en misconception names; catalog has none.
  - B-2: AC-11.7 needs a `source` per misconception; catalog has none.
  - B-3: session lifecycle contradiction (discard at end-session vs teacher view of a completed session).
- 21 non-blocking gaps (N-1 to N-21), e.g. distractor count vs misconception IDs, AC-06.4 vs 06.6, demo-subset file undefined, legibility thresholds unconfirmed, empty forbidden_variants, "four of five templates" wording.
