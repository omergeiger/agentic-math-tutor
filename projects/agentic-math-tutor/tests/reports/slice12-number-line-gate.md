# Slice 12 gate: number-line template, D-S11-01..04, curriculum v0.9 (cycle 33)

Date: 2026-12-05. Skills applied: `loop-plugin:artifact-template-spec`, `hebrew-math-rtl`, `minors-privacy`, `escalation-ladder`, `qa-release-gate` (slice level). Mock provider only, no real model calls, synthetic persona P05 only. No app source, steering or framework file edited; nothing committed or pushed.

## Verdict: PASS for slice 12 (no blocking or major defect). Four minor defects, owners below.

## Gate items (slice scope)

| # | Result | Evidence |
| --- | --- | --- |
| G1 `make check` | PASS | Run twice (start and after QA additions): `check: OK`. Backend pytest 383 passed; vitest 470 passed (15 files); QA suites 365 passed + 1 strict xfail (D-S12-01); ruff, format, mypy, prettier, eslint, secret scan pass. CI still not installed (carried, devops). |
| G3 pedagogy | PASS | P05 scripted run through the number line (he, en): partial `x > -3` marked twice gives two `partial` events with `MC-no-flip-on-negative-multiply`; no 1 to 4 transition, 2 to 4 present; teacher view has misconception and escalation rows and the artifact rows (Partial, Partial, Correct), no values. |
| G5 curriculum | PASS | v0.9 differs from v0.8 only by the version lines and three new unverified glossary terms (`open-circle`, `closed-circle`, `ray`); ladder-config differs by the two version lines; `PINNED_CURRICULUM_VERSION` is 0.9; skill map lists `alg-8-inequality-1var` with `number-line` only. |
| G6 terminology | PASS | Every `nl.*` key in he and en, `verified: false` in `strings.meta.json`; math terms via `{term:}` resolve in the glossary; Hebrew direction labels say values, not left/right; glossary 180 terms, 0 verified (informational). |
| G7 rendering | PASS | Real Chromium, he (RTL) and en (LTR), 1280x720 and 360x740: canvas `direction: ltr` in both, figure follows UI direction, true minus on every negative tick, no overlapping labels, no page overflow; all 28 KaTeX spans in the Hebrew chat are in left-to-right glyph order. Screenshots in `tests/reports/slice12-screenshots/`. Cosmetic issue D-S12-02. |
| G9 teacher view | PASS | Present and correct for P05 (see G3); D-S11-02, D-S11-03 and D-S11-04 verified fixed (below); slice 11 browser script 147 PASS, slice 10 script 52 PASS. |
| G10 privacy | PASS | See section 6. |
| G11 | PASS | Mock provider, no secrets. |
| G2, G4, G8, G12, G13, G14 | N/A | Not in slice scope. |

## Independent verification

1. Answer-check table: PASS. `test_slice12_number_line_qa.py` drives the HTTP endpoint for every number-line bank item (`prob-ie-01..04` and the free-response checks), all 8 combinations of boundary, closed and direction, against an oracle written from the spec. Wrong boundary gives incorrect; right boundary with a wrong flag gives partial; all right gives correct. `mc_id` is set only when the whole triple equals a `common_errors` triple (`x > -3` on `prob-ie-02`; `x >= -4` on `prob-ie-03`); open/closed errors and `prob-ie-01` have `mc_id` null; the client body is `{"result": ...}` only with no MC. Attempts count 1..5, locked after correct. Malformed bodies (bool, string, int `closed`, bad direction, out of range, missing, extra key) give 422 without echo and record no event.
2. No solution before rung 4: PASS. In the P05 SSE stream (he, en) the `mark_solution` payload has exactly `artifact_id, template_id, schema_version, mode, range, step, variable`; exactly one `show_solution`, emitted at rung 4. `build` refuses `show_solution` at rungs 1 to 3; answering a `show_solution` artifact is 422. In the browser no ray or dot is in the DOM before the student marks, and the streamed bodies have no `solution`, `closed`, `shown` or MC id.
3. Neutral feedback: PASS. The three feedback lines contain no sign, direction, flip, reversal or value words in he or en; the browser shows the exact neutral line for partial (twice) and correct; response bodies are `{"result": ...}`.
4. Mastery precedence and invariant: PASS. Table of 11 cases plus an exhaustive enumeration of 1 to 4 outcomes (struggling at mean <= 0.34, mastered at mean >= 0.75 with 2 or more closes, never both); not_secured precedes new (a flagged non-main close shows not_secured, not new); view invariant "not secured: yes iff indicator not_secured" for roles main, check, stepping_stone; the cap lifts only by a later main `solved_alone`.
5. check_question rows: PASS. `pass`, `fail`, `partial`, `none` each give one row (`resultPass`, `resultFail`, `resultPartial`, `resultNotFinished`); attempt number read from the event (no renumbering); an unknown result raises a content-free `ValueError`. D-S11-02: `unresolved` stone shows `outcomeUnresolved`; an unmapped outcome raises.
6. Privacy: PASS. Log capture of an in-process P05 run (he, sentinel text, one partial, one correct, one reset): no sentinel, phone, session ID, artifact ID, MC id, boundary, direction or solution text, no Hebrew in any app log message. Live server with DEBUG root logger across all browser runs (121 lines): 0 hits for sentinel, 32-hex IDs, answer or solution words, Hebrew; only `artifact_answer result=partial|correct|incorrect`. Browser: answer POSTs carry only `kind, boundary, closed, direction`; same-origin only; no storage, cookies or IndexedDB; console clean; stored `artifact_event` rows hold no values. Reset records `kind=reset, result=none, attempt_n=0` and no signal.
7. P05 scripted run, he and en: PASS (see G3). Repeated partial path: five partial submissions in a free session leave `wrong_streak` at 0 and emit no wrong_streak signal; `negative_reply` and `help_request` still register afterwards. Exception: D-S12-01 (long_pause).
8. Keyboard: PASS. The whole flow (focus handle, ArrowLeft x3 to -3, direction radio by Space, Check by Enter, repeat, correct) completes with the keyboard only, he and en; slider `aria-valuenow` and value text announce the boundary; Check stays disabled until a direction is chosen; controls lock after correct.
9. Playwright e2e against the new build (served by `tests/e2e/slice10_g8_server.py` on port 8761): `slice12_number_line_browser.mjs` (new) 0 FAIL, he and en at 1280 and 360 px; `slice11_teacher_view_browser.mjs` 147 PASS 0 FAIL; `slice10_g8_browser.mjs` 52 PASS 0 FAIL; `slice1_chat_e2e.mjs` fails to start (D-S12-04).

