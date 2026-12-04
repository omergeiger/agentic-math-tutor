# Slice 10 re-gate: quick-quiz wired in the backend (developer cycle 14)

Date: 2026-12-05. Scope: backend wiring (`artifact` SSE part, `POST /api/sessions/{sid}/artifacts/{aid}/answer`, `GET /events` with `teacher_rows`), curriculum pin v0.8, fixes for D-S10-07..09. Skills applied: `loop-plugin:artifact-template-spec`, `loop-plugin:minors-privacy`, `loop-plugin:hebrew-math-rtl`. Mock provider, synthetic personas only.

## Verdict: PASS for the backend slice, one new minor defect, G8 still PARTIAL

No blocking or major defect. D-S10-07..09 are verified fixed (no `xfail` left in `test_quick_quiz_qa.py`). End-to-end G8 stays open because the client side of the wiring does not exist yet.

## Results

| Suite | Result |
| --- | --- |
| `make check` (ruff, format, mypy, tests, QA suites, pre-commit) | `check: OK`, exit 0 (run twice, before and after QA additions) |
| Backend pytest | 279 passed, 0 failed, 0 xfail |
| Frontend vitest | 424 passed (12 files) |
| QA suites (evals, terminology, privacy), after QA additions | 296 passed, 1 xfailed (strict, D-S10-10); was 266 before |
| `problem_bank_check.py` on v0.8 (with sympy via `uv run --with`) | RESULT: PASS, 4 warnings (partial MC fit on prob-ie-c3, ie-c4, pc-c3, pc-c4; as before) |

Note: `problem_bank_check.py` needs sympy, which is not in the backend venv, so it runs only by hand and is not part of `make check`. The v0.8 ladder diff is therefore enforced in `make check` only through `tests/evals/test_ladder_diff.py`.

## D-S10-07..09 verification

Developer tests now plain (not xfail) in `app/backend/tests/test_quick_quiz_qa.py` (section "Cycle 29 re-gate defects", line 260 on); 5 xfails flipped. I did not re-derive each fix; the suite is green and the earlier repros are covered by those tests. D-S10-07 unicode minus, D-S10-08 normalisation false positives, D-S10-09 `www.` and `://` in the stem pattern: FIXED.

## Task 2: ladder_diff.py v0.7 to v0.8

`tests/scripts/ladder_diff.py` now has these declared allowances and nothing else:

- `artifact_events.rung_policy` may gain the key `worked_example_flag` only. Every other `artifact_events` key and every other `rung_policy` key must be equal; an undeclared new key anywhere fails.
- `teacher_view_row_types`: only the `artifact_interaction` row may differ. `detail` must change exactly from `[template_id, kind, result, attempt_n]` to `[template_id, result_label]`; it may gain `result_label_map`; `never_show` must gain exactly `kind, attempt_n, step_index, mc_id` and lose nothing. All other rows, their order, `not_rows`, `artifact_row_cap` and any other key are compared strictly.
- Result: `diff_ladder(v0.8, v0.7) == []` and `diff_ladder(v0.8, v0.6) == []`; before the change it reported the two keys as differing.
- Tests: `tests/evals/test_ladder_diff.py` gained a v0.8 section: positive pass, a reduction proof (v0.8 minus the allowances equals v0.7), and 19 parametrized negative variations plus 2 sibling-key checks, all failing as required. One gap was found and closed while writing them: removing `mc_id` from `never_show` was not detected, so the script now also requires all four declared additions to be present.
- Limitation: the allowances are global like the v0.6 and v0.7 ones (not keyed by version pair), so a future version could reuse them. Acceptable; the same pattern as before.

## Task 3: view-model test (ADR-0007 Amendment 4)

`tests/evals/test_slice10_wiring_qa.py`: a session with only `interaction` and `step_completed` events (including stray non-`none` results) yields `teacher_rows == []`, both from `quick_quiz.teacher_rows` and through `GET /api/sessions/{sid}/events`; the events stay in memory (2 `artifact_event`), and a later `answer_submitted` adds exactly one row. PASS. The developer's `test_interaction_and_step_completed_produce_no_row` covers the pure function only; the HTTP level is new.

## G8 and quick-quiz spec tests: what passes and what is blocked

