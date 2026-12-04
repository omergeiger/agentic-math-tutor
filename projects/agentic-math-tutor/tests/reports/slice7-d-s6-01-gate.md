# Slice 7 gate: D-S6-01 fix and tutor/results.py (ladder spec 6b)

Date 2026-12-05. Mock provider only, no network, no real model calls, no real data (synthetic steps, persona ids). Applied: loop-plugin:escalation-ladder, loop-plugin:minors-privacy, loop-plugin:qa-release-gate (slice gate only; G1, G3, G10 relevant; G2, G4-G9, G11-G14 not run here).
App code not modified; nothing committed or pushed.

## Verdict: PASS (D-S6-01 verified fixed; 2 new minor defects, neither blocking)

## Evidence
- `make check` run independently, from `projects/agentic-math-tutor/`: **exit code 0**, final line `check: OK`. Stages: ruff, ruff format, mypy, backend pytest, frontend vitest (coverage summary printed), QA suites **221 passed** (tests/evals + terminology + privacy; includes the previously failing `test_partial_then_incorrect_exits_once_as_wrong_first_answer[partial|none]` and the developer's `test_results_normalization.py`), then `make precommit` (all 11 hooks Passed or Skipped: secrets, large files, merge conflicts, EOF, whitespace, ruff, ruff-format, .env block skipped (no files), prettier, eslint, ADR index). The pre-commit stage was reached this time (it was not in slice 6 because of the red tests).
- QA added `tests/evals/test_slice7_d_s6_01_adversarial.py`: 12 cases, all pass (run on its own after the `make check` run; ruff check clean, ruff format applied to it).

## 1. Review against ladder spec 6b
| Item | Result |
| --- | --- |
| One normalization boundary (D-S5-03 nit from slice 6) | PASS. `results.py` holds the only mapping; `agent.py` has no remaining result-word sets (`CHECK_WRONG_RESULTS` removed; grep shows no other consumer of `result` strings in `app/backend/src`). |
| Vocabulary: correct/pass/success -> correct; incorrect/fail -> incorrect; partial, none, missing -> non-final | PASS (unit tests plus `_apply` tests) |
| `is_wrong` is exactly `incorrect` (feeds `check_wrong_first_answer` and `followup_pending`) | PASS |
| partial/none keep state 3 and do not decide the exit; first correct/incorrect or a signal decides it | PASS (partial, none, partial then fail: one 3 to 1 `[check_wrong_first_answer]`; partial then success: `[unaided_correct_step]`; partial then `help_request`: `[help_request]`) |
| Partial plus a student signal in the same step leaves state 3 (does not keep it) | PASS |
| `after_solution` kept only when `rung_after == 3` and previously after solution; never set from a partial elsewhere | PASS |
| Mixed results in one step (partial plus incorrect) are not treated as non-final | PASS |
| Rung 4 never entered by these paths; no 3 to 4 transition produced | PASS |

## 2. D4 / D9 checks
- **D4 post-success check always happens:** `followup_pending` is set on every `followup_result` as `is_wrong(result)`: `fail` and `incorrect` set it, `success`, `partial`, `none` clear it. A closed problem while pending is role `check`, not `main`, so a failed follow-up cannot count toward mastery (`counted_closed_problems`). The check is posed by the script after every rung-4 solution (`state.after_solution = True`, `check_pending` set when the last message is a `check_question`); the fix does not alter that. PASS.
- **No full solution before rung 4:** the diff changes only post-solution bookkeeping and result classification; script validation (`rung 4 after N guided steps`, `solution-revealing artifact before rung 4`) is untouched and still enforced at startup. No message text or artifact path is touched. PASS.
- **Logs carry no message content:** `results.py` and the new `agent.py` code log nothing (no `logging`/`print`); events are allow-listed coded dicts (`make_event`). Adversarial test asserts no log records emitted and event keys are coded fields only. One caveat, see D-S7-01: the `ValueError` message echoes the raw result word. Today that word is script data, so no content. PASS with the caveat. Privacy suite green.

## 3. Adversarial scenarios (all in the new test file)
1. partial, none, partial, then `fail`: state stays after-solution through the three non-final answers, one exit, trigger `check_wrong_first_answer`, no rung 4. PASS.
2. partial then `success`, and none then `help_request`: unaided id and signal id respectively, exclusive. PASS. Partial plus `negative_reply` in the same step exits with `negative_reply` and clears the state. PASS.
3. Hostile result values: `"wrong"`, `True`, `1`, `["fail"]`, `{"a": 1}` raise `ValueError` rather than coerce (no silent right/wrong). PASS. Case and whitespace (`" Fail "`) normalize. PASS.
4. Unknown word mid-step: `_apply` is not atomic (finding D-S7-02).

## 4. Review: raise on unknown result
Is it safe at runtime? **Mostly yes today, not as a general design.**
- Today every `result` value comes from persona script data (YAML values found: `pass`, `fail`, `success` only), never from student text, and no model output reaches `_apply` (real provider is not wired for the ladder). So an unknown word is a data bug, and a live student cannot trigger it.
- If it did happen, the turn does not crash the process: `routes.py persona_stream` deep-copies tutor state, restores it on any exception, and `body_stream` emits a content-free `error` SSE event plus `log_event("provider_error")`. Good. But the script is deterministic, so the retry hits the same bad step and the session is stuck at that turn forever (no skip, no recovery) in front of a student.
- The raise is not matched by validation at startup. `ScenarioBook._validate` only checks that events are allow-listed and coded; `make_event` accepts `result: "wrong"` (verified). The `script.py` docstring promises "a bad script fails at startup, never in front of a student", and this fix does not keep that promise for result words.
- Within `_apply`, the raise can come after the signal events were already recorded (probe: state changed, events recorded before the exception). Safe only because the route restores the snapshot; any other caller (tests, a future real-provider path, a non-route driver) gets a half-applied turn.
- A future source of result words (multi-part artifact answers, LLM-graded answers) would make an unknown word a runtime event, where raising is wrong.

**Recommendation (keep the raise, move it to load time, add a runtime-safe adapter):**
1. Keep `normalize_result` strict for scripted data, but call it for every `check_question`/`followup_result`/`stepping_stone` result in `ScenarioBook._validate` (or `_expect`), so a bad word raises `ScriptError` at startup. This is the main fix.
2. When a non-script producer (artifact check, real LLM) is added, give it a separate adapter (for example `coerce_result(raw) -> str`) that maps unknown to `none` (non-final: no escalation, no mastery credit) and logs a coded `result_unrecognized` event, never the raw word. Do not let the strict function face live input.
3. Make `_apply` fail-safe: normalize all results up front (before the first mutation) so a raise leaves state untouched, or snapshot inside `_apply`.
4. Do not echo `raw!r` in the exception message once any non-script source exists (it could carry student or model text into logs or error paths).

## Defects
- D-S6-01 [minor] **FIXED, verified** (the two tests that were failing now pass; behavior matches 6b).
- D-S5-03 [minor] **CLOSED**: single normalization function exists and is the only mapping.
- D-S7-01 [minor] Unknown result words are not caught at startup. Repro: `make_event(cur.event_allow_list, "check_question", {"result": "wrong", "attempt_number": 1})` returns an event without error; a persona script containing `result: wrong` loads fine and then fails at turn time. Owner: developer (recommendation 1). Not blocking: all current script values are valid.
- D-S7-02 [minor, latent] `TutorAgent._apply` is not atomic. Repro: state at rung 3, step expecting `[signal wrong_streak, followup_result result="wrong"]`; `_apply` raises `ValueError` after recording the `signal` event, state differs from the snapshot (shown by `test_e_unknown_word_raises_and_leaves_partial_state_in_apply`). The route masks it by restoring a deep copy. Owner: developer (recommendation 3). Also: the `ValueError` text echoes the raw word (recommendation 4).
- Test note (not a defect): `test_e_...` asserts the current non-atomic behavior; update it when D-S7-02 is fixed.

## Gate status
PASS for this slice. Not run here: artifacts (G8), teacher view (G9), live provider, full release gate.

## Files changed by QA
- `projects/agentic-math-tutor/tests/evals/test_slice7_d_s6_01_adversarial.py` (new, 12 tests)
- `projects/agentic-math-tutor/tests/reports/slice7-d-s6-01-gate.md` (this report)
- `/tmp` probe scripts were deleted.