## Defects (all minor, non-blocking)

- D-S12-01 [minor, developer] CLOSED (verified cycle 36): A `partial` artifact answer does not end the pause, so a later long_pause cannot register. Repro: free session, number-line artifact on screen; POST `/turns {"trigger":"idle"}` (long_pause 1); POST an answer `{boundary:-3, closed:false, direction:"larger"}` (partial); POST idle again: long_pause stays at 1 (`pause_registered` is still true). Cause: `routes.answer_artifact` calls `engine.on_artifact_answer` (which calls `end_pause`) only for correct/incorrect. Spec (6c, 6b): a student who keeps submitting the same partial must still escalate through long_pause. Fix: call `end_pause` on every submitted answer, partial included, without touching wrong_streak. Pinned by strict xfail `test_long_pause_registers_again_after_a_partial_answer`; remove the marker when fixed.
- D-S12-02 [minor, developer, visual] CLOSED (verified cycle 36): The boundary handle bar is drawn over the tick label at the boundary, so "-3" (the usual answer on `prob-ie-02`) is half hidden. Seen in he and en at 1280 px (`slice12-screenshots/p05_*_partial.png`, `_correct.png`). Fix: offset the tick label or draw the handle above the label row.
- D-S12-03 [minor, learning-designer or developer] CLOSED (verified cycle 36): `curriculum/v0.9/problems/alg-8-inequality-1var.yaml` header still says "Problem bank v0.4" next to `version: "0.9"`; the comment about two distractors per MC is stale. Cosmetic.
- D-S12-04 [minor, QA, test debt] CLOSED (fixed cycle 36): `tests/e2e/slice1_chat_e2e.mjs` waits for `grade-track`, a screen replaced by the persona picker in slice 9, so it times out. QA to update or retire it (not part of `make check`).

### Closure record (cycle 36)
- D-S12-01 CLOSED: `routes.answer_artifact` now ends the pause on every submitted answer. The strict xfail is gone; `test_long_pause_registers_again_after_a_partial_answer` passes as a plain test (QA suites 0 xfail in `make check`), and the slice 13 suite repeats the sequence for partial, incorrect, correct, interaction and reset on the function grapher.
- D-S12-02 CLOSED: number-line handle is drawn above the tick row; the "-3" label is fully visible in `slice12_number_line_browser.mjs` screenshots (he and en, regenerated in cycle 36); that script is 108 PASS 0 FAIL against the current build.
- D-S12-03 CLOSED: `curriculum/v0.9/problems/alg-8-inequality-1var.yaml` header now reads "Problem bank v0.9" and its distractor comment says "still true in v0.9". (Observation: the other seven v0.9 bank files still open with "Problem bank v0.4"; same cosmetic class, not raised as a defect.)
- D-S12-04 CLOSED: `tests/e2e/slice1_chat_e2e.mjs` updated (starts through the picker's free-try block; the formula-then-"?" and display-math checks apply to whatever reply shapes the mock sequence produces and are INFO when absent): 34/34 pass against the current build. It regenerated the three tracked `slice1-screenshots/chat-*.png` files.

## Observations (not defects)
- Teacher path now shows artifact rows after marks ("Number line: Partial", "Correct"), consistent with teacher-view spec 4.6; `result_label` never carries values.
- Open item for teachers (carried): choose עיגול ריק/מלא or פתוח/סגור and confirm "קרן"; all new strings are `verified: false`.
- Mobile width of the teacher view still not exercised beyond the 360 px number-line run (carried from slice 11).

## Files
- `tests/evals/test_slice12_number_line_qa.py` (new, 47 tests: 46 pass, 1 strict xfail)
- `tests/e2e/slice12_number_line_browser.mjs` (new)
- `tests/TEST_PLAN.md` (slice 12 section)
- `tests/reports/slice12-screenshots/` (4 screenshots)
