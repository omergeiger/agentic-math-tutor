# QA turn - Slice 2 gate

Result: FAIL on G6 (D-S2-01: inline non-glossary words in P02, P05, P08 scripts). Report: tests/reports/slice2-tutor-ladder-gate.md.
- Passing: ladder before rung 4, D9 check, D4, event privacy, loopback, AI disclosure; new eval (107 passed, 9 strict xfail).
- Closed: D-S1-01, 02, 04, 07. D-S1-03 reopened as D-S2-01.
- Open majors: D-S2-02 (problem_started after D4 return), D-S2-03 (P08 no check, needs learning-designer ruling), D-S2-09 (tutor ignores student text).
- Suggest adding tests/evals, terminology, privacy to make check.
