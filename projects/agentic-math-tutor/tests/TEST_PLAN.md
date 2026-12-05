# Test plan - Agentic Math Tutor

Owner: qa-engineer. Status: started with Slice 1 (chat shell). Rows for later slices are placeholders until those slices land.
Rules: synthetic personas and sentinel strings only; mock provider only (`AMT_PROVIDER=mock`); no real model call until the ADR-0010 gate is met (Q-TERMS).

## Suites and how to run

| Suite | Location | Command (from `projects/agentic-math-tutor/`) |
| --- | --- | --- |
| Backend unit and API | `app/backend/tests/` | `make check` (pytest, coverage) |
| Frontend unit, DOM rendering, R-1 fixtures (39) | `app/frontend/tests/` | `make check` (vitest, coverage) |
| R-1 geometry (Chromium) | `app/frontend/tests/geometry/r1-geometry.spec.ts` | `cd app/frontend && npm run test:geometry` |
| Slice 1 browser e2e on the built SPA | `tests/e2e/slice1_chat_e2e.mjs` | start the demo server, then `BASE=http://127.0.0.1:<port> node tests/e2e/slice1_chat_e2e.mjs` |
| Privacy (backend) | `tests/privacy/` | `uv run --project app/backend pytest -c app/backend/pyproject.toml tests/privacy --no-cov` |
| Terminology and no-hardcoded-curriculum | `tests/terminology/` | `uv run --project app/backend pytest -c app/backend/pyproject.toml tests/terminology --no-cov` |

Coverage floors (ADR-0009 T-5, accepted for the first Build slice): 85 percent on `privacy/`, `curriculum/`, `session/`, `api/`; 70 percent overall.

## Slice 1 traceability (chat shell)

| PRD item | Test | Status 2026-12-04 |
| --- | --- | --- |
| AC-16.1 controls visible at 1280x720 | e2e (all controls inside viewport, no page scroll, no voice placeholder) | pass |
| AC-16.3 live preview, LTR isolate | e2e + vitest FormulaPreview/TutorChat | pass |
| AC-16.4 thinking indicator | e2e (<= 200 ms) + vitest | pass |
| AC-16.5 no internals in chat DOM | e2e DOM text scan | pass |
| AC-16.6 end session clears data | e2e (DOM, 410 after end) + vitest + backend | pass (UI-1 return is a "new conversation" screen; persona picker is a later slice) |
| AC-16.7 ASCII typing table | vitest `typedInput`, `asciiToTex` | pass (unit) |
| AC-17.1, 17.2 language switch, per-bubble dir | e2e + vitest | pass |
| AC-17.3 mirrored layout, formulas unmirrored | e2e screenshots (reviewed by eye) | pass (visual) |
| AC-03.2 / ADR-0005 rendering rules | R-1 fixtures (DOM, 39) + geometry (7) + real-chat punctuation check in e2e | pass |
| AC-13.1, AC-13.6, PR-1..PR-6, NFR-5 (shell scope) | `tests/privacy`, e2e storage and network checks | pass, see report findings |
| AC-12.1 glossary conformance | `tests/terminology` | partial: see D-S1-03 |
| AC-16.2, 18.x, 19.x, 20.x (artifacts, picker, teacher view, error states beyond retry) | not in Slice 1 | not run |

## Carried items (owner and status are tracked in `tests/reports/slice1-chat-shell-gate.md`)

S-1..S-4 quiz shuffle (needs quiz slice), T-1..T-4 toolset privacy, L-1..L-5 live provider (not built), W-8..W-10 wireframe doc hygiene, P-4..P-6 PRD hygiene.

## Slice 2 traceability (tutor agent and ladder on the mock provider)

Suite: `tests/evals/test_slice2_pedagogy_eval.py` (all nine personas, he and en, student turns read from `curriculum/v0.7/personas.yaml`).
Run: `uv run --project app/backend pytest -c app/backend/pyproject.toml tests/evals --no-cov`. `xfail(strict=True)` marks an open defect (D-S2-xx); fixing it turns the run red until the marker is removed. `make check` now runs these suites (`make qa-suites`) and the pre-commit hooks (`make precommit`, no git hook installed).

| Rule (escalation-ladder, D4, D9, privacy) | Test | Status 2026-12-04 |
| --- | --- | --- |
| Events and rung per turn match the persona file | `test_events_and_rung_follow_the_persona_file_turn_by_turn` | pass (18 runs) |
| No final answer before rung 4 or D4 | `test_no_final_answer_before_rung_four_or_d4`, artifact-mode test | pass |
| Rung 4 only with entry conditions; first help_request never rung 4 | `test_p05_rung_four_entry_conditions_hold`, `test_first_help_request_...`, `test_personas_without_rung_four_conditions_...` | pass; load-time enforcement missing (D-S2-06) |
| Check after success posed, last, with C-9 divider | `test_check_question_follows_every_close_...`, divider test | pass except P08 (D-S2-03) |
| Transitions explained by a signal | `test_every_escalation_carries_its_trigger_signals` | pass except P08 (D-S2-04); 4 to 3 not logged (D-S2-05) |
| Stepping-stone choice and reason logged | `test_stepping_stone_choice_and_reason_are_logged` | pass |
| D4 events, order, no D4 without explicit statement | `test_d4_*` | pass; event lag (D-S2-08) |
| Adaptation by track / preference (G4) | `test_threshold_adjustments_...`, `test_tracks_are_observable_...` | pass (engine thresholds identical per OQ-12) |
| Events carry no content; coded values only; logs and stdout clean | `test_events_are_coded_and_never_contain_message_content` | pass |
| Loopback on a wide bind (real socket) and single worker | `test_wide_bind_...`, `test_launcher_refuses_...` | pass; clean message missing (D-S2-07) |
| AI disclosure | vitest `TutorChat.test.tsx` + string test | pass |
| Glossary conformance of persona scripts (G6) | `test_persona_scripts_type_no_math_words_outside_the_glossary` | FAIL (D-S2-01) |

