# Slice 5 gate: curriculum v0.7 and check_wrong_first_answer (D-S3-03)

Date 2026-12-04. Mock provider only, no network, no real data (synthetic persona P05). Applied: loop-plugin:escalation-ladder, loop-plugin:minors-privacy.

## Verdict: PASS (with 1 minor and 1 pre-existing major defect noted, neither introduced by this slice)

## Evidence
- `make check`: ruff, format, types OK; backend 129 passed; frontend vitest 381 passed; QA suites (evals, terminology, privacy) 190 passed, 0 skipped; pre-commit hooks all passed.
- `tests/evals/test_ladder_diff.py::test_p05_v1_wrong_first_check_answer_scenario` un-skipped and implemented (7 passed in file). Mutation check: forcing `_exit_trigger` to return `unaided_correct_step` makes it fail on the trigger id assertion.

## 1. Review of QA-suite pin edits
Diffs in test_slice2_pedagogy_eval, test_slice3_signal_engine, test_slice1_privacy, test_slice1_glossary change only version strings (0.6 to 0.7, v0.6 to v0.7 paths). No assertion removed or loosened; glossary still asserts 177 terms and 0 verified; v0.7 glossary diff vs v0.6 is the version field and a comment. Developer-owned `test_backend.py`/`test_signals.py`: pins updated; engine_derived set widened by exactly the new id (correct, strict equality kept). Nits: stale names `test_curriculum_is_pinned_to_v06`, `test_glossary_is_v06_terms_all_unverified` (QA to rename next cycle); TEST_PLAN referenced v0.5 (fixed).

## 2. P05-V1 replay
No scripted wrong-first-check branch exists in the mock. Replay: real P05 driven through the API to turn 8 (4 to 3 full_solution_shown, check pending), then turns A (wrong, attempt 1) and B (correct, attempt 2) applied as synthetic Steps built from the scenario file. Asserted: exactly one 3 to 1 with `[check_wrong_first_answer]`, none to rung 4, no `unaided_correct_step`, wrong_streak counter 1 logged and does not hijack the exit id, events inside the allow-list, no student content. Scenario header updated (no longer "spec only").
Limit: proves derivation and logging from a step's check result; does not prove a typed wrong answer is classified (the mock never reads student text, D-S2-09).

## 3. Privacy
Events carry ids and coded fields only; the new path adds no content fields; privacy suite passes. No new persistence.

## Defects
- D-S5-01 [major, pre-existing, not a regression] P05 turn 6 (student fails the stepping-stone question, script expects no transition, persona assertion says the return is not a rung_transition) logs `rung_transition 3 to 2` with `unaided_correct_step` via the generic de-escalation fallback in `agent.py::_apply`. Repro: run P05 mock, 6 turns, inspect events (also turn 7 shows the same last transition). Wrong semantics for a failed answer and an unexplained extra event in the teacher path; the persona eval does not catch it. Owner: developer.
- D-S5-02 [minor] Ambiguity: a signal (help_request/negative_reply) arriving in the same step as the wrong first answer is logged as the signal id only, never `check_wrong_first_answer`. Matches spec text ("before any answer") but the combined case is unspecified; learning-designer to rule.
- D-S5-03 [minor] Wrong-first-answer detection depends on the script/step carrying `result` of `incorrect` or `fail`; ladder-config result vocabulary for artifacts is `correct|incorrect|partial|none`, persona files use `pass|fail`. `partial` is treated as not wrong. Confirm intent.

## Gate status
PASS for this slice. Release-gate items G8 (artifacts), G9 (teacher view), live provider: not run.