| Spec test | Backend level | Blocked by |
| --- | --- | --- |
| 1 schema, 4 invalid params, 5 key never to client, 6 rung gate | PASS (as in the earlier gate) | |
| 2 render in he and en (DOM, RTL) | Payload is built per `lang` and the Hebrew teacher name resolves; PASS for payload only | `QuickQuiz.tsx` is imported by nothing in `src/`; `sse.ts` and `TutorChat.tsx` do not handle `artifact` or `artifact_failed` parts; no DOM test of the real chat |
| 3 interaction events end to end (student click to event to teacher view) | Server half PASS: answer endpoint returns only `correct` or `incorrect`, records the content-free event, feeds `wrong_streak` for unscripted sessions, does not double-log for scripted personas, locks after correct, 422 on a third or malformed submit | No client call to the answer endpoint; no teacher view UI consumes `teacher_rows` |
| 7 over the full bank in a persona session | Quiz tests copy the mock script into a temp dir and attach a quiz to a step | No shipped mock scenario carries a quick-quiz message, so no persona eval covers the quiz and no demo session can show it |

G8 remains PARTIAL. Needed to close: (a) frontend mounts `QuickQuiz` from the `artifact` SSE part, handles `artifact_failed` with a text fallback, and posts to the answer endpoint; (b) at least one shipped scenario step with a quick-quiz message (learning-designer and developer); (c) teacher view UI reads `teacher_rows`; (d) e2e he and en screenshot.

## Task 4: new probes

| Probe | Result |
| --- | --- |
| Answer text stored, logged or echoed (sentinel string, MC and short answer) | PASS for success paths: not in the session object repr, tutor events, GET events, logs (caplog DEBUG shows only `artifact_answer result=incorrect`), or the 200 response. See D-S10-10 for the 422 path |
| No key in artifact payload | PASS: short-answer payload keys are exactly `artifact_id, template_id, schema_version, mode, stem`; MC payload has only opaque `o_xxxxxx` tokens and labels; no `canonical`, `solution`, `mc_id`, `why`, `correct` |
| `worked_example` flag server-side only | PASS: not a field of `TurnIn` or `QuizAnswer` (extra forbidden, 422); a query parameter or header on the turn or answer route has no effect (reveal at rung 1 still refused with `mode_not_allowed_at_rung` and logged as `artifact_failed`); the flag derives from `state.mode == WORKED_EXAMPLE`; P07 in worked-example mode renders the reveal at rung 1 as designed |
| Session and artifact scoping | PASS: an artifact id from session A answered in session B gives 404; unissued token 422; ended session 410; per-session cap 32 evicts the oldest |
| Teacher row content | PASS: rows have exactly `row, template, result_label` (or `count` on overflow); no `attempt`, `mc_id`, `kind`, `step_index`, option ids or text; a misconception shows only in the `misconception` row |
| Teacher strings | PASS structurally: he and en present for `quick-quiz`; matches the frontend string table. The Hebrew name "שאלה קצרה" is unverified against `glossary.yaml` (not a glossary term; counts in the unverified strings total at the release gate) |

## Defects

- D-S10-10 [minor] The answer route's validation error echoes the student's text. Repro: `POST /api/sessions/{sid}/artifacts/{aid}/answer` with `{"kind":"answer_submitted","answer":"<201+ chars>"}` or with an extra field `{"extra":"SECRETSTUDENTANSWER"}`; the default FastAPI 422 body contains `"input":"<the submitted text>"`. Not stored or logged and only returned to the sender, so impact is low, but it contradicts "answer text never echoed" and the `/turns` route very likely behaves the same (default handler, not probed). Fix: a `RequestValidationError` handler that returns `{"detail": <loc and type only>}` without `input`. Test: `test_validation_error_does_not_echo_student_text` in `tests/evals/test_slice10_wiring_qa.py` (strict xfail, flips loudly).

Observation, not logged as a defect (not reproduced end to end): in `persona_stream`, `_quiz_part` adds the artifact to `session.artifacts` before the turn can fail on a later message; on failure only `s.tutor` is rolled back, so the orphaned artifact stays answerable and an answer would append an event after the rollback. Harmless for the demo (in memory, capped at 32). Worth a test once a scenario has a quiz followed by another message in the same step.

Carried open (not code defects): option letters and `unit_key` labels unimplemented; inline-source `build()` path not built; Hebrew quiz strings `he: false` pending the learning-designer; `3 < x` vs `x > 3` not equivalent; CI not installed (devops).

## Gate items (slice scope)

| # | Result | Notes |
| --- | --- | --- |
| G1 | PASS | `make check` OK; CI still not installed (open) |
| G7 | PASS for the component (jsdom, earlier evidence); not yet in the real chat | |
| G8 | PARTIAL | Backend half passes; spec tests 2, 3, 7 end to end blocked as listed above |
| G10 | PASS | Privacy checks above; one minor (D-S10-10) |
| G11 | PASS | Mock provider only, no secrets (pre-commit secret scan passed), personas only |
| Others | N/A | Not in slice scope |

## Housekeeping

The 143 TTS clips in `~/asr-spike-audio/tts-dryrun/` were left in place: the earlier QA report is not yet accepted. Nothing committed or pushed.
