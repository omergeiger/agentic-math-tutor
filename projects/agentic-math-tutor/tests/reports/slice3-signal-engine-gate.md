# Slice 3 gate - ladder signal engine on mock, curriculum v0.6 pin - 2026-12-04

Result: PASS (slice-level)
Blocking failures: none
Defects: 0 blocking, 0 major, 3 minor (D-S3-01 to D-S3-03)

Evidence is from this run (working tree on branch domain/agentic-math-tutor, uncommitted).

## Task 1 - developer edits to QA-owned tests (confirm nothing weakened)

`git diff tests/` reviewed line by line. Changes are pin updates only:

| File | Change | Verdict |
| --- | --- | --- |
| tests/evals/test_slice2_pedagogy_eval.py | persona file and `CUR` v0.5 to v0.6; `test_curriculum_is_pinned_to_v06` (load_config default "0.6") | no weakening |
| tests/privacy/test_slice1_privacy.py | `AMT_CURRICULUM_VERSION` 0.5 to 0.6 | no weakening |
| tests/terminology/test_slice1_glossary.py | `Curriculum(..., "0.6")`; glossary v0.6 count 170 to 177 and `verified == 0`; forbidden-variant source file v0.6 | no weakening |

Verified independently: `curriculum/v0.6/glossary.yaml` has 177 terms, 0 verified (matches the new pin; the 7 added are the D-S2-12 verb terms, 170 + 7). The `verified == 0` assertion is kept. No assertion removed, loosened or skipped.

## Task 2 - QA scripts updated

- `tests/scripts/problem_bank_check.py`: the ladder diff now permits one declared additive change, `problem_closed` gaining `role` (`ALLOWED_EVENT_FIELD_ADDITIONS`). Any lost field, any other gained field, or a changed non-list event still ERRORs. Result on v0.6: PASS (was FAIL, 1 error), 69 items, 4 pre-existing WARNs (partial MC fits, unchanged).
- Terminology: the deny-list is replaced by glossary lookup including `he_forms` (ladder doc section 9, D-S2-12) in two places.
  - `tests/scripts/mock_scenarios_check.py`: a QA-curated candidate list of Hebrew operation/math words (25) is accepted inline only when the word is in some term's `he_forms`; a term's own `he`/`he_plural` still must use `{term:id}`. PASS on v0.6, 0 warnings. Mutation check: with `he_forms` emptied the script FAILs on מוציאים and others, so the lookup is live.
  - `tests/evals/test_slice2_pedagogy_eval.py`: same lookup, plus `test_he_forms_lookup_is_live_not_vacuous`.
- Limit (unchanged, stated in doc section 9): an unknown Hebrew math word outside the candidate list is not detectable by code. Every Hebrew scenario line still needs teacher review.

## Task 3 - independent signal engine tests

New file `tests/evals/test_slice3_signal_engine.py` (44 tests incl. parametrized, all pass). Expected values come from the config `test_vectors` and QA oracles, not from the developer's `app/backend/tests/test_signals.py`.

| Area | Result | Evidence |
| --- | --- | --- |
| 17 vectors | PASS | count asserted == 17; every vector classifies as configured, and through `on_text` sets only the expected counter |
| Extra edge cases | PASS | niqqud, case, prefix, entry inside long message, >8 token help cue, hedged answer, whitespace, `$$x=7$$`, negative number |
| wrong_streak | PASS | repeat counts, resets on correct, equivalent forms (0.5, 2/4, x=7) are correct not wrong, unparseable is `other` |
| negative_reply / help_request | PASS | 2 negatives escalate; first help before a Socratic exchange does not escalate; second is "repeated" |
| long_pause | PASS | once per pause, none without heartbeat, suspended_while respected, needs another signal for 1 to 2 |
| artifact answers, new_problem, tracks | PASS | wrong artifact answer counts and ends the pause; counters reset per problem; track limit only via config |
| Privacy (G10) | PASS | sentinel name/phone/email in 8 turns: absent from `TutorState` repr, events, `TurnResult`, stdout, stderr and captured logs; signal events carry only `signal_id` + int `counter_value`; module has no logging/print/storage; no Hebrew cue literals in code; `make_event` refuses free text in either signal field; every event field in all 9 persona logs is a coded token |
| Trigger-id validation (D-S2-14) | PASS | rejects empty, None, bare string, wrong case, unknown, empty string, int, mixed student+engine ids, two engine ids; error never echoes the value; all 7 valid ids accepted; config without `transition_reasons` is a load error |
| No full solution before rung 4 (blocking) | PASS | slice 2 suite (rerun, 183 passing in the QA suites) still asserts no final answer before rung 4 or D4 per persona and language; slice 3 adds: only P05 reaches rung 4, entry only 2 to 4 with a student-signal trigger, 4 to 3 `full_solution_shown` logged exactly once per `shown_solution` close |
| D4 / D9 events | PASS | P07/P08: `preference_stated` < `mode_switch` < `worked_example_shown`; P08 `followup_fail` 1 to 2, `followup_result` fail, `mode_return`; P08 only close is role `check`; D4 events absent for other personas; every closed main problem has a `check_question` |
| No 2 to 1 at a new problem | PASS | no `rung_transition` 2 to 1 beside any `problem_started` in 9 persona logs |
| problem_closed role | PASS | every `problem_closed` has role in main/check/stepping_stone |

