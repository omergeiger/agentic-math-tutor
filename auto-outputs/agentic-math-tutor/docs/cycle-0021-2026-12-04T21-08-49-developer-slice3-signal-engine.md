# Developer turn: Slice 3 signal engine

- App pinned to curriculum v0.6. Trigger ids are validated on every transition (D-S2-14); `problem_closed` requires a valid `role`.
- Engine logging follows the v0.6 convention: 4 to 3 `full_solution_shown` logged once, then 3 to 1 `unaided_correct_step`, and no 2 to 1 at a new problem.
- New `tutor/signals.py`: `SignalRules` (cues loaded from the config), `SignalEngine`, `SimpleAnswerChecker` behind an `AnswerChecker` protocol. About 45 new tests in `test_signals.py`.
- `make check` green.
- Gaps: the engine is not yet wired into the HTTP turn route (it would double-log with the scripted signal events). The answer checker is numeric only and should become sympy-based. No hedge-word list in the config. Terminology check against `he_forms` was left to QA.
- Developer ran `uv run --active`, which touched the shared repo-root `.venv`. Edited QA-owned test files for the v0.6 pins only.
