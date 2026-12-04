# QA turn: Slice 3 gate

- Result: PASS at slice level, no blocking or major defects. Report: `tests/reports/slice3-signal-engine-gate.md`.
- Developer's edits to QA tests were pin updates only; nothing weakened.
- Terminology check now uses a glossary lookup with `he_forms` (not vacuous: fails when `he_forms` is emptied). `problem_bank_check.py` allows exactly the declared `role` change.
- 44 new engine, privacy and trigger-id tests. QA suites 139 to 183. `make check` OK (backend 117, frontend 381, pre-commit pass).
- Minor defects: D-S3-01 (engine not wired into the HTTP turn path; needed before the real-provider slice), D-S3-02 (repo-root `.venv` now holds the app install; clean or recreate), D-S3-03 (no trigger id for the 3 to 1 exit on a wrong first check answer; learning-designer, v0.7).
