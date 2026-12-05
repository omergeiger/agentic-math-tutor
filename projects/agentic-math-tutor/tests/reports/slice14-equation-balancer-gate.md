# Slice 14 gate: equation-balancer template, Tier 2 (cycle 39)

Date: 2026-12-05. Skills applied: `loop-plugin:artifact-template-spec`, `hebrew-math-rtl`, `minors-privacy`, `escalation-ladder`, `qa-release-gate` (slice scope). Mock provider only, no real model calls, synthetic persona P05 and sentinel strings only. No app source, steering or framework file edited; nothing committed or pushed. The only files added are QA files (listed at the end) and the `app/frontend/dist` rebuild (git-ignored) used by the browser run.

## Verdict: PASS for slice 14 (no blocking defect). One major and two minor product defects open: D-S14-01 (pinned by a strict xfail), D-S14-02 (6 browser FAILs), D-S14-03.

## Carried defects from the slice 13 gate

- D-S13-01 CLOSED (verified this run): `FunctionGrapherArtifact.reset` raises `params_invalid` once locked; HTTP 422, no event row. The strict xfail is gone; `test_d_s13_01_closed_...` (QA) and the dev test both pass; the client disables Reset after a correct answer (vitest `disables Reset once the artifact is solved`). The balancer has the same rule (`test_correct_answer_locks_and_blocks_reset`, QA `answer_row_grading_swap_and_partial_and_lock`). Repo-wide `@pytest.mark.xfail` count: 0 before this gate; 1 now, the new D-S14-01 pin.
- D-S13-02 CLOSED for the grapher (`app/backend/tests/test_function_grapher_wiring.py`, dev, passes) and extended to the balancer here: `test_d9_a_correct_balancer_answer_is_followed_by_the_check_question` (P02 script copy with a balancer on its rung-2 message: correct final answer, then acknowledge, divider, one `check_question`, `check_pending`, rung back to 1 after the check). Caveat carried from slice 13: in persona sessions the check question is script data; the test proves the balancer answer path leaves the script's D9 flow intact and adds no signal, not that the engine decides it.
- D-S13-03 CLOSED (start marker `(1, 15)` for `prob-lf-03`, pinned by a passing QA test).

## Gate items (slice scope)

