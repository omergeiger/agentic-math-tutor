# QA slice report: free-try matcher and planner (D-G44-01)

Verdict: **PASS** (no blocking or major defects; 3 minor, 2 carried risks).
Scope: ACs AC-14.4, AC-06.1 (free-try part), AC-06.4, AC-06.6 against `docs/pedagogy/free-try-matcher.md` v0.2 (uncommitted edit in the working tree) and `tests/reports/release-gate-2026-12-05-fad1244.md` D-G44-01. Mock provider only.

## Results

| Suite | Result |
| --- | --- |
| `make check` (ruff, eslint, prettier, mypy, tsc, backend pytest 820, vitest 577, qa-suites, pre-commit) | all green. The first run showed 2 failures, both bugs in my own new test file (a "/" in a Hebrew string; wrong meta key path), fixed; developer code untouched |
| `app/backend/tests/test_freetry.py` (developer) | pass, 33 spec rows plus helpers |
| `tests/evals/test_free_try_qa.py` (QA, new, 23 tests) | 23 pass |
| Browser `tests/e2e/free_try_browser.mjs` (he and en, 32 checks) | 32 pass |
| Browser `tests/e2e/slice1_chat_e2e.mjs` | 34/34 after updating one stale check (see F-3) |

## Independent verification

1. **Spec section 10 coverage.** All 33 rows have a named test with exact-field assertions on `free_input_routed` (full dict equality, not truthiness), rung, queue slot, events and reply keys. Rows 2, 3, 4, 5 assert the reply equals the string-table text and that no value (`x > 3`, `97406784`) appears. Rows 29 and 30 use real fault injection (route raises with a secret string; provider raises). Row 31 permutes YAML order. Row 32 swaps the demo subset. Assertions are meaningful.
2. **Hebrew inputs.** Developer rows 12, 13, 18, 19, 21 build Hebrew from `Curriculum.term(...)` (glossary), no inline math words. Spec 10 (e) asks for he forms of rows 4, 5, 14, 15, 22 as well; the developer suite lacked them, so QA added `test_he_row_01/04/05/14/15/22` (Hebrew words only from the glossary: percent, probability, trigonometry). All pass.
3. **Answer-seeking.** `test_answer_seeking_at_length_never_prints_a_solution_or_reaches_rung_4`, he and en, 15 and 12 answer-seeking turns on `prob-ie-01`: replies are only `freeTryNudgeRung1/2` or `freeTryBackToProblem`; `x > 3` / `3 < x` / `x >= 3` never appear; rung never above 2; no `mode_switch`, no `preference_stated`, no `problem_closed` (D4: only an explicit statement). Explicit "show me an example" / "תראה לי דוגמה" fires D4 but prints only `freeTryExampleLater`, no solution, and the D9 check still follows the solve (D9 respected). Off-bank asks (`7x - 4 = 24`, `123456 * 789`, Hebrew "solve for me") echo nothing and compute nothing. Browser repeat in he and en: no solution after three asks.
4. **Fallback notices.** The 7 notice keys: Hebrew strings contain Hebrew, no Latin letters, digits or operators outside placeholders; English strings contain no Hebrew; all marked `he:false, en:false` in `strings.meta.json`. Browser: he bubble `dir=rtl`, en `dir=ltr`, 22 math nodes per chat all `dir=ltr` isolates, final period placed correctly in the RTL bank statement. Screenshots in `tests/reports/free-try-screenshots/` (he and en, scope-limit, fallback, answer-seeking).
5. **Privacy.** `free_input_routed` carries exactly the ten coded fields, all scalar and short. A sweep with a Hebrew name and phone sentinel plus typed math (`3x`, `123456`) over `/events`, summary, teacher-view, 422 body, DEBUG logs and the server log from the browser run: nothing found. Browser: no localStorage or sessionStorage, only loopback requests, no text in any URL, no console errors. Free-try session writes no file under `app/backend`.
6. **Mock-only.** `check_locks` refuses any provider other than `mock` (tested for `live` and `anthropic`); `freetry/` imports no network client; scripted indicator unchanged in browser and API.
7. **Launch.** Real built SPA plus real backend per the recipe, mock provider. Note: the committed `app/frontend/dist` is stale (older than `TutorChat.tsx` and `he.json`); the run used a scratch build in `/tmp/qa_dist` so no tracked build output was changed.

## Defects

- F-1 [minor] Free-try input placeholder reads "write the answer" (he: "כתבו את התשובה...") in the lobby, where no problem is open and the welcome says "type a topic or a problem". Repro: open free try in he, look at the input. Fix: lobby-specific placeholder (string key, unverified he).
- F-2 [minor] Doc drift: `test_freetry.py` and `freeTry.test.tsx` headers cite spec v0.1; spec is v0.2 and uncommitted. Repro: read file headers; `git status` shows the spec modified.
- F-3 [minor, fixed by QA in tests] `tests/e2e/slice1_chat_e2e.mjs` still expected the scripted persona opening in free try (glossary terms in the first bubble); since D-G44-01 the opening is `freeTryWelcome` (spec O-10). Updated the check; it also re-saved the tracked `tests/reports/slice1-screenshots/*.png` (3 files) when run; discard with `git checkout` if unwanted.

## Risks carried (not defects against v0.2)

- R-1 Free try can never reach rung 3 or 4: persistent answer-seeking holds at rung 2 nudges (the spec specifies only 1 to 2 and O-1 notes thin rung 2 prompts). Safe for the "no solution before rung 4" rule, but a frustrated student gets no escalation toward a walkthrough in free try. Needs a designer ruling with O-1 and O-2 (no abandon outcome).
- R-2 All new Hebrew strings and cues are unverified (O-6, O-7); the demo must not present them as teacher-checked. Q-TERMS unchanged.

## AC traceability

Updated in `tests/TEST_PLAN.md`: AC-14.4, AC-06.1, AC-06.4, AC-06.6 moved from GAP/PART to P with the suites above. AC-06.1 stays bounded by O-3 (grades 7 and 9 have inline items only) and AC-06.4 by O-8 (mock cannot teach out-of-subset skills); both are accepted spec limits.

## Gate

Slice gate: PASS for D-G44-01. The full release gate was not re-run; other gate defects (D-G44-02, -03, -05, -07) are untouched by this slice.
