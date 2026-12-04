# Slice 8 gate: D-S7-01 and D-S7-02 fixes

Date 2026-12-05. Mock provider only, no network, synthetic steps and persona ids only. Applied: loop-plugin:minors-privacy, loop-plugin:escalation-ladder (result classification). Slice gate only; G2, G4-G9, G11-G14 not run. App code not modified; nothing committed or pushed.

## Verdict: PASS (D-S7-01 and D-S7-02 verified fixed; 0 new defects)

## Evidence
- `make check` run independently from `projects/agentic-math-tutor/`: **exit code 0** (captured with `$?`, twice: before and after adding QA tests), final line `check: OK`. Backend pytest 131, vitest 381, QA suites (evals, terminology, privacy) 258 passed (235 before QA additions plus 23 new), all 11 pre-commit hooks passed or skipped.
- Diff reviewed: `results.py` (content-free `ValueError`, new `check_results`), `script.py` (`ScenarioBook._validate` calls `check_results`, re-raises as `ScriptError` with `from None`), `agent.py` (`check_results(step.expect)` first line of `_apply`), two test files.

## Review
| Item | Result |
| --- | --- |
| D-S7-01: bad result word in persona script fails at startup | PASS. Dev test `test_e2` mutates a real persona expect event and gets `ScriptError`; QA confirmed the unmodified script still loads |
| D-S7-02: `_apply` atomic against unknown words | PASS. Normalization precedes any mutation; QA tests put the bad word at position 0, 1 and 2 of a multi-event step (signal plus check_question plus followup_result), state equals the snapshot each time |
| Error content-free (minors-privacy rule 6) | PASS. Message is "unknown result value" or "result must be a string"; `from None` suppresses chaining, so the word is not in `__cause__` or `__context__` either. Test asserts word absent from `str` and `args` |
| Non-string values (bool, int, float, bytes, list, dict, tuple) | PASS. Raise, never coerced; `None` or missing maps to `none` |
| Case, whitespace | PASS. `"  FAIL "`, `"Pass"`, `"\tSuccess\n"` normalize; empty, blank, `fail ure`, zero-width and full-width lookalikes, comma lists are rejected |
| Logging, storage, third parties | PASS. No new logging, no new persistence, no network; events stay allow-listed coded dicts |
| Ladder behavior unchanged | PASS. All existing slice 3 to 7 eval tests green; no full solution before rung 4 path touched |

## QA additions
- `tests/evals/test_slice8_d_s7_adversarial.py` (new, 23 cases, all pass, ruff and format clean via `make check`): atomicity by position, non-string results, case and whitespace, lookalike and empty words, missing and `None` results.

## Defects
none. Observations (not defects): `check_results` inspects only a top-level `result` key, which matches every current event shape; a future event that nests the result word would need the same call.

## Defect state
- D-S7-01: CLOSED.
- D-S7-02: CLOSED. The old non-atomic documenting test was inverted by the developer as flagged in slice 7.
- D-S2-13 (problem roles): implementation and tests exist and are green (`problem_closed.role` emitted by the engine in `agent.py`, `counted_closed_problems` excludes check role, `test_slice3_signal_engine.py` and `test_signals.py` assert roles). The slice 4 report last marked it OPEN ("not addressed"); no later report closed it. QA recommends CLOSED; it is not touched by this change, so formal closure is left to the orchestrator's confirmation.