| # | Result | Evidence (this run) |
| --- | --- | --- |
| G1 `make check` | PASS | `check: OK`, run twice. Backend unit/integration 631 passed; vitest 525 passed (18 files); QA suites (evals, terminology, privacy) 641 passed, 1 xfailed (D-S14-01); ruff, ruff-format, mypy, prettier, eslint, secret scan and the other hooks pass. CI still not installed (carried, devops). |
| G3 ladder | PASS | QA sections 3, 5, 9. No solution values in any payload at rungs 2 and 3 for all 3 items (key and canonical-string leak guard, trips on a forged payload; DOM and SSE in the browser run). `show_solution` refused at rungs 1-3 (`mode_not_allowed_at_rung`, `artifact_failed` event), accepted at rung 4 and in worked-example server state; the script validator also refuses a `show_solution` attached before rung 4. The worked-example flag is not a request field. `apply_steps` refused at rung 1, survives de-escalation. wrong_streak: incorrect answer +1, partial answer 0, rejected one-sided step 0, partial step 0, correct step or answer resets, interaction and reset neutral; long_pause registers again after every committed event (correct, partial, rejected step, answer, interaction, reset); a malformed step (422) is not an attempt and leaves the pause as it was; scripted persona sessions add no signal from artifact events. |
| G4 | N/A | No persona attaches the balancer (spec section 1); no level or track adaptation to observe in this slice. |
| G5 curriculum as data | PASS | Items come from the v0.9 bank, equations from `artifact.params`; exactly 3 bank items attach the template; demo-subset coverage `equation-balancer: [alg-8-system-linear-eq]`; skill-map no longer lists it for zero-product, quadratic and fractional equations. |
| G6 glossary | PASS | 30 `eb.*` keys in he and en, all `verified: false`; every `{term:}` resolves in the glossary and the generated table; no hard-typed Hebrew math term; no digits or "!" in any `eb.*` string; feedback strings equal the spec and the other templates; teacher name for Hebrew is the glossary term `equation`. Unverified glossary terms: 185 of 185 in v0.9 (informational; the 3 new terms `both-sides`, `adding-equations`, `subtracting-equations` are unverified and flagged in their notes). |
| G7 rendering | PASS with defect D-S14-02 | Real Chromium, he (RTL) and en (LTR), 1280x720 and 360x740, 5 scenarios each. Equation lines are LTR, Latin only, KaTeX LTR, no page overflow, parentheses and minus in order after substitute, operand field and balance picture LTR, controls at least 40 px, one-sided tilt and keyboard flow work. Failing: equal signs of the given lines are not aligned (D-S14-02). Screenshots in `tests/reports/slice14-screenshots/`. |
| G8 artifact spec tests | PASS | Spec "Tests" 1-13 mapped in TEST_PLAN.md "Slice 14". QA file: 113 passed, 1 xfailed; dev suite `test_equation_balancer.py` passes. |
| G9 teacher view | PASS | Rows carry the template name (en "Equation balancer", he glossary term) and result labels only; no equations or values; session summary and teacher view contain no artifact id or value. |
| G10 privacy | PASS | Events hold `template_id, kind, result, attempt_n, step_index, mc_id` only (operands, op names, values, equations absent; checked with sentinel values 37, 9876, 5432). DEBUG root logger: QA log scan (logs, `LogRecord.__dict__`) finds no equation, operand, value, session or artifact id, MC id, Hebrew or sentinel text; browser server log (323 lines) has 0 hits for the sentinel name and phone number, equations and values. No storage, cookies or IndexedDB; all POSTs same origin; step bodies are exactly `{kind, step{op,operand,target,eq,eq2}}`, answer bodies `{kind, values}`, never a line or current-equation field; console clean. Session end drops the record and step list. `repr` of the record hides solution and steps. |
| G11 mock, no secrets | PASS | App ran with `AMT_PROVIDER=mock`, no keys; secret scan hook passes. |

## Wiring and demo skills

- Turn flow: `routes._artifact_part` builds the balancer, refuses `apply_steps` at rung 1 and `show_solution` below rung 4 with `artifact_failed` and a text fallback, registers the artifact, streams it; the answer endpoint has the step and value-row branches (`routes._balancer_answer`) and `TutorChat` renders it. Verified by `test_artifact_part_builds_a_balancer_...`, the P02 D9 test and the browser run.
- Demo skills: only `alg-8-system-linear-eq` (3 items: `prob-sy-02` substitution, `-03` and `-04` elimination). No persona script reaches it, so the balancer is not demonstrable by a named persona script yet (spec section 1 says so; learning-designer to add a scripted step if the demo needs it). The browser run substitutes P05's first artifact through the app's own builder.
- D4 worked example: P05's rung-4 step with a `show_solution` balancer shows the worked sequence and then the check question; no `solution` key in any earlier artifact. The sequence is correct for `prob-sy-03` and `prob-sy-04` but incomplete for `prob-sy-02` (D-S14-01).

## Defects