## Open test debts

- Teacher view (G9) and artifact templates (G8): N/A until those slices. The persona picker is not in the UI yet, so persona sessions are verified through the API only (no browser run of a persona session).
- The mock tutor never reads student text, so the eval proves script conformance, not a ladder engine (D-S2-09). Re-run the same eval against the live-provider engine when it exists.
- Artifact template spec tests (G8) and teacher view (G9): N/A until those slices.
- CI is authored but not installed (`deploy/ci/`); G1 "CI green" cannot be evidenced yet.
- Screenshot baselines are advisory (ADR-0005); geometry and DOM assertions are the gate.

## Slice 5 traceability (curriculum v0.7, check_wrong_first_answer, D-S3-03)

Report: `tests/reports/slice5-v07-check-exit-gate.md`. App pinned to v0.7; QA-suite pin edits reviewed (version strings only, no assertion loosened).

| Rule | Test | Status 2026-12-04 |
| --- | --- | --- |
| v0.7 ladder-config adds only `check_wrong_first_answer` to engine_derived | `tests/evals/test_ladder_diff.py` (6 tests) | pass |
| Wrong first check answer after a full solution: one 3 to 1 transition with that id, never rung 4, exclusive with unaided_correct_step | `test_p05_v1_wrong_first_check_answer_scenario` (replay: real P05 to the pending check, then synthetic steps from `scenarios/p05_wrong_first_check_answer.yaml`; mutation-checked) | pass (synthetic: mock never reads student text, D-S2-09) |
| Developer unit tests: correct first answer, help_request / negative_reply before an answer, wrong check after a normal solve logs none | `app/backend/tests/test_check_exit.py` | pass |
| Events carry ids and coded fields only (replay path included) | P05-V1 replay allow-list check; `test_events_are_coded_...` | pass |

Open: the wrong-first-answer is not derived from a live typed answer (no answer-checker on check turns in the mock); re-run P05-V1 against the live engine when it exists.

## Slice 6 traceability (D-S5-01 fix, ladder doc v0.6 section 6b)

Report: `tests/reports/slice6-d-s5-01-gate.md`. Suite: `tests/evals/test_slice6_rulings_6b.py` (P05 replay without 3 to 2; same-step long_pause plus wrong first check answer; result vocabulary incorrect/fail/partial/none/pass/success). Open: D-S6-01 (partial then incorrect, 2 failing tests left red on purpose).

## Slice 9: persona picker (2026-12-05)
| AC | Test |
| --- | --- |
| AC-18.1, 18.3, AC-01.3 | `app/frontend/tests/PersonaPicker.test.tsx`, `PersonaPickerQA.test.tsx`, `tests/privacy/test_slice9_picker.py` |
| AC-14.4 (notice only) | `PersonaPicker.test.tsx` mock/live notice |
| AC-18.5 | Tab order in jsdom; 1280x720 pixel check pending e2e |
| Privacy (storage, payload) | `PersonaPickerQA.test.tsx`, `test_slice9_picker.py` |
Report: `tests/reports/slice9-persona-picker-gate.md`.

## Slice 10: quick-quiz wiring (cycle 14 re-gate, 2026-12-05)
| Item | Test |
| --- | --- |
| Ladder diff v0.7 to v0.8 (declared allowances only, no blanket exemption) | `tests/scripts/ladder_diff.py`, `tests/evals/test_ladder_diff.py` (v0.8 section, 19 negative variations) |
| ADR-0007 Amendment 4: interaction and step_completed yield zero artifact rows | `tests/evals/test_slice10_wiring_qa.py` (pure projection and HTTP) |
| Privacy: answer text not stored, logged or echoed; no key in payload; worked_example server-side only; session scoping | `tests/evals/test_slice10_wiring_qa.py`, dev suite `app/backend/tests/test_quiz_wiring.py` |
| Spec tests 2, 3, 7 end to end | closed in cycle 31: `tests/e2e/slice10_g8_api.py` (live API, he and en), `tests/e2e/slice10_g8_browser.mjs` (real Chromium 1280x720, he and en), frontend `quizWiring.test.tsx`, bank-wide build in `app/backend/tests/test_quick_quiz.py` |
| P08 quiz steps: ladder compliance, post-worked-example attempt, codes-only events | `tests/evals/test_slice10_p08_quiz_eval.py` (11 tests, he and en) |
| D-S10-10: 422 body never echoes input | `tests/evals/test_slice10_wiring_qa.py`, `app/backend/tests/test_validation_privacy.py`, `tests/privacy/test_slice1_privacy.py`, live check in `slice10_g8_api.py` |
Reports: `tests/reports/slice10-quick-quiz-wiring-gate.md`, `tests/reports/slice10-g8-close-gate.md`.

## Slice 11: full teacher view (cycle 32, 2026-12-05)
| Item | Test |
| --- | --- |
| G9: summary, misconceptions, teaching path with escalations for P05, P07, P08 (he, en) | `tests/evals/test_slice11_teacher_view_qa.py`, `tests/e2e/slice11_teacher_view_browser.mjs` (147 checks), `app/backend/tests/test_teacher_view.py` |
| AC-10.5 / ADR-0011: no content, identity, clock, rung numbers or signal IDs in the view or the logs | same suites plus live DEBUG log grep (report section 4) |
| D-S10-12 quiz label follows correctness (no `partial`); D-S10-11 chat not squeezed | `tests/e2e/slice10_g8_browser.mjs` (52 checks), slice 11 browser script |
| AC-19.6 ended session: view gone, 410 | slice 11 browser script, `test_slice11_teacher_view_qa.py` |
| Developer-reported gaps D-S11-01..04 | strict xfails in `test_slice11_teacher_view_qa.py` (remove the marker when fixed) |
Report: `tests/reports/slice11-teacher-view-gate.md`. Open: mobile width of the teacher view; vitest for `TeacherView.tsx` (D-S11-06).

