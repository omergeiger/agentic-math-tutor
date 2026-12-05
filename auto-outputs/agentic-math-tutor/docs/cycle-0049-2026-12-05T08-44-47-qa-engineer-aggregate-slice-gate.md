# QA engineer - slice gate for aggregator and two fixes

Result: PASS (no blocking or major defects). `make check` OK (722 QA-suite tests, lint, format, types, secrets hook, frontend tests).

- AggregateAccumulator (AC-15.2/15.3): not called anywhere, off by default, startup lock on `AMT_COHORT_LEARNING=true`, min group size default 10 with floor 2, cells below minimum suppressed, no per-student data, no totals exposed.
- D-QA-47-01 fixed (glossary term in he fallback string). F-QA-47-03 fixed (38/38 on 6 consecutive runs).
- Minor defects: D-G44-03-A (`AMT_AGGREGATE_MIN_GROUP_SIZE=abc` raises raw ValueError, still fails closed); D-G44-03-B (no config-to-accumulator wiring test, needed when wired).
- AC-16.8 DOM test gap: cheap (about 15 lines) via slice1_chat_e2e.mjs at 1280x720 he/en; not done.
- Report: projects/agentic-math-tutor/tests/reports/cohort-aggregate-privacy-gate.md