- D-S14-01 [major, developer] OPEN: the rung-4 worked sequence for `prob-sy-02` ends at `y = 2(3) - 1` and never states `y = 5`. Repro: `eb.build(CUR.item("prob-sy-02"), "en", 4, mode="show_solution")`; last step line text is `y = 2(3) - 1` (also visible in the browser at he and en). The student sees x = 3 but never the evaluated y, so the worked example is not a full solution (D4 expects the completed solution). Cause: `_isolate` returns when the line is already "isolated" for sympy (`y = 2(3) - 1` evaluates to a number) without adding a `simplify` step; the dev test only checks the left side and the server value. Suggested fix: in `_isolate` check that the displayed text equals the collected form before returning, otherwise append `simplify`. Pinned by strict xfail `test_worked_sequence_states_every_value_as_an_isolated_number[prob-sy-02]` (remove the marker when fixed; `prob-sy-03` and `-04` pass). Not blocking: no demo script reaches rung 4 on this item.
- D-S14-02 [minor, developer] OPEN: equal signs are not aligned across the equation lines (spec "Student interactions" and Tests item 5). Repro: open `prob-sy-02`: x of `=` is 279 and 315 px at en 1280 (`y = 2x - 1` vs `x + y = 8`); in Hebrew the block is right-aligned so even `prob-sy-03` differs by 10 px (976 vs 986). Browser script: 6 FAILs, all this check (he and en, 1280 and 360, items `prob-sy-02`, and `prob-sy-03` in he). Suggested fix: lay each line out as left side, `=`, right side in a grid or table (`dir="ltr"`) so the `=` column aligns.
- D-S14-03 [minor, developer] OPEN, two small items. (a) After the 60-event cap a step returns `{"result": "none"}` without `applied`; the client reads that as a rejected step and tilts the balance with the "not equal" text (repro: 60 interactions then one step; `test_observation_d_s14_02_over_cap_step_reply_has_no_applied_flag` pins the reply; the client reaction is by code reading of `EquationBalancer.apply`, not run in the browser). Fix: treat `result: "none"` as no change on the client. (b) The two line selectors of a two-line operation share one accessible name (`eb.group.line`), so a screen reader cannot tell the first from the second; the worked lines also read "Step 1: adding the equations" next to "Divide by 8" (mixed gerund and imperative in `eb.op.*`, wording for the teacher review).
- D-S14-04 [observation, learning-designer or product] After `max_steps` the artifact locks completely: the answer row and Reset are refused (422), so a student who spends all 8 steps cannot submit the final values in the artifact (the cap text sends them to the chat). Spec text says "locks and emits no more steps"; whether the answer row should stay open is not stated. Pinned by `test_observation_d_s14_01_after_the_cap_the_answer_row_and_reset_are_refused`. `prob-sy-04` needs 7 steps in its shortest worked path, so the margin under the default cap of 8 is one step.
- D-S14-05 [observation, learning-designer] The Hebrew teacher name of the template is the glossary term `equation` ("משוואה"), shared with the name of the English "Equation balancer" only in meaning; teachers see the same label for any equation-related artifact. Matches the spec table; review item with the other unverified strings.

## Items for the developer

1. D-S14-01 (fix `_isolate`, remove the xfail marker).
2. D-S14-02 (equal sign alignment), then re-run `tests/e2e/slice14_equation_balancer_browser.mjs`; it should exit 0.
3. D-S14-03 (a) and (b).

## Items for other roles

- Learning-designer: D-S14-04 (cap and answer row), D-S14-05, `eb.*` wording review, a persona script step that attaches the balancer if it must be demonstrable (open item 1 and 3 of the spec carried).
- Devops: CI still not installed.

## Browser e2e (`tests/e2e/slice14_equation_balancer_browser.mjs`, port 8764 via `slice14_equation_balancer_server.py`)

238 PASS, 6 FAIL, exit code 6; all FAILs are D-S14-02. Everything else passes in he and en at 1280 and 360 px, including keyboard-only add-the-equations then final answer, partial then correct answer row, locked controls after correct, reset, substitute line order, cap lock, worked solution LTR without controls, no value in DOM or SSE before rung 4, storage, same origin, body shape and console.

## Carried items

- No persona script attaches a balancer; QA launcher substitutes P05's first artifact (QA only).
- `one_variable` has no bank item (spec open item 3); covered by fixtures only.
- Real-model run not approved; no real model calls made.
- All glossary terms unverified (185/185); all `eb.*` strings `verified: false`.
- CI not installed (devops).
- Not re-run this cycle: slice 10 to 13 browser scripts (backend and frontend suites cover them in `make check`).

## Files added by QA this cycle

- `tests/evals/test_slice14_equation_balancer_qa.py` (113 passed, 1 xfailed)
- `tests/e2e/slice14_equation_balancer_server.py`, `tests/e2e/slice14_equation_balancer_browser.mjs`
- `tests/reports/slice14-screenshots/` (17 images), this report
- `tests/TEST_PLAN.md` ("Slice 14" section)

## Recommendation

Advance slice 14 (no blocking defect). Developer to fix D-S14-01 (major) and D-S14-02 in the next cycle; learning-designer to rule on D-S14-04.