## Slice 12: number-line template, D-S11-01..04, curriculum v0.9 (cycle 33, 2026-12-05)
| Item | Test |
| --- | --- |
| Answer-check table (8 combinations per bank item, HTTP), mc_id only for common_errors triples, no stored values | `tests/evals/test_slice12_number_line_qa.py`, dev suite `app/backend/tests/test_number_line.py` |
| No solution to the client before rung 4; show_solution refused at rungs 1 to 3 and only one in the P05 stream | same, plus `tests/e2e/slice12_number_line_browser.mjs` |
| Neutral feedback (nl.* strings and response bodies) | same (string scan, he and en), browser script (rendered text) |
| RTL/LTR: canvas LTR in he and en, true minus, no overlap, 360 px | `slice12_number_line_browser.mjs` (he, en at 1280 and 360), math order check in Hebrew chat (28 spans) |
| Keyboard-only mark_solution flow, repeated partial | `slice12_number_line_browser.mjs` |
| D-S11-02..04 rulings: stone outcome, check_question partial/none rows, mastery precedence and not_secured invariant | `test_slice12_number_line_qa.py` (exhaustive mastery, invariant over roles) |
| Repeated partial: no wrong_streak, other signals still register; long_pause after a partial | `test_slice12_number_line_qa.py` (the long_pause test was a strict xfail for D-S12-01; the marker is removed, fixed in cycle 35) |
| Privacy: logs, requests, storage | `test_slice12_number_line_qa.py` (log capture), browser script, live DEBUG log grep |
Report: `tests/reports/slice12-number-line-gate.md`. D-S12-01..03 closed and D-S12-04 fixed in cycle 36 (`slice1_chat_e2e.mjs` now starts through the persona picker's free-try block, 34/34 pass).

## Slice 13: function-grapher template, Tier 1 (cycle 36, 2026-12-05)
| Item (spec "Tests" list in `docs/artifacts/function-grapher.md`) | Test |
| --- | --- |
| 1 Schema: 9 bank items validate and build; 26 invalid-param cases give `params_invalid`; explore not built | `tests/evals/test_slice13_function_grapher_qa.py` (sections 1), dev suite `app/backend/tests/test_function_grapher.py` |
| 2 Resolved ranges and handle/marker start positions per item (oracle from the spec text), thinned grid for `prob-lf-03` | same (section 2), browser script (grid line counts <= 40, labelled ticks <= 12) |
| 3 Not mirrored: ticks increase left to right in he and en, y axis left, no Hebrew in SVG text, U+2212, KaTeX LTR | `tests/e2e/slice13_function_grapher_browser.mjs` (he, en at 1280x720 and 360x740, 9 scenarios each) |
| 4 Leak: no forbidden key, canonical equation, pair or point-set in any payload at rungs 1 to 3 (all 9 items, every student mode), DOM and SSE; show_solution refused at rungs 1 to 3, accepted at 4 and worked example, tex and axis points correct | eval section 3, browser script (DOM scan before rung 4) |
| 5 Grading table (spec list verbatim, plus seeded sweeps against an independent oracle: build_line, fit_line, full 0.5 lattice for `prob-sy-01`) and `mc_id` rules | eval section 4 |
| 6 Properties: no mc_id on correct, 422 and no event for out-of-range, off-lattice, wrong count, bool, NaN; determinism; attempts and lock; cap 60 | eval section 4 |
| 7 Ladder: wrong_streak (incorrect +1, partial 0, correct reset), interaction/reset neutral, long_pause registers again after partial, incorrect, correct, interaction, reset (D-S12-01 class) | eval section 5 |
| 8 Keyboard, nudge pad, pointer drag, clamp, reset, throttle (one interaction per second) | browser script |
| 9 Read modes: no Check, readout position only, interaction events only | eval section 4, browser script |
| 10 Range edges, 360 px fit, no overflow, 44 px hit area, nudge 40 px | browser script |
| 11 Strings: 22 `gr.*` keys he and en, `verified: false`, `{term:}` resolve, no hard-typed Hebrew term, no left/right or values, teacher name = glossary term | eval section 7 |
| Privacy: events hold ids, enums, counts only; logs carry no coordinates, equations, ids, Hebrew; teacher rows labels only | eval section 6, browser script (storage, same origin, body shape) |
Browser run needs `tests/e2e/slice13_function_grapher_server.py` (no persona script attaches a grapher yet; the launcher substitutes P05's first artifact through the app's own builder and SSE path). Report: `tests/reports/slice13-function-grapher-gate.md`; screenshots `tests/reports/slice13-screenshots/`.
Not covered (carried): Escape-reverts-uncommitted-move (arrow moves commit on key release in Playwright, so no uncommitted state is observable), `explore` (not built), real-model run (not approved).

## Slice 14: equation-balancer template, Tier 2 (cycle 39, 2026-12-05)
| Item (spec "Tests" 1-7 and "Additional tests" 8-13 in `docs/artifacts/equation-balancer.md`) | Test |
| --- | --- |
| 1 Schema: 3 bank items validate; 20 invalid-param cases (three equations, product, no/infinite solution, one-equation elimination, denominator, power, inequality, coefficient over 99, decimals, Hebrew variable, code injection) give `params_invalid` | `tests/evals/test_slice14_equation_balancer_qa.py` section 1, dev suite `app/backend/tests/test_equation_balancer.py` |
| 2 and 9 Step semantics: section-4 fixture table (8x = 24 correct, subtract partial, one-sided divide incorrect and not applied, prob-sy-04 double correct, prob-sy-02 substitute then simplify), one-variable fixtures, 120-case seeded sweep against a sympy equivalence oracle, 15 malformed or forbidden steps give 422 and no event | eval section 2 |
| 3 Server state is the source of truth: replay equals sympy replay, forged fields never move the state | eval section 2 |
| 4 No auto-solve before rung 4: payload at rungs 2 and 3 has no forbidden key or canonical string, leak guard trips, show_solution refused at rungs 1 to 3, accepted at rung 4 and in worked-example state, worked lines each hold at the oracle solution; worked-example flag is not a request field | eval section 3, browser script (DOM and SSE) |
| 5 Hebrew fixtures: equation lines LTR and Latin-only in he and en, parentheses and minus in order, no overflow at 1280 and 360 px | `tests/e2e/slice14_equation_balancer_browser.mjs` |
| 5 (equal sign alignment) | browser script; 6 FAILs, defect D-S14-02 |
| 6 Keyboard: add the equations then the final answer, keyboard only | browser script |
| 7 Step cap and event cap 60 | eval section 6 (plus browser cap screenshot) |
| 8 Answer row: swapped pair gives incorrect with `MC-ordered-pair-reversed`, one value partial with null mc, equal fractions correct, locked after correct | eval section 4 |
| 10 One-sided: not applied, index unchanged, no wrong_streak change; MC only when the skill links it | eval sections 4 and 5 |
| 11 Rung floor, de-escalation survival, show_solution refused at rungs 1 to 3 | eval section 3 |
| 13 Strings: 30 `eb.*` keys he and en, `verified: false`, `{term:}` resolve, no hard-typed Hebrew term, no digits or "!" , teacher name = glossary term | eval section 8 |
| Ladder (spec section 6): wrong_streak, long_pause registers again after every committed event, malformed step is not an attempt, scripted session not double-signalled | eval section 5 |
| Privacy: events ids, enums, counts only; DEBUG logs carry no equations, operands, values, ids, Hebrew; teacher rows labels only; session end drops the record; browser run: no storage, same origin, body shape | eval sections 7, browser script, `/tmp` DEBUG log scan |
| D9 check after artifact success (D-S13-02 follow-up) and D4 worked example at rung 4 for the balancer; script validator refuses show_solution before rung 4 | eval section 9 |
| D-S13-01 closure (grapher reset after correct refused), no `xfail` marker left in the repo except the one for D-S14-01 | eval last section |
Browser run needs `tests/e2e/slice14_equation_balancer_server.py` (no persona script attaches a balancer; the launcher substitutes P05's first artifact through the app's own builder and SSE path). Report: `tests/reports/slice14-equation-balancer-gate.md`; screenshots in `tests/reports/slice14-screenshots/`.

## Slice 15: geometry-construction template, Tier 2 (cycle 42 gate, 2026-12-05)

Spec: `docs/artifacts/geometry-construction.md` (Tests 1-7 plus the cycle 41 rulings 1-7). Also re-verifies D-S14-01..05.

| Spec test or ruling | Test |
| --- | --- |
| Labelling check, partial with mc_id, no solution before rung 4, lock after correct, one hypotenuse (422, not an attempt), 40-interaction cap then Check still grades, pairing, privacy, DEBUG log scan, script validator, glossary and `gc.*` strings | `tests/evals/test_slice15_geometry_qa.py` (50 passed) |
| Not mirrored in he, no Hebrew `<text>` in the SVG (Test 6), role text tags (ruling 7), no clipping or overlap, 40 px controls, 360 px, keyboard, storage, same origin, console | `tests/e2e/slice15_geometry_browser.mjs` via `tests/e2e/slice15_geometry_server.py` (284 PASS, 10 FAIL: D-S15-01, D-S15-02) |
| D-S14-01 (worked sequence ends y = 5), D-S14-02 (equal signs), D-S14-03, D-S14-04 ruling, D-S14-05 glossary term | eval file section 1, `tests/e2e/slice14_equation_balancer_browser.mjs` (244 PASS, 0 FAIL) |
Report: `tests/reports/slice15-geometry-construction-gate.md`.

### Slice 15 re-gate (2026-12-05): PASS
Rulings 10 and 11 mapped to `tests/e2e/slice15_geometry_browser.mjs` (394 PASS, 0 FAIL): letter-only role tags (a, b, c), strict no-Hebrew SVG text, SVG text-set check, tag size at least 22 px, HTML legend (absent before a mark, three rows at `show_solution`), 41st-interaction test (label and pair, he/en, 1280/360). D-S15-01, -02, -03 closed. See `tests/reports/slice15-geometry-construction-gate.md`.

## Build exit traceability (cycle 44, 2026-12-05, build fad1244 plus 2 test edits)

Status key: P = passing automated test, M = documented manual check or probe from this run, PART = partly implemented or tested, GAP = no implementation or no test, NA = not applicable in this build (PRD-conditional).
Totals over the 126 PRD acceptance criteria (updated cycle 53): P 98, M 8, PART 4, GAP 9, NA 7 (was P 95, PART 7 at cycle 44). Gate report: `tests/reports/release-gate-2026-12-05-fad1244.md`.

Suites run this cycle: `make check` (cycle 44 counts; cycle 53: backend 872, frontend 593, QA suites 722, see cycle 53 note below; lint, format, types, pre-commit all OK); `npm run test:geometry` (7); e2e scripts slices 1, 10 (api and browser), 11, 12, 13, 14, 15 (not part of `make check`); privacy suite re-run at the served curriculum v0.9 (24); `tests/scripts` problem_bank_check, mock_scenarios_check and ui_strings_check (all PASS).

E2E launch recipe (from `projects/agentic-math-tutor/`, mock provider): `AMT_PROVIDER=mock uv run --project app/backend python tests/e2e/slice10_g8_server.py 8731 app/frontend/dist /tmp/log.txt` serves slices 1, 10, 11, 12; slices 13, 14, 15 use their own `*_server.py` launchers on 8763, 8764, 8765. Then `BASE=http://127.0.0.1:<port> node tests/e2e/<script>.mjs` (slice 10 api: `python3 tests/e2e/slice10_g8_api.py http://127.0.0.1:8731`).

| AC | Status | Test or evidence |
| --- | --- | --- |
| AC-01.1 | P | slice1 e2e (thinking <= 200 ms), backend stream tests; mock provider only (OQ-01 cap unset) |
| AC-01.2 | P | `test_tutor` P05 walk, problem_seq tests, `tests/evals/test_slice2_pedagogy_eval.py` |
| AC-01.3 | P | `PersonaPickerQA.test.tsx`, `tests/privacy/test_slice9_picker.py`, slice 1 e2e |
| AC-01.4 | NA | report-produced check, needs real provider; not verifiable on mock (PRD text) |
| AC-02.1 | P | slice 1 e2e, `i18n.test.ts`, `test_turn_language_follows_the_request` |
| AC-02.2 | P | `tests/terminology` (consistency only: 0 of 187 terms verified) |
| AC-02.3 | P | slice 1 e2e, `i18n.test.ts`, `test_turn_language_follows_the_request` |
| AC-03.1 | P | R-1 fixtures (39 vitest), `npm run test:geometry` (7, Chromium), slice 10-15 e2e he/en |
| AC-03.2 | P | R-1 fixtures (39 vitest), `npm run test:geometry` (7, Chromium), slice 10-15 e2e he/en |
| AC-03.3 | P | R-1 fixtures (39 vitest), `npm run test:geometry` (7, Chromium), slice 10-15 e2e he/en |
| AC-04.1 | P | `test_slice2_pedagogy_eval.py` (9 personas x he/en, QA oracle), `test_p05_rung_four_entry_conditions_hold` |
| AC-04.2 | P | `test_signals.py` (17 vectors), allow-list tests, eval `test_events_are_coded_...` |
| AC-04.3 | P | eval stepping-stone/check tests, `test_slice6_rulings_6b.py`, `test_check_exit.py`, P05-V1 replay (synthetic: mock reads no student text, D-S2-09) |
| AC-04.4 | P | `test_slice2_pedagogy_eval.py` (9 personas x he/en, QA oracle), `test_p05_rung_four_entry_conditions_hold` |
| AC-04.5 | P | `test_signals.py` (17 vectors), allow-list tests, eval `test_events_are_coded_...` |
| AC-04.6 | P | `test_slice2_pedagogy_eval.py` (9 personas x he/en, QA oracle), `test_p05_rung_four_entry_conditions_hold` |
| AC-04.7 | P | eval stepping-stone/check tests, `test_slice6_rulings_6b.py`, `test_check_exit.py`, P05-V1 replay (synthetic: mock reads no student text, D-S2-09) |
| AC-04.8 | P | eval stepping-stone/check tests, `test_slice6_rulings_6b.py`, `test_check_exit.py`, P05-V1 replay (synthetic: mock reads no student text, D-S2-09) |
| AC-04.9 | P | eval stepping-stone/check tests, `test_slice6_rulings_6b.py`, `test_check_exit.py`, P05-V1 replay (synthetic: mock reads no student text, D-S2-09) |
| AC-05.1 | P | `test_signals.py`, `test_turn_signals.py`, `test_slice3_signal_engine.py` (fake clock, heartbeat) |
| AC-05.2 | P | `test_slice3_signal_engine.py`, `test_slice7/8_*adversarial.py` |
| AC-05.3 | P | `test_slice3_signal_engine.py`, `test_slice7/8_*adversarial.py` |
| AC-05.4 | P | `test_signals.py`, `test_turn_signals.py`, `test_slice3_signal_engine.py` (fake clock, heartbeat) |
| AC-05.5 | P | `test_signals.py`, `test_turn_signals.py`, `test_slice3_signal_engine.py` (fake clock, heartbeat) |
| AC-06.1 | P | persona sessions pass; free try filters by grade and track: `test_freetry.py` (33 spec rows + helpers), `tests/evals/test_free_try_qa.py`, `freeTry.test.tsx`, `tests/e2e/free_try_browser.mjs` (rows 11, 16, 17, 25; pool limits for grades 7 and 9 are O-3, not a defect) |
| AC-06.2 | M | manual: P01 vs P06 differ in skill and scaffolds, not same skill (D-4); see G4/DS-5 |
| AC-06.3 | PART | mastery state computed (`mastery.py`) and shown in teacher view; no tutor move to easier/harder skill (D-G44-07) |
| AC-06.4 | P | `test_freetry.py` (33 spec rows + helpers), `tests/evals/test_free_try_qa.py`, `freeTry.test.tsx`, `tests/e2e/free_try_browser.mjs` (rows 15, 16, 32 swap test; he form in `test_he_row_15`). Mock has no items for out-of-subset skills, so it says so and cannot work on it (O-8) |
| AC-06.5 | P | `tests/scripts/problem_bank_check.py`, demo-subset validation in `tests/evals`, `tests/terminology` |
| AC-06.6 | P | `test_freetry.py` (33 spec rows + helpers), `tests/evals/test_free_try_qa.py`, `freeTry.test.tsx`, `tests/e2e/free_try_browser.mjs` (rows 1, 18, 19, 26; he forms from glossary terms; browser he and en) |
| AC-06.7 | P | `tests/scripts/problem_bank_check.py`, demo-subset validation in `tests/evals`, `tests/terminology` |
| AC-07.1 | GAP | no preference-to-behavior config or code (D-G44-02) |
| AC-07.2 | GAP | no thumbs control or event, only two i18n strings (D-G44-02) |
| AC-07.3 | P | P07/P08 evals, `test_tutor` D4 tests, slice 11 teacher view e2e |
| AC-07.4 | P | P07/P08 evals, `test_tutor` D4 tests, slice 11 teacher view e2e |
| AC-07.5 | P | P07/P08 evals, `test_tutor` D4 tests, slice 11 teacher view e2e |
| AC-07.6 | P | `test_tutor.py::test_threshold_adjusted_is_derived_from_state_not_the_script`, `test_threshold_adjusted_ignores_scripted_old_and_clamps_to_ranges`, P04 eval (D-G44-07, verified cycle 53) |
| AC-07.7 | P | `app/backend/tests/test_tutor.py::test_restart_after_return_is_allowed_once_after_a_later_success` and `test_return_is_for_the_rest_of_the_session_without_a_later_success` (D-G44-07, verified cycle 53) |
| AC-08.1 | P | slice 10-15 gates and e2e (he/en), `test_quick_quiz*.py`, `test_number_line.py`, `test_function_grapher*.py`, `test_equation_balancer.py`, `test_geometry_construction.py` |
| AC-08.2 | P | slice 10-15 gates and e2e (he/en), `test_quick_quiz*.py`, `test_number_line.py`, `test_function_grapher*.py`, `test_equation_balancer.py`, `test_geometry_construction.py` |
| AC-08.3 | P | slice 10-15 gates and e2e (he/en), `test_quick_quiz*.py`, `test_number_line.py`, `test_function_grapher*.py`, `test_equation_balancer.py`, `test_geometry_construction.py` |
| AC-08.4 | P | 5 templates built; persona scripts attach 3 (geometry P03, number line P05, quick quiz P08) |
| AC-08.5 | P | slice 10-15 gates and e2e (he/en), `test_quick_quiz*.py`, `test_number_line.py`, `test_function_grapher*.py`, `test_equation_balancer.py`, `test_geometry_construction.py` |
| AC-09.1 | NA | voice is Next (ADR-0006 Amendment 1); control absent, verified by slice 1 e2e and source scan |
| AC-09.2 | NA | voice is Next (ADR-0006 Amendment 1); control absent, verified by slice 1 e2e and source scan |
| AC-09.3 | NA | voice is Next (ADR-0006 Amendment 1); control absent, verified by slice 1 e2e and source scan |
| AC-09.4 | NA | voice is Next (ADR-0006 Amendment 1); control absent, verified by slice 1 e2e and source scan |
| AC-09.5 | NA | voice is Next (ADR-0006 Amendment 1); control absent, verified by slice 1 e2e and source scan |
| AC-10.1 | P | `test_teacher_view.py`, `test_slice11_teacher_view_qa.py`, `slice11_teacher_view_browser.mjs` (147 PASS) |
| AC-10.2 | P | `test_teacher_view.py`, `test_slice11_teacher_view_qa.py`, `slice11_teacher_view_browser.mjs` (147 PASS) |
| AC-10.3 | P | `test_teacher_view.py`, `test_slice11_teacher_view_qa.py`, `slice11_teacher_view_browser.mjs` (147 PASS) |
| AC-10.4 | P | `test_teacher_view.py`, `test_slice11_teacher_view_qa.py`, `slice11_teacher_view_browser.mjs` (147 PASS) |
| AC-10.5 | P | `test_teacher_view.py`, `test_slice11_teacher_view_qa.py`, `slice11_teacher_view_browser.mjs` (147 PASS) |
| AC-10.6 | P | `test_teacher_view.py`, `test_slice11_teacher_view_qa.py`, `slice11_teacher_view_browser.mjs` (147 PASS) |
| AC-10.7 | P | `test_teacher_view.py`, `test_slice11_teacher_view_qa.py`, `slice11_teacher_view_browser.mjs` (147 PASS) |
| AC-10.8 | P | `test_teacher_view.py`, `test_slice11_teacher_view_qa.py`, `slice11_teacher_view_browser.mjs` (147 PASS) |
| AC-10.9 | P | `test_teacher_view.py`, `test_slice11_teacher_view_qa.py`, `slice11_teacher_view_browser.mjs` (147 PASS) |
| AC-11.1 | P | `curriculum/loader` tests, `test_slice3_signal_engine.py` (version drop-in, missing ladder version), `tests/scripts/problem_bank_check.py`, teacher view header tests |
| AC-11.2 | P | `curriculum/loader` tests, `test_slice3_signal_engine.py` (version drop-in, missing ladder version), `tests/scripts/problem_bank_check.py`, teacher view header tests |
| AC-11.3 | P | `curriculum/loader` tests, `test_slice3_signal_engine.py` (version drop-in, missing ladder version), `tests/scripts/problem_bank_check.py`, teacher view header tests |
| AC-11.4 | P | `curriculum/loader` tests, `test_slice3_signal_engine.py` (version drop-in, missing ladder version), `tests/scripts/problem_bank_check.py`, teacher view header tests |
| AC-11.5 | P | `curriculum/loader` tests, `test_slice3_signal_engine.py` (version drop-in, missing ladder version), `tests/scripts/problem_bank_check.py`, teacher view header tests |
| AC-11.6 | P | `curriculum/loader` tests, `test_slice3_signal_engine.py` (version drop-in, missing ladder version), `tests/scripts/problem_bank_check.py`, teacher view header tests |
| AC-11.7 | P | `curriculum/loader` tests, `test_slice3_signal_engine.py` (version drop-in, missing ladder version), `tests/scripts/problem_bank_check.py`, teacher view header tests |
| AC-11.8 | PART | `problem_bank_check.py` reports 5 grade 8 demo-subset skills with no persona script (alg-8-linear-function, alg-8-line-equation, alg-8-system-linear-eq, num-8-percent-applications, geo-8-triangle-congruence); AC says it fails until D-14 personas exist (D-G44-08) |
| AC-11.9 | P | `curriculum/loader` tests, `test_slice3_signal_engine.py` (version drop-in, missing ladder version), `tests/scripts/problem_bank_check.py`, teacher view header tests |
| AC-12.1 | P | `tests/terminology` (6 tests); forbidden_variants: 0 defined, so that part is vacuous |
| AC-12.2 | P | `tests/terminology` (6 tests); forbidden_variants: 0 defined, so that part is vacuous |
| AC-13.1 | P | `tests/privacy` (24), `test_backend.py` (TTL, ids, locks), slice 1 e2e (storage, network), DEBUG log scan this run |
| AC-13.2 | P | `tests/privacy` (24), `test_backend.py` (TTL, ids, locks), slice 1 e2e (storage, network), DEBUG log scan this run |
| AC-13.3 | P | `tests/privacy` (24), `test_backend.py` (TTL, ids, locks), slice 1 e2e (storage, network), DEBUG log scan this run |
| AC-13.4 | P | `tests/privacy` (24), `test_backend.py` (TTL, ids, locks), slice 1 e2e (storage, network), DEBUG log scan this run |
| AC-13.5 | P | `tests/privacy` (24), `test_backend.py` (TTL, ids, locks), slice 1 e2e (storage, network), DEBUG log scan this run |
| AC-13.6 | P | `tests/privacy` (24), `test_backend.py` (TTL, ids, locks), slice 1 e2e (storage, network), DEBUG log scan this run |
| AC-13.7 | P | `tests/privacy` (24), `test_backend.py` (TTL, ids, locks), slice 1 e2e (storage, network), DEBUG log scan this run |
| AC-14.1 | PART | every scriptable DS runs from the picker; `deploy/RUNBOOK.md` does not exist yet |
| AC-14.2 | P | `test_provider_failure_becomes_a_content_free_error_event`, frontend retry tests, mock reply < 1 s |
| AC-14.3 | P | `css-logical.test.ts` (18 px), probe this run: 18 px, formulas 19.8 px, contrast 14.2:1, no overflow at 1280x720 and 1920x1080 |
| AC-14.4 | P | `test_freetry.py` (33 spec rows + helpers), `tests/evals/test_free_try_qa.py`, `freeTry.test.tsx`, `tests/e2e/free_try_browser.mjs` (rows 2, 3, 10, 22, 29, 30; no echo, no computed value; mock-only lock `test_live_provider_is_refused...`). Hebrew strings unverified (O-7) |
| AC-14.5 | GAP | no readiness report or DS-10 status statement exists (D-G44-05); unchanged at cycle 53 |
| AC-15.1 | M | ADR-0003 reviewed in Architecture (document check) |
| AC-15.2 | P | `app/backend/tests/test_aggregate.py::test_off_by_default_and_stores_nothing` (config default False, accumulator disabled, nothing stored) |
| AC-15.3 | P | `test_aggregate.py`: `test_cell_below_minimum_is_neither_written_nor_exposed` (9 sessions hidden, 10 shown), `test_demo_build_refuses_cohort_learning` (startup check), aggregation correctness, no content or identifiers, free text rejected. No sink or UI in the MVP (design only) |
| AC-16.8 | P | string table `aiDisclosure` and `aiDisclosureScripted` (human-confirmed, both languages) checked by `tests/scripts/ui_strings_check.py` and `tests/evals/test_slice2_pedagogy_eval.py` (wording); rendered in `TutorChat.tsx` (strip J, scripted line when `session.scripted`). GAP: no DOM-level test for the 1280x720 visibility, both languages, free-try session yet |
| AC-16.1 | P | `slice1_chat_e2e.mjs` (34/34), `TutorChat.test.tsx`, `typedInput` tests |
| AC-16.2 | P | artifact e2e scripts (inline, chat column, scroll kept) |
| AC-16.3 | P | `slice1_chat_e2e.mjs` (34/34), `TutorChat.test.tsx`, `typedInput` tests |
| AC-16.4 | P | `slice1_chat_e2e.mjs` (34/34), `TutorChat.test.tsx`, `typedInput` tests |
| AC-16.5 | P | `slice1_chat_e2e.mjs` (34/34), `TutorChat.test.tsx`, `typedInput` tests |
| AC-16.6 | P | `slice1_chat_e2e.mjs` (34/34), `TutorChat.test.tsx`, `typedInput` tests |
| AC-16.7 | P | `slice1_chat_e2e.mjs` (34/34), `TutorChat.test.tsx`, `typedInput` tests |
| AC-17.1 | P | slice 1 e2e, `i18n.test.ts`, artifact e2e he/en |
| AC-17.2 | P | slice 1 e2e, `i18n.test.ts`, artifact e2e he/en |
| AC-17.3 | P | slice 1 e2e, `i18n.test.ts`, artifact e2e he/en |
| AC-18.1 | P | `PersonaPicker*.test.tsx`, `test_slice9_picker.py`, `test_tutor.py` persona validation, picker probe (9 cards in 1280x720 and 1920x1080) |
| AC-18.2 | P | `PersonaPicker*.test.tsx`, `test_slice9_picker.py`, `test_tutor.py` persona validation, picker probe (9 cards in 1280x720 and 1920x1080) |
| AC-18.3 | P | `PersonaPicker*.test.tsx`, `test_slice9_picker.py`, `test_tutor.py` persona validation, picker probe (9 cards in 1280x720 and 1920x1080) |
| AC-18.4 | P | slice 11 e2e (one action to open, one to return) |
| AC-18.5 | P | `PersonaPicker*.test.tsx`, `test_slice9_picker.py`, `test_tutor.py` persona validation, picker probe (9 cards in 1280x720 and 1920x1080) |
| AC-18.6 | P | `PersonaPicker*.test.tsx`, `test_slice9_picker.py`, `test_tutor.py` persona validation, picker probe (9 cards in 1280x720 and 1920x1080) |
| AC-19.1 | P | slice 11 e2e + `test_teacher_view.py` (410 after end, in-progress notice) |
| AC-19.2 | P | slice 11 e2e + `test_teacher_view.py` (410 after end, in-progress notice) |
| AC-19.3 | P | slice 11 e2e + `test_teacher_view.py` (410 after end, in-progress notice) |
| AC-19.4 | P | slice 11 e2e + `test_teacher_view.py` (410 after end, in-progress notice) |
| AC-19.5 | P | slice 11 e2e + `test_teacher_view.py` (410 after end, in-progress notice) |
| AC-19.6 | P | slice 11 e2e + `test_teacher_view.py` (410 after end, in-progress notice) |
| AC-20.1 | P | frontend retry/state tests, slice 1 e2e, `test_validation_privacy.py`, string-table tests |
| AC-20.2 | P | frontend retry/state tests, slice 1 e2e, `test_validation_privacy.py`, string-table tests |
| AC-20.3 | NA | voice is Next |
| AC-20.4 | P (component level) | `frontend/tests/artifacts/ArtifactFallback.test.tsx` (5 templates x he/en, in-chat continue), `test_quiz_wiring.py::test_render_failed_*`; no browser run (fault is dev-only), see `reports/artifact-render-fallback-slice.md` |
| AC-20.5 | P | frontend retry/state tests, slice 1 e2e, `test_validation_privacy.py`, string-table tests |
| AC-20.6 | P | frontend retry/state tests, slice 1 e2e, `test_validation_privacy.py`, string-table tests |
| AC-21.1 | P | probe this run (picker, chat, teacher view at 1280x720 and 1920x1080), artifact e2e 1280 and 360 |
| AC-21.2 | M | probe this run (computed sizes and contrast); `css-logical.test.ts` checks CSS text only |
| AC-21.3 | P | probe this run (picker, chat, teacher view at 1280x720 and 1920x1080), artifact e2e 1280 and 360 |
| AC-22.1 | M | `docs/ui/wireframes.md` checked this run: UI-1..UI-8 present, 87 cited US/AC ids all exist in the PRD, learning-designer review note present |
| AC-22.2 | M | `docs/ui/wireframes.md` checked this run: UI-1..UI-8 present, 87 cited US/AC ids all exist in the PRD, learning-designer review note present |
| AC-22.3 | M | `docs/ui/wireframes.md` checked this run: UI-1..UI-8 present, 87 cited US/AC ids all exist in the PRD, learning-designer review note present |
| AC-22.4 | M | `docs/ui/wireframes.md` checked this run: UI-1..UI-8 present, 87 cited US/AC ids all exist in the PRD, learning-designer review note present |
| AC-22.5 | M | `docs/ui/wireframes.md` checked this run: UI-1..UI-8 present, 87 cited US/AC ids all exist in the PRD, learning-designer review note present |
| AC-23.1 | P | `tests/scripts/problem_bank_check.py`, `test_quick_quiz*.py`, loader tests |
| AC-23.2 | P | `tests/scripts/problem_bank_check.py`, `test_quick_quiz*.py`, loader tests |
| AC-23.3 | P | `tests/scripts/problem_bank_check.py`, `test_quick_quiz*.py`, loader tests |
| AC-23.4 | P | `app/backend/tests/test_quick_quiz_qa.py` inequality-equivalence parametrized tests (`3 < x` = `x > 3`, scaled, negative-flip, `x >= 3` distinct) (D-G44-06, verified cycle 53) |
| AC-23.5 | P | `tests/scripts/problem_bank_check.py`, `test_quick_quiz*.py`, loader tests |
| AC-23.6 | P | `tests/scripts/problem_bank_check.py`, `test_quick_quiz*.py`, loader tests |
| AC-23.7 | P | `tests/scripts/problem_bank_check.py`, `test_quick_quiz*.py`, loader tests |


## Free-try matcher and planner slice (D-G44-01)

Spec `docs/pedagogy/free-try-matcher.md` v0.2. Suites: `app/backend/tests/test_freetry.py` (developer, 33 rows), `tests/evals/test_free_try_qa.py` (QA: Hebrew forms of rows 1/4/5/14/15/22, answer-seeking at length in he and en, D4/D9 exceptions, no-echo, notice strings, privacy sweep over events/summary/teacher-view/logs, no disk writes, mock-only lock, no network import in `freetry/`), `app/frontend/tests/freeTry.test.tsx`, browser `tests/e2e/free_try_browser.mjs`. Browser run: build the SPA to a scratch dir (the committed `dist` can be stale: `cd app/frontend && npx vite build --outDir /tmp/qa_dist --emptyOutDir`), start `AMT_PROVIDER=mock uv run --project app/backend python tests/e2e/slice10_g8_server.py 8731 /tmp/qa_dist /tmp/log.txt`, then `BASE=http://127.0.0.1:8731 node tests/e2e/free_try_browser.mjs` (he and en, 32 checks) and `slice1_chat_e2e.mjs` (34 checks; the opening-bubble check now expects the lobby welcome). Report: `tests/reports/free-try-matcher-planner-slice.md`; screenshots `tests/reports/free-try-screenshots/`.

## Cycle 53 refresh

Counts: backend 872 (870 pass, 2 fail), frontend 593 pass, QA suites 722 pass. The 2 backend failures (`test_tutor.py::test_all_nine_persona_scripts_load_and_resolve_in_both_languages`, `test_personas_endpoint_lists_scripted_synthetic_personas`) arise from an uncommitted persona P10 in `curriculum/v0.9/personas.yaml` (learning-designer work in progress) against tests that expect 9 personas (D-G53-01).
