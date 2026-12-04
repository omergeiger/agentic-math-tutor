# QA - slice 10 gate (cycle 28)

Gate FAIL: `tests/reports/slice10-quick-quiz-gate.md`. `make check` OK (178 backend + 7 strict xfail, 424 frontend, 266 QA).
- D-S9-01 closed; mock notice wording fine.
- D-S10-01 major: huge exponent in short answer stalls the server (`1e9999999`, ~9 s CPU).
- D-S10-02 major: equivalent equations (`y = 1 + 2x` vs `y = 2x + 1`) marked wrong.
- D-S10-03 major: schema lacks spec `allOf` rules and http check; validator has no `allOf`.
- D-S10-04 major: event thinner than spec (architect ruled, see architect note).
- D-S10-05 minor: `repr(QuizArtifact)` exposes the key.
- D-S10-06 minor: no D4 worked-example exception on `reveal_answer`.
- `.coverage` is already gitignored.
