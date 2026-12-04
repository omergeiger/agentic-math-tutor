# Slice 4 gate: signal engine wired into the turn route (cycle 22)

Result: PASS
Defects: 0 blocking, 0 major, 0 new. Closed: D-S3-01, D-S3-02, D-S3-03. Still open: D-S2-13.

## Evidence
- `make check`: OK. Backend 122 passed with coverage; frontend 381 passed; QA suites (evals, terminology, privacy) 189 passed, 1 skipped (the P05-V1 stub); pre-commit all passed.
- Curriculum v0.7: `problem_bank_check.py` passes on v0.7, v0.6 and v0.5 (4 pre-existing partial-MC-fit warnings). Run with `uv run --with sympy --with pyyaml python -I tests/scripts/problem_bank_check.py curriculum/vX.Y` (the root .venv no longer carries sympy, by design after D-S3-02).
- v0.6 to v0.7 diff: all 7 files differ only in version fields and header comments, plus ONE addition: `transition_reasons.engine_derived.check_wrong_first_answer` (and the comment that replaces the old "Open (v0.7)" note). Every threshold, rule, event field and glossary term is unchanged (177 terms, 0 verified). New `tests/evals/test_ladder_diff.py` asserts this and that undeclared ids, changed or removed ids and changed keys fail.

## Review of the diff (privacy, double logging)
- Privacy: `TutorAgent.observe` classifies the text and discards it; only coded `signal` events (signal_id, counter_value) are emitted via the existing allow-listed logger. No text reaches a log call, event, trace or persistence. `test_no_content_logged_or_persisted` (sentinel string, DEBUG caplog, events endpoint, field allow-list) passes. Idle check-in carries no timestamp or content.
- Double logging: `observe` is called only from the unscripted `default_stream`; scripted persona sessions never reach it. `test_scripted_persona_events_are_not_doubled` compares a persona session fed negative replies with a twin fed neutral text; events identical. Idle once per pause and reset on a sent message verified by test.
- Observation (not a defect): with no expected answer in a live session a bare answer is not counted as wrong, so `wrong_streak` cannot fire on the unscripted route until the real provider slice supplies expected answers. Documented in the docstring; carry to the real-provider slice.

## Defect status
- D-S3-01 (engine not wired into /turns): CLOSED. Gate tests in `app/backend/tests/test_turn_signals.py` go through `/turns`.
- D-S3-02 (root .venv polluted): CLOSED. Root `.venv` site-packages now holds only pip, PyYAML, google; no `amt-backend`, fastapi or sympy. `app/backend/.venv` is the project env.
- D-S3-03 (no trigger id for the 3 to 1 exit on a wrong first check answer): CLOSED at the data level (id declared in v0.7, QA script accepts it). App-side use is next cycle.
- D-S2-13: still OPEN (unchanged; not addressed this cycle).

## QA changes
- `tests/scripts/ladder_diff.py` (new): ladder diff extracted from `problem_bank_check.py`; declares allowed additions (`problem_closed.role` from v0.6; `engine_derived.check_wrong_first_answer` from v0.7), now diffing transition_reasons per id.
- `tests/scripts/problem_bank_check.py`: uses it (net -15 lines, same behavior for v0.5 and v0.6).
- `tests/evals/test_ladder_diff.py` (new): 6 tests plus a skipped P05-V1 stub.
- `tests/evals/scenarios/p05_wrong_first_check_answer.yaml` (new): spec only for the wrong-first-check-answer variant (expected check_question, rung_transition 3 to 1 with `check_wrong_first_answer`, wrong_streak 1, never rung 4).

## Next-cycle items
1. Developer: bump the app pin to v0.7 and emit `check_wrong_first_answer` on the first wrong check answer after `full_solution_shown`; QA then un-skips and implements P05-V1 replay (needs the mock provider to accept an arbitrary check answer).
2. Update TEST_PLAN.md rows for the new id once the app uses it.
3. Real-provider slice: supply expected answers to `observe`.
