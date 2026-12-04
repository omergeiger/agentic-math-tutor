# Slice 6 gate: D-S5-01 fix and ladder doc v0.6 section 6b rulings

Date 2026-12-04. Mock provider only, no network, no real data (synthetic persona P05 and synthetic step events). Applied: loop-plugin:qa-release-gate report format, loop-plugin:escalation-ladder, loop-plugin:minors-privacy.

## Verdict: FAIL (1 minor latent defect, D-S6-01; D-S5-01 verified fixed)

`make check` is red only because of the two D-S6-01 tests, left failing on purpose (no xfail). Everything else is green.

## Evidence
- `make check`: ruff, format, types OK; backend 131 passed; frontend vitest 381 passed; QA suites 204 passed, 2 failed (both D-S6-01). Pre-commit stage is not reached by `make check` after the failure; run separately with `make precommit`: all hooks passed.
- New suite `tests/evals/test_slice6_rulings_6b.py` (17 test cases collected incl. parametrization; 15 pass, 2 fail).

## 1. D-S5-01 - VERIFIED FIXED
`test_p05_replay_has_no_three_to_two_transition_and_every_move_has_a_trigger`: P05 mock, 12 turns, transitions are exactly 1-2, 2-3, 2-4, 4-3, 3-1; no 3 to 2; every move has a trigger; `unaided_correct_step` only on 3 to 1. The developer's `stone_return` guard (`old == 3 and not was_after_solution and rung_after == 2`) suppresses only the stone return; the 4 to 3 and 3 to 1 exits after a full solution are unaffected (covered).

## 2. Section 6b / section 8 assertions
| Assertion | Result |
| --- | --- |
| Same-step `long_pause` + wrong first check answer: exactly one 3 to 1 `[check_wrong_first_answer]`, `long_pause` and `wrong_streak` 1 still logged as their own signal events, no rung 4 | PASS (both event orders) |
| Student-signal ids never mixed into the 3 to 1 trigger list | PASS |
| Earlier-step `help_request` leaves state 3 with its own id; later wrong answer adds no second 3 to 1 | PASS |
| Correct first answer after `help_request` in the step is not `unaided_correct_step` | PASS |
| `incorrect` and `fail` fire `check_wrong_first_answer` | PASS |
| `correct`, `pass`, `success` map to correct (`unaided_correct_step`) | PASS |
| `partial` / `none` fire neither id when the step stays in state 3 | PASS |
| `partial` / `none` then `incorrect`: the first correct/incorrect decides the exit, one 3 to 1 `[check_wrong_first_answer]` | FAIL (D-S6-01) |

Limits: the engine has no single result-mapping function (6b says the developer normalizes at one boundary); the mapping is a frozenset (`CHECK_WRONG_RESULTS`) in `agent.py`, tested behaviorally. The mock never reads typed text or produces `partial`, so these tests drive `TutorAgent._apply` with synthetic Steps (as in the slice 5 replay).

## 3. Privacy
Events in the new tests carry only ids and coded fields; no message text, names or identifiers; no persistence added. Privacy suite passes.

## Defects
- D-S5-01 [major] FIXED, verified (section 1).
- D-S5-02 [minor] CLOSED: ruled by learning-designer (6b, the answer wins); engine behavior matches (same-step tests pass).
- D-S5-03 [minor] PARTIALLY CLOSED: `incorrect`/`fail` and `pass`/`success`/`correct` behave per ruling; `partial` handling is D-S6-01. Open nit: no single normalization function as the ruling asks.
- D-S6-01 [minor, latent] A non-final check outcome (`partial` or `none`) consumes the post-solution state. Repro: state after a full solution (`rung 4, after_solution True`); `_apply` a step with `check_question result=partial`, `rung_after=3`; then `_apply` a step with `check_question result=incorrect`, `rung_after=1`. Actual: 3 to 1 `[unaided_correct_step]`. Expected per 6b: 3 to 1 `[check_wrong_first_answer]`. Cause: `_apply` sets `state.after_solution = False` on every step (and `old` is then taken from `state.rung`, with the `_exit_trigger` branch gated on `was_after_solution`), so the later exit falls back to the de-escalation id. Not reachable with the current mock script (no partial answers); becomes reachable with multi-part artifact answers. Owner: developer (keep `after_solution` until a `correct` or `incorrect` first answer or a signal exit). Tests: `test_partial_then_incorrect_exits_once_as_wrong_first_answer[partial|none]`.

## Gate status
FAIL for this slice on D-S6-01 only (minor, latent). Not run here: artifacts (G8), teacher view (G9), live provider.
