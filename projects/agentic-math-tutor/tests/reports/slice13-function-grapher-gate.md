# Slice 13 gate: function-grapher template, Tier 1 (cycle 36)

Date: 2026-12-05. Skills applied: `loop-plugin:artifact-template-spec`, `hebrew-math-rtl`, `minors-privacy`, `escalation-ladder`, `qa-release-gate` (slice scope). Mock provider only, no real model calls, synthetic persona P05 only. No app source, steering or framework file edited; nothing committed or pushed.

## Verdict: PASS for slice 13 (no blocking or major defect). One minor product defect open (D-S13-01), pinned by a strict xfail.

## Gate items (slice scope)

| # | Result | Evidence (this run) |
| --- | --- | --- |
| G1 `make check` | PASS | `check: OK`. Backend unit/integration pytest 507 passed; vitest 496 passed (16 files, coverage 93.05% stmts); QA suites (evals, terminology, privacy) 527 passed, 1 xfailed (D-S13-01); ruff, ruff-format, mypy, prettier, eslint, secret scan and the other pre-commit hooks pass. Run twice, identical counts. CI still not installed (carried, devops). |
| G3 ladder | PASS | `test_slice13_function_grapher_qa.py` sections 3 and 5: show_solution refused at rungs 1-3 (`mode_not_allowed_at_rung`, `artifact_failed` event), accepted at rung 4 and in worked example; no forbidden key, canonical equation, pair or point-set in any payload for all 9 items at rungs 1-3 (also checked in the DOM by the browser script); wrong_streak: incorrect +1, partial 0, correct resets; interaction and reset neutral; long_pause registers again after partial, incorrect, correct, interaction, reset. |
| G5 curriculum as data | PASS | Items built from `curriculum/v0.9` problem bank (9 items validate and build). |
| G6 glossary | PASS | `test_slice13` section 7: 22 `gr.*` keys in he and en, `{term:}` placeholders resolve in the glossary, no hard-typed Hebrew math term, teacher name = glossary term "coordinate plane". Unverified terms in `curriculum/v0.9/glossary.yaml`: 182 of 182 (informational, unchanged status: none verified by a Hebrew teacher yet). `gr.*` strings are `verified: false`. |
| G7 rendering | PASS | Real Chromium, he (RTL) and en (LTR), 1280x720 and 360x740, 9 scenarios each: canvas LTR in both, ticks increase to the right, y axis on the left, true minus (U+2212), no Hebrew in SVG text, KaTeX LTR, no overflow or overlapping labels, thinned grid for `prob-lf-03`. Screenshots (42) in `tests/reports/slice13-screenshots/`. |
| G8 artifact spec tests | PASS | Spec "Tests" list items 1-11 mapped in TEST_PLAN.md "Slice 13"; 161 passed, 1 xfailed in the slice 13 QA file alone (plus dev suite `app/backend/tests/test_function_grapher.py`). Grading table and seeded sweeps against an independent oracle pass. |
| G9 teacher view | PASS | `test_teacher_rows_and_view_show_labels_but_no_values`: rows carry labels only (coordinate plane, attempts, outcome), no values. |
| G10 privacy | PASS | Events hold ids, enums, counts only; logs carry no coordinates, equations, ids or Hebrew (`test_logs_carry_no_coordinates_equations_ids_or_hebrew`). Browser run with a DEBUG root logger: 163 log lines, 0 hits for the sentinel name/phone string; no localStorage, sessionStorage, cookies or IndexedDB; all POSTs same origin; console clean; no message content in telemetry. |
| G11 mock, no secrets | PASS | App ran with `AMT_PROVIDER=mock`, no keys; secret scan hook passes. |

## Browser e2e (`tests/e2e/slice13_function_grapher_browser.mjs`, port 8763 via `slice13_function_grapher_server.py`)

780 PASS, 4 FAIL, exit code 4. All four failures are the same check, D-S13-01, in the four prob-le-02 runs (he and en, 1280 and 360 px): "after Reset on a solved artifact, Check does not end in a retry banner" (banner=1). Every other check passes (keyboard, nudge pad, pointer drag, neutral feedback, reset, read modes, show_solution at rung 4, privacy).

## Defects

- D-S13-01 [minor, developer] OPEN: Reset on a solved (locked) function-grapher is accepted and recorded, and the client then re-enables Check. Repro: free session, inject `prob-le-02`, POST a correct answer (`handles [[2,5],[4,11]]` gives `{"result":"correct"}`), POST `kind: "reset"`: the server answers 200 and appends a `reset` row after `answer_submitted`; in the browser, click Reset after a correct answer and then Check: a retry banner appears on a solved artifact. Expected: reset refused (422) or `{"result":"none"}` with no event row on a locked artifact, Check stays disabled. Pinned by strict xfail `test_reset_after_correct_is_not_accepted_on_a_locked_artifact` (remove the marker when fixed) and by the 4 browser FAILs.
- D-S13-02 [minor, coverage gap, QA] The D9 check-question-after-success flow is not asserted for an artifact answered correctly (slice 12 and 13 suites cover signals and locking only; no persona script attaches a grapher). Not a product defect found; recorded so the slice-14 or script-wiring cycle adds the test.
- D-S13-03 [observation, learning-designer] Pinned by `test_d_s13_03_prob_lf_03_marker_starts_at_x_0_where_the_intercept_is_read_out`: the start marker for `prob-lf-03` is (0, 12), the canonical intercept of y = 3x + 12. Spec-conformant, so not a defect, but at rung 1-3 the start position shows the intercept that the student is asked to read. Design decision needed.

## D-S12-01..04 status

- D-S12-01 CLOSED (verified): `routes.answer_artifact` calls `end_pause` on every submitted answer including partial; no xfail remains for it, and the slice 13 suite repeats the sequence for partial, incorrect, correct, interaction and reset.
- D-S12-02 CLOSED (number-line handle above tick row; checked in slice 12 browser script at cycle 36).
- D-S12-03 CLOSED (v0.9 bank header). Cosmetic carry: the other seven v0.9 bank files still open with "Problem bank v0.4".
- D-S12-04 CLOSED (`slice1_chat_e2e.mjs` updated).
- xfail count left in the repo: 1 (D-S13-01 only).

## Carried items

- Escape-reverts-uncommitted-move not testable in Playwright (arrow moves commit on key release).
- `explore` mode: valid in schema, deliberately not built.
- No persona script attaches a function-grapher yet, so the browser run substitutes P05's first artifact through the app's own builder and SSE path (QA launcher only); G3 persona-level ladder eval for the grapher needs script wiring.
- Real-model run not approved; no real model calls made.
- All glossary terms unverified (182/182), including the new `gr.*` and coordinate-plane entries.
- CI not installed (devops).
- Not re-run this cycle: `slice10`, `slice11`, `slice12` browser scripts (unchanged by this slice; covered by `make check` backend and frontend suites).

## Recommendation

Advance slice 13. Developer to fix D-S13-01 (small: refuse reset when locked, disable Reset client-side after correct) and remove the xfail marker; learning-designer to rule on D-S13-03.
