# QA turn: free-try matcher slice

- Verdict: PASS. D-G44-01 closed for AC-14.4, AC-06.1 (free-try part), AC-06.4, AC-06.6.
- `make check` green: backend 820, frontend 577, QA suites 722. Browser e2e he and en: 32 of 32.
- Added `tests/evals/test_free_try_qa.py` (23 tests) and `tests/e2e/free_try_browser.mjs`. Report: `tests/reports/free-try-matcher-planner-slice.md`. TEST_PLAN.md rows updated.
- Answer-seeking never showed a full solution (15 turns he, 12 en). Privacy sweep clean. Mock-only enforced.
- Minor defects: F-1 lobby placeholder says "write the answer"; F-2 test headers cite spec v0.1; F-3 slice1 e2e stale (fixed in tests; it re-saved 3 tracked PNGs in `tests/reports/slice1-screenshots/`).
- Risk: free try never passes rung 2 on repeated answer-seeking (spec O-1, O-2). `app/frontend/dist` is stale and needs a rebuild before the demo.
