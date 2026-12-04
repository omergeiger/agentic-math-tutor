# Slice 10 G8 close gate: quick-quiz mounted in chat (cycle 31)

Date: 2026-12-05. Scope: frontend mount of `QuickQuiz` in `TutorChat`, teacher-view artifact rows (`teacher_rows`), the 422 handler (D-S10-10), and the P08 scripted scenario (steps 1 and 2 carry quick-quizzes). Skills applied: `loop-plugin:qa-release-gate`, `loop-plugin:artifact-template-spec`, `loop-plugin:hebrew-math-rtl`, `loop-plugin:minors-privacy`, `loop-plugin:escalation-ladder`. Mock provider only, no real model calls, synthetic persona P08 only, nothing committed or pushed, no app source edited.

## Verdict: PASS. Slice 10 can be marked done.

No blocking or major defect. Two minor defects and three observations are listed below; none blocks the slice. D-S10-10 is verified fixed.

## Gate items (slice scope)

| # | Result | Notes / evidence |
| --- | --- | --- |
| G1 | PASS | `make check` run twice this cycle (before and after the QA additions), `check: OK`, exit 0. Backend pytest 282 passed; frontend vitest 441 passed (13 files); QA suites 297 passed before, 308 after the new eval; ruff, format, mypy, prettier, eslint, secret scan all pass. CI still not installed (carried open, devops). |
| G3 | PASS (P08 quiz steps) | `tests/evals/test_slice10_p08_quiz_eval.py`, 11 tests, he and en: no full solution before rung 4 (P08 never reaches rung 4, no `shown_solution`, the asked items are never solved by the tutor before the student answers), post-worked-example attempt follows each example, escalation 1 to 2 only on `followup_fail`, mode return at the second fail, quiz answers do not alter the scripted ladder. Other personas were not re-run for ladder compliance beyond the full QA suite in `make check`. |
| G7 | PASS (quick-quiz in chat and teacher rows) | Real Chromium at 1280x720, he (RTL) and en (LTR): quiz direction rtl/ltr, KaTeX math left-to-right inside the Hebrew stem and options (DOM x-order verified: `9 16`, `36 64 100`), short-answer input `dir=ltr` in both, no horizontal page scroll, quiz fits the viewport, teacher panel `dir`/`lang` follow the language. Screenshots in `tests/reports/slice10-g8-screenshots/`. |
| G8 | PASS for quick-quiz | Spec tests 1, 4, 5, 6 (earlier gates), 2 render he and en in the real chat (new), 3 interaction to event to teacher row end to end (new), 7 whole bank builds with no key (backend `test_whole_bank_builds_and_payloads_hide_the_key`) plus the P08 session end to end (new). The other four templates are not built; G8 for the MVP set as a whole stays open outside this slice. |
| G9 | PARTIAL (not this slice) | The new panel shows the artifact rows only (heading "Tool activity"). Session summary, detected misconceptions and the teaching path are not in the UI. Out of scope for slice 10, tracked under G9. |
| G10 | PASS | See privacy results below. |
| G11 | PASS | Mock provider only, no secrets, secret scan passed. |
| Others | N/A | Not in slice scope. |

## Task results

### 1. Frontend mount in TutorChat: PASS

Live browser run, `tests/e2e/slice10_g8_browser.mjs`, 44 checks, 0 failed (he and en):

- Step 1: the SSE `artifact` part replaces the streamed check-question bubble (no duplicate stem), renders a multiple-choice quiz with 3 radios and KaTeX math. Choosing the distractor 7 and pressing Check shows "not quite" with no answer revealed; the quiz then locks (`once` chat mode).
- Step 2: short-answer quiz, typed "21" gives a verdict with no answer revealed, locks.
- Steps 3 and 4 carry no quiz; the final 15 appears only in the scripted acknowledgement after the guided step.
- Language: the en run starts the Hebrew persona and switches to EN; the quiz and the teacher panel follow the language of the turn (stamped per message, AC-17.2).

### 2. Teacher-view panel (teacher_rows): PASS

After step 1 the panel shows one row, "שאלה קצרה: שגוי" / "Quick question: Wrong"; after step 2 it refreshes to two rows ("שגוי", "חלקי" / "Wrong", "Partial"). Rows carry only template name and a coded label (API keys exactly `row, template, result_label`); no option, answer, attempt number or kind appears in the DOM text. The panel is localized and `dir`-correct.

### 3. 422 handler (D-S10-10): PASS (fixed)

- Live: an answer of 500 chars with a sentinel prefix gives `{"detail":[{"loc":["body","answer"],"type":"string_too_long"}]}`; `/turns` with a bad `lang` and an extra field gives `literal_error` and `extra_forbidden` entries. No `input`, no `msg`, no sentinel in either body, he and en.
- Strict xfail removed by the developer; `test_validation_privacy.py` and the flipped assertion in `tests/privacy/test_slice1_privacy.py` pass. D-S1-05 (same defect on `/turns`) is fixed by the same handler.
- Unrelated 422 (`unknown_persona`) keeps its shape.

### 4. P08 scenario end to end on a live local backend: PASS

