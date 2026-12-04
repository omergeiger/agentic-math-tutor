# Developer turn: D-S6-01 fix and result normalization

- Fixed D-S6-01: `_apply` in `amt/tutor/agent.py` keeps `after_solution` on `partial`/`none` check results until the first `correct`/`incorrect` answer or a signal exit.
- New `amt/tutor/results.py`: `normalize_result`, `is_wrong`, `is_non_final`. Canonical vocabulary correct|incorrect|partial|none; aliases pass/success/fail; unknown words raise ValueError (interpretation, 6b silent).
- `CHECK_WRONG_RESULTS` removed; three callers routed through the module.
- Tests: 4 functions / 25 cases added. Backend 131, frontend 381, QA suites 221 passed. `make check` green.
- Gap: mock never produces `partial`; covered by synthetic-step tests only.
