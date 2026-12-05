# Cohort aggregate (AggregateAccumulator) privacy gate

Scope: D-G44-03 (`app/backend/src/amt/privacy/aggregate.py`, `Config.cohort_learning`, `aggregate_min_group_size`), AC-15.2 / AC-15.3; recheck of D-QA-47-01 and F-QA-47-03. Skills applied: minors-privacy, hebrew-math-rtl.

## Result: PASS (0 blocking, 0 major, 2 minor)

`make check`: OK. Backend + frontend unit tests with coverage, QA suites (722 passed), ruff, prettier, eslint, secrets hook all passed.

## Checks
| Check | Result |
|---|---|
| Aggregator not called anywhere | PASS. No import or call outside `aggregate.py` and `test_aggregate.py` (grep of `app/backend/src`). No sink exists in the MVP. |
| Off by default | PASS. `Config().cohort_learning is False`, `AggregateAccumulator().enabled is False`, and `add_session` returns False and stores nothing (`_cells` empty). |
| Startup lock | PASS. `AMT_COHORT_LEARNING=true` raises `ConfigError` in `load_config` and `check_locks`. `aggregate_min_group_size < 2` raises `ConfigError`. Default is 10. |
| Suppression below min size | PASS. 9 sessions give no cells and `flush` writes nothing. The 10th makes the cell appear. A custom minimum is honoured. The accumulator constructor also enforces a floor of 2. Checked at write time (`flush`) and at read time (`cells`). |
| No per-student data | PASS. Cells hold only counts keyed by (skill, grade, track, lang). There is no session id, timestamp, persona or free-try label. Inputs must match `^[a-z0-9_-]{1,40}$`, so free text is rejected. No totals are exposed, so a hidden cell cannot be derived by subtraction. |
| D-QA-47-01 | FIXED. he `artifactFallbackGeometryPairs` is now "באיור, התאימו בין {term:corresponding-sides}." The glossary term "צלעות מתאימות" is used and the article-prefix defect is gone. The string is still `verified:false` (teacher review pending). |
| F-QA-47-03 | FIXED. The privacy-log tests (`tests/privacy`, `test_validation_privacy.py`, `test_aggregate.py`) were run 6 times in a row: 38 passed each time, with no flakes. |

## Defects
- D-G44-03-A [minor] `AMT_AGGREGATE_MIN_GROUP_SIZE=abc` raises a raw `ValueError` from `load_config` instead of a `ConfigError`. Repro: `AMT_AGGREGATE_MIN_GROUP_SIZE=abc python -c "from amt.config import load_config; load_config()"`. Startup still fails closed, so the impact is only the error message.
- D-G44-03-B [minor] Nothing links `Config.aggregate_min_group_size` and `cohort_learning` to the accumulator. Callers must pass them manually, and no test asserts that wiring. Acceptable while the accumulator is unused. Add a test or a factory when it gets wired in.

## AC-16.8 DOM test gap
Cheap to close, about 15 lines, no new infrastructure. `tests/e2e/slice1_chat_e2e.mjs` already runs a 1280x720 context in both languages. `TutorChat.tsx` exposes `data-testid="ai-disclosure"` and `ai-disclosure-scripted`. Add these checks:
- The disclosure is visible in the viewport (`boundingBox` inside 1280x720) in he and en.
- The scripted line is present after starting a free-try session. Free-try e2e (`free_try_browser.mjs`) uses 1100x800 and would need a 1280x720 context for that check.
- The disclosure text equals the string-table value in each language.
Not done this cycle because it is out of scope.