`tests/e2e/slice10_g8_server.py` starts the real app (mock provider, loopback, DEBUG root logger to a file); `tests/e2e/slice10_g8_api.py` runs P08 in he and en: 48 checks, 0 failed.

- SSE: step 1 ends with an `artifact` part (multiple choice, options as opaque `o_xxxxxx` tokens, no canonical, correct, mc_id, why or solution field); step 2 the same for short answer (keys exactly `artifact_id, template_id, schema_version, mode, stem`).
- Answer call: returns only `{"result":"incorrect"}` with `Cache-Control: no-store`; a second typed attempt is accepted (200); a third or oversized submit is refused.
- `/events`: teacher_rows `[wrong, partial, partial]` after the two answers in each language (typed "21" is the known misconception value, so it is `partial`; the answer endpoint still returns `incorrect` to the client). Events include `worked_example_shown`, `mode_return`, `artifact_shown`, `artifact_event`; the ended session returns 410.

### 5. Real browser check: PASS

Headless Chromium from the project's playwright-core, 1280x720, he (RTL) and en (LTR), 8 screenshots in `tests/reports/slice10-g8-screenshots/`.

### 6. Persona eval for the P08 quiz steps: PASS

`tests/evals/test_slice10_p08_quiz_eval.py` (new, in `make qa-suites`): quiz on steps 1 and 2 only; no rung-4 transition or full solution; the asked items (sqrt of 9+16, sqrt of 81+144) are never solved by the tutor before the student; worked examples are different problems (36+64, 144+25); each example is followed by the quiz and the attempt (`worked_example_shown < artifact_shown < artifact_event` for both); event sequence identical with and without quiz answers (the scripted persona does not double-log); `artifact_event` keys are exactly the allow-list with enum values only; teacher rows are coded only; no sentinel in events, rows or logs.

### 7. Privacy: PASS

| Check | Result |
| --- | --- |
| Server log (DEBUG root logger, whole live run, 4 sessions) | 41 lines: event names and enums only (`turn lang= n=`, `artifact_answer result=`, `session_created`, `session_ended`); 0 occurrences of the sentinel or the typed answer; stdout log also clean |
| Traces | none exist in the app; no tracing or analytics dependency |
| `/events` body | no sentinel, no `answer`, no `option_id`, no option token, no artifact id |
| 422 bodies | no echo (above) |
| Browser | only same-origin requests; answer bodies exactly `kind` plus `option_id` or `answer`; no content in URLs; localStorage, sessionStorage, cookies, IndexedDB all empty; console has no errors and no student text |
| Config | `AMT_LOG_CONTENT` and persistence refuse to be enabled (config tests green) |

## New defects

- D-S10-11 [minor] Teacher panel squeezes the chat at 1280x720. Repro: open a persona session, answer a quiz, press the teacher-view toggle: the panel sits in the status slot above the message list and the quiz Check button and the composer area scroll under the fold (`he-2-teacher-after-step1.png`). Nothing is lost (the list scrolls) but the list does not re-scroll on toggle. Suggest a max height with its own scroll for the panel, or a side layout.
- D-S10-12 [minor] Result label differs between modes for the same misconception. Repro: in P08, step 1 choosing the distractor 7 (mapped to `MC-root-of-sum-is-sum-of-roots` in the bank, `mc_fit: direct`) gives teacher label "wrong"; step 2 typing 21 (the same misconception) gives "partial" (`quick_quiz.py` `submit`: the MC branch sets `incorrect`, the short-answer branch sets `partial` when a common error matches). The `artifact_event.mc_id` is set in both. Teachers see inconsistent labels for one misconception. Decide the rule (the learning-designer owns the label meaning), then align the code or document it.

## Observations (not defects)

- `app/frontend/dist` (gitignored) is stale: it predates this slice and has no teacher-view toggle. I built into `/tmp/amt_qa_dist` for the run and did not touch `dist`. `make demo` rebuilds it, and `deploy/RUNBOOK.md` should say so for G13.
- The teacher panel is an in-chat toggle that shows only artifact rows; it is not the full teacher view (G9).
- In chat mode a first wrong MC answer locks the quiz (no retry); this follows the scripted flow and the `once` design.

## ladder_diff.py

No update needed: ladder-config v0.8 is unchanged this cycle, and `tests/evals/test_ladder_diff.py` is green in `make check`.

## Files changed (QA)

- `tests/evals/test_slice10_p08_quiz_eval.py` (new, 11 tests)
- `tests/e2e/slice10_g8_server.py`, `tests/e2e/slice10_g8_api.py`, `tests/e2e/slice10_g8_browser.mjs` (new live-run harness; run order: start the server with a frontend build directory and a log file, then the API script, then the browser script)
- `tests/reports/slice10-g8-screenshots/` (8 screenshots)
- `tests/TEST_PLAN.md` (slice 10 rows updated)
- This report.

## Recommendation

Mark slice 10 done. Carry D-S10-11 and D-S10-12 as minor. Open items elsewhere: G9 full teacher view, the other four artifact templates (G8 for the whole MVP set), CI install, Hebrew quiz strings still `he: false` pending the learning-designer.