## Task 4 - `make check`

`make check`: exit 0, "check: OK". Parts: ruff clean; ruff format clean; mypy clean; backend pytest 117 passed; frontend vitest 381 passed (8 files); QA suites 139 passed before my additions, 183 passed after (`tests/evals tests/terminology tests/privacy`); pre-commit hooks all passed (re-run after adding my test file: all passed).

Environment health:
- `app/backend/.venv` (the one `make` uses): healthy. `uv sync --all-extras --check` reports "Would make no changes"; `uv run` without `--active` works. The "VIRTUAL_ENV ... will be ignored" warning is harmless noise.
- The shared repo-root `.venv` (framework venv, dated Nov 28): still imports, but it now contains the app (`amt-backend` editable install pointing at projects/.../app/backend, plus fastapi, uvicorn, faster-whisper, onnxruntime, sympy and others). See D-S3-02.

## Gate checklist (slice-level)

| # | Result | Notes |
| --- | --- | --- |
| G1 | PASS | `make check` OK; CI status not available locally (CI install pending per memory) |
| G2 | N/A for this slice | AC traceability not re-derived; TEST_PLAN.md not edited this run |
| G3 | PASS | slice 2 evals plus slice 3 tests above |
| G5 | PASS | cues, limits, filler words and track limits read from ladder-config; no Hebrew cue literals in signals.py |
| G6 | PASS | lookup via `he_forms`; 177 terms, 0 verified (unverified count 177, informational) |
| G9 | PASS (mock) | teacher-view log content (misconceptions, escalations with trigger ids, roles) present in persona logs; UI rendering not re-tested this slice |
| G10 | PASS | see privacy row |
| G11 | PASS | mock provider only, no network, pre-commit secret scan passed |
| G4, G7, G8, G12, G13, G14 | not in scope | unchanged from earlier gates |

## Defects

- D-S3-01 [minor] Signal engine is not wired into the HTTP turn path. `grep -rn "read_turn\|on_text\|on_idle\|on_artifact_answer\|new_problem\|new_step" app/backend/src` shows `TutorAgent.read_turn` and the engine's `new_step`/`new_problem`/`on_idle`/`on_artifact_answer` have no caller outside `signals.py`; `routes.py` never calls them. On the mock provider the ladder is scripted, so no student-visible effect and all behavior is covered at unit level, but a real-provider slice must call them (and the persona API logs only contain `signal` events that come from the scripts). Fix: wire in before the real provider slice, with a gate test through `/turns`. Not blocking for this slice.
- D-S3-02 [minor] The shared repo-root `.venv` was altered: it now carries an editable `amt-backend` install and the app's runtime dependencies (the framework needs only PyYAML). Functionally healthy, but it ties the framework environment to a project path and can mask missing dependencies. Repro: `.venv/bin/python -m pip list`. Fix: developer or devops removes those packages (or recreates the root `.venv`), and uses only `app/backend/.venv`. Outside QA write scope, not touched.
- D-S3-03 [minor] Ladder doc section 6a open item restated for tracking: the 3 to 1 exit when the first answer to a check is wrong has no trigger id (learning-designer, v0.7). The engine cannot log it validly until a reason exists.

No blocking or major defect found. Mutation spot-check performed only on the terminology lookup (live). The engine tests were not mutation-tested.

## Files changed (QA)

- tests/evals/test_slice3_signal_engine.py (new)
- tests/evals/test_slice2_pedagogy_eval.py (deny-list to he_forms lookup, extra liveness test)
- tests/scripts/problem_bank_check.py (declared `problem_closed.role` addition)
- tests/scripts/mock_scenarios_check.py (he_forms lookup)
- tests/reports/slice3-signal-engine-gate.md (this report)

## Recommendation

Advance Slice 3 (mock engine). Schedule D-S3-01 with the real-provider slice, and D-S3-02 as a housekeeping fix.
