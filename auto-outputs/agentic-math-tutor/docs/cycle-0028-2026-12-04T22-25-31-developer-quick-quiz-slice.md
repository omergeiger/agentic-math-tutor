# Developer - quick-quiz template, D-S9-01 fix (cycle 28)

- D-S9-01 fixed: picker filters grades, tracks and persona cards with no string-table entry (`hasString` helper); real render test replaces the characterisation test.
- `freeTryMockNotice` reworded ("choose an example student"), still `verified: false`.
- Quick-quiz built: `QuickQuiz.tsx`, schema and manifest, `registry.py` (gate, rung gating), `quick_quiz.py` (key hidden from client payload, answer check, event). 7 new unverified strings.
- Tests: 35 backend, 10 frontend. `make check` exit 0.
- Not wired into chat or API (no SSE artifact part, no artifact-events endpoint, no teacher row).
- Gaps: sympy-free short-answer matching, no `common_errors`/`partial`, inline source not built, no worked-example mode in rung gate, `freeInputNeedsLiveModel` still mentions a problem list.
