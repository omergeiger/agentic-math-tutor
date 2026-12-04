# Slice 10 re-gate: quick-quiz backend after D-S10-01..06 fixes (cycle 29)

Date: 2026-12-05. Scope: `backend/src/amt/artifacts/{registry,quick_quiz}.py`, `shared/artifact-schemas/quick-quiz.schema.json`, ADR-0007 Amendment 3. The quiz is still not wired into chat or `/api`, so end-to-end items (SSE payload, DOM, teacher-view rows, spec tests 2, 3 and 7 over the full bank) remain out of scope. Frontend `QuickQuiz.tsx` was not changed this cycle; its cycle 28 result stands. Skills applied: `loop-plugin:qa-release-gate` (slice-scope items G1, G7, G8, G10, G11), `loop-plugin:minors-privacy`.

## Verdict: PASS (slice scope), 3 new minor defects open

All six cycle 28 defects are fixed and verified by plain (non-xfail) tests. The re-gate probes found no blocking or major defect. Three new minor defects are logged and covered by strict xfail tests so they flip loudly when fixed. Not a release-gate PASS for the whole build; only slice 10 is assessed.

## Results

| Suite | Result |
| --- | --- |
| `make check` (ruff, eslint, format, mypy, tests, QA suites, pre-commit) | `check: OK`, exit 0 (after formatting QA's own new tests) |
| Backend pytest | 216 passed, 5 xfailed (strict, the 3 new defects) |
| Frontend vitest | 424 passed (12 files) |
| QA suites (evals, terminology, privacy) | 266 passed |
| Quiz-only run (`test_quick_quiz.py`, `test_quick_quiz_qa.py`) | all pass, 5 strict xfail |

## Cycle 28 defects, verification

| ID | Result | Evidence (plain tests in `test_quick_quiz_qa.py` unless noted) |
| --- | --- | --- |
| D-S10-01 huge exponent stall | FIXED | `test_huge_exponent_answer_is_cheap`; `_number` now requires `_PLAIN_NUMBER` (no exponent, no underscore, 30-digit bound) and max 64 chars; `test_numeric_strings_with_exponents_or_underscores_are_not_numbers` |
| D-S10-02 equivalent equations | FIXED | `test_equivalent_equation_forms_are_accepted`, `test_equation_equivalence_and_non_equivalence` (sample-point proportionality over Fractions) |
| D-S10-03 schema `allOf` and `http` | FIXED | `test_spec_schema_constraints` (3 params now raise); registry validator supports `allOf`, `if/then`, `not`, `anyOf`; stem and label pattern refuses `http` case-insensitively |
| D-S10-04 event shape | FIXED by decision | ADR-0007 Amendment 3: stored event now has `kind`, `result`, `attempt_n`, `mc_id`, `step_index`; teacher row is template name plus one result label (Q-C, AC-19.2). `test_event_carries_kind_and_attempt`, `test_choice_events_are_ids_enums_and_counts_only`, `test_common_error_is_partial_with_its_mc_id`, `test_teacher_row_is_name_plus_result_only`. Open follow-up (not a code defect): `ladder-config.yaml` `teacher_view_row_types.artifact_interaction.detail` still lists `[template_id, kind, result, attempt_n]`; Amendment 3 asks the learning-designer to change it to `[template_id, result_label]`. |
| D-S10-05 repr leak | FIXED | `test_repr_does_not_expose_the_key` (`repr=False` on `options`, `canonical`, `solution`, `option_mc`, `common_errors`) |
| D-S10-06 worked-example gate | FIXED | `test_worked_example_flag_allows_reveal_at_any_rung`, `test_worked_example_does_not_relax_other_modes`, `test_no_client_path_sets_worked_example` (keyword-only), new `test_worked_example_gate_is_server_side_only` and `test_worked_example_does_not_unlock_unknown_modes_or_skip_validation` |

## New probes (all PASS)

| Probe | Result | Evidence |
| --- | --- | --- |
| ReDoS and cost of `answers_match` | PASS | 15 hostile inputs (190-char unary, 60 nested parens, `x^4` chains, 190-digit numbers, `x^99999999999`, `2^2^2^2^2^2`, `x/0`, `0^0`, 199 spaces, regex-shaped digit runs) against equation and number canonicals: each under 0.5 s, none raises (`test_hostile_answers_are_cheap_and_never_crash`). Bounds in place: 64-char number cap, exponent <= 4, intermediate 4096 bits, paren depth 20, 200-char input cap |
| Schema pattern ReDoS | PASS | `test_stem_pattern_is_not_a_redos_vector`; pattern is a single anchored negative lookahead, linear |
| Equation false positives | PASS | `x=2` vs `x^2=4` both ways, `y=2x-1`, `y=2x`, `x=x`, `0=0`, `x>3` vs `x>=3`, `y==x` all rejected (`test_equation_equivalence_has_no_false_positives_on_nearby_forms`). Residual theoretical risk: four sample points cannot separate two crafted degree-4 polynomials; not reachable by a student typing an answer |
| Equation false negatives | PASS with minor gaps | Reordered sides, distributed products, scaled equations accepted. Gaps: D-S10-07, and `3 < x` vs `x > 3` (inequality reorder) is False; acceptable for MVP, noted |
| Answer key leakage to client | PASS | Whole quick-quiz bank at rungs 1-3: no canonical, `correct`, `mc_id`, `why` or curriculum option id in `render()`; tokens fresh per artifact; `reveal` only in `reveal_answer` mode; 3 wrong attempts can still enumerate an MC item (inherent to a quiz with immediate feedback; not a defect) |
| Event privacy (minors-privacy rules 1, 2, 6) | PASS | `test_event_is_content_free_for_every_path`: typed text, option tokens and `why` never in the event; keys within the ladder-config `artifact_event` allow-list; `mc_id` only a catalog id; `test_nothing_is_logged_or_written` still green; no storage, files or logger calls in the module |
| worked_example gating (D4, D9) | PASS | Flag is keyword-only; no `worked_example=` kwarg anywhere in `amt/` outside `artifacts/` (no API, tutor or model path sets it); rung 1-3 reveal refused without it, allowed with it; unknown mode, rung 0, wrong-template item and distractor-rule violations still refused with the flag set. Tutor `script.py` and `agent.py` use `worked_example` only as a tag and mode name; the future gateway wiring must be tested end to end when the quiz is hooked up |
| Attempt lifecycle | PASS | `attempts` counts committed answers only, locks after correct, refuses a third submit |

## Defects

- D-S10-07 [minor] Unicode minus and similar glyphs mark a correct answer wrong. Repro: `answers_match("−5", "-5")` and `answers_match("y = 2x − 1", "y = 2x - 1")` return False. Typographic minus comes from paste, phone and some RTL keyboard layouts; a correct answer then feeds `wrong_streak` and can escalate the ladder. Fix: map `− – —`, `×`, `·`, `⁄` to ASCII in `_norm`. Test: `test_unicode_minus_is_accepted` (strict xfail).
- D-S10-08 [minor] Normalisation creates false positives. Repro: `answers_match("1 2", "12")`, `answers_match("2*3", "23")` and `answers_match("1,000", "1")` all True, because `_norm` deletes inner whitespace and `*` before the numeric check and `,` becomes a decimal point. Wrong answers count as correct, so the ladder de-escalates. Fix: normalise `*` and spaces only inside equation parsing, and reject inner-space digit groups and multiple separators in `_number`. Test: `test_normalisation_does_not_create_false_positives` (3 strict xfail params).
- D-S10-09 [minor] Schema link check covers only `http`. Repro: inline `stem: "see www.evil.example"` validates. Inline text is live model output; the client renders no links today (markup renders inert, cycle 28), so impact is low. Fix: also refuse `www.` and `://`. Also note the schema cannot bound `correct_index` by `len(options)`; enforce it in the inline builder when that path is implemented. Test: `test_stem_rejects_www_and_other_link_forms` (strict xfail).

Not defects, noted for later: option letters and `unit_key` labels from the spec are unimplemented; the inline source path is not built in `build()`; Hebrew strings for the quiz remain `he: false` and count in the unverified glossary/strings total at the release gate; `3 < x` vs `x > 3` is not treated as equivalent.

## Gate items (slice scope)

| # | Result | Notes |
| --- | --- | --- |
| G1 | PASS | `make check` OK this cycle; CI not yet installed (open since cycle 24, devops) |
| G7 | PASS for the quiz component (cycle 28 evidence, frontend unchanged) | Backend adds no rendering |
| G8 | PARTIAL | Quick-quiz spec tests 1, 4, 5, 6 covered on the backend; 2, 3, 7 need wiring |
| G10 | PASS | Privacy rules checked above; event content-free, no persistence, no logs, personas only |
| G11 | PASS | Mock provider throughout, no secrets (pre-commit secret scan passed) |
| Others | N/A | Not in slice scope |

## Hygiene

Changed by QA this cycle: `app/backend/tests/test_quick_quiz_qa.py` only (xfail markers for fixed defects removed earlier by the developer, probes and 3 new strict xfails added by QA, formatted). No app code touched, nothing committed or pushed. `app/backend/.coverage` remains ignored (`.gitignore` line 6).

## Open before the next gate

1. Developer: D-S10-07 to D-S10-09 (low severity; D-S10-07 and D-S10-08 before the quiz affects real ladder state through the chat). Flip the 5 strict xfails to plain tests.
2. Learning-designer: update `ladder-config.yaml` `artifact_interaction.detail` to `[template_id, result_label]` per Amendment 3.
3. When the quiz is wired into chat and `/api`: re-gate end to end (SSE payload, DOM, teacher-view row, spec tests 2, 3, 7 over all v0.3 items, worked-example flag set only from server session state).
