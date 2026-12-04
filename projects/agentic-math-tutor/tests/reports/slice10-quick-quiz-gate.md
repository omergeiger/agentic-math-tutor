# Slice 10 gate: quick-quiz template, D-S9-01 fix, mock notice (cycle 28)

Date: 2026-12-05. Scope: `frontend/src/artifacts/QuickQuiz.tsx`, `backend/src/amt/artifacts/{registry,quick_quiz}.py`, `shared/artifact-schemas/`, D-S9-01 picker fix, `freeTryMockNotice` rewording. The quiz is a component plus a server gate; it is not wired into chat or the API, so end-to-end items are out of scope.

## Verdict: FAIL (conditional on slice scope)

The component and gate behave well on the main paths (rung gating, key never in the payload, RTL isolation, no storage or logging). Five defects stand: one major robustness defect, three major spec-conformance gaps and one minor. None blocks the existing demo path, since the quiz is not reachable yet, but D-S10-01 to D-S10-04 must be fixed before the quiz is wired into the chat. D-S9-01 is closed.

## Results

| Suite | Result |
| --- | --- |
| `make check` (lint, format, types, pre-commit) | OK (after formatting QA's own new test files) |
| Backend pytest | 178 passed, 7 xfailed (strict, one per open defect parameter) |
| Frontend vitest | 424 passed (12 files); `artifacts/` coverage 97.8% stmts |
| QA suites (evals, terminology, privacy) | 266 passed |

New QA tests: `app/backend/tests/test_quick_quiz_qa.py` (13 tests: 6 pass-type, 7 strict xfail for open defects) and `app/frontend/tests/artifacts/QuickQuizQA.test.tsx` (4 tests).

## Checks

| Area | Result | Evidence |
| --- | --- | --- |
| D-S9-01 unknown grade/track | PASS | `hasString` filters options and personas; covered in `PersonaPickerQA.test.tsx` |
| `freeTryMockNotice` | PASS | he/en both say choose an example student; flag unverified |
| Schema gate | PARTIAL | Bounds, enum, const, additionalProperties, bool-as-int, markup pattern all refused. Spec `allOf` and `http` check missing (D-S10-03) |
| Rung gating | PASS with gap | `reveal_answer` refused at rungs 1-3 for MC and short-answer items; unknown mode and rung 0 refused; MC-item floor 1, free-response floor 2. D4 worked-example exception absent (D-S10-06) |
| Key never in client payload | PASS | No `correct`, `mc_id`, `why`, canonical value or curriculum choice id in `render()` for the whole bank at rungs 1-3; tokens fresh per artifact. `repr()` leaks (D-S10-05) |
| Wrong input shape | PASS | Typed answer to MC and token to short answer refused, not counted |
| RTL/LTR (hebrew-math-rtl) | PASS | `dir` rtl/ltr on figure; every math unit `dir=ltr` + `isolate`; fractions, exponents, inequalities, negatives, parentheses, final punctuation outside the isolate; Latin run isolated; logical CSS only |
| Markup injection | PASS | Stem/label HTML and hostile `\href`/`\url` render inert |
| Privacy | PASS | No storage, cookies, logging or files written; event holds no student text and only allow-listed keys. Event is thinner than the contract (D-S10-04) |
| Contract conformance | FAIL | D-S10-02, 03, 04, 06; option letters and `unit_key` labels from i18n not implemented (minor, noted) |
| Hebrew strings unverified | PASS | 7 new keys (`quizCheck`, `quizCorrect`, `quizNotQuite`, `quizAnswerLabel`, `quizAnswerHint`, `quizWorkedAnswer`, `quickQuizName`) plus `freeTryMockNotice` all `he: false` in `strings.meta.json`; they enter the unverified count for the release gate |

## Defects

- D-S10-01 [major] Short-answer compare can be stalled by one input. Repro: `answers_match("1e9999999", "1")` takes about 9 s of CPU; the 200-char limit allows `1e999999999999`, which would hang the worker. Cause: `_number` calls `Fraction()` on the raw string, which accepts exponents. Fix: reject exponent notation or bound the length of numeric strings before `Fraction`. Test: `test_huge_exponent_answer_is_cheap` (xfail).
- D-S10-02 [major] Equivalent equation forms are marked wrong. Repro: `answers_match("y = 1 + 2x", "y = 2x + 1")` returns False; spec test 4 requires True (spec says sympy canonical compare). A correct student answer counts toward `wrong_streak` and escalates the ladder. Test: `test_equivalent_equation_forms_are_accepted` (xfail).
- D-S10-03 [major] `quick-quiz.schema.json` omits the spec's `allOf` rules and the `http` check; the validator subset does not support `allOf`. Repro: `{source: "inline"}` with no stem passes; `{source: "choices", stem: "x"}` passes; stem `see http://evil.example` passes. Inline text from the live model could carry a URL. Test: `test_spec_schema_constraints` (3 xfail params).
- D-S10-04 [major] The stored `artifact_event` carries only `template_id` and `result`. `ladder-config.yaml` allow-list and the spec expect `kind` (`answer_submitted`), `attempt_n` and `mc_id` for a mapped distractor; spec result `partial` for `common_errors` is not produced. Without them the teacher-view `artifact_interaction` row (`detail: template_id, kind, result, attempt_n`) cannot render and the Diagnostic agent gets no distractor signal. The module cites Q-C as the reason; if Q-C intends content-free events only, the spec, ladder config and AC-19 must be amended instead. Decision needed from the architect. Test: `test_event_carries_kind_and_attempt` (xfail, covers kind and attempt_n only).
- D-S10-05 [minor] `QuizArtifact` is a plain dataclass, so `repr()` and any `%r` log of it prints the canonical answer and which option is correct. No code logs it today. Fix: `field(repr=False)` on `options`, `canonical`, `solution`. Test: `test_repr_does_not_expose_the_key` (xfail).
- D-S10-06 [minor] `check_mode_for_rung` allows a solution-revealing mode only at rung 4. Architecture section on insertion and D4 allow it also in worked-example mode; `build()` has no way to express that, so the template cannot serve D4 worked examples. Repro: `build(MC_ITEM, "en", 2, mode="reveal_answer")` raises `mode_not_allowed_at_rung` with no worked-example path. Add when the gateway is wired; no test written because the API for the flag does not exist yet.

Not defects, for the record: option letters (A-D or Hebrew letters) and `unit_key` labels from the spec are not yet implemented; ASCII-only choice labels work without them.

## Repo hygiene: `app/backend/.coverage`

Not tracked: `git ls-files` returns nothing for it. It is already ignored by `projects/agentic-math-tutor/app/backend/.gitignore` line 6 (`.coverage`, confirmed with `git check-ignore -v`). No change needed. Related: `__pycache__` under the new `artifacts/` package is untracked and also ignored in practice; confirm it stays out of the commit.

## Open before the next gate

Fix D-S10-01 to D-S10-04 (or architect decision on D-S10-04), then flip the matching strict xfails to plain tests. Re-run this gate when the quiz is wired into the chat and `/api` so SSE payload, DOM and teacher-view rows can be tested end to end (spec tests 2, 3 and 7 against all 27 v0.3 items).
