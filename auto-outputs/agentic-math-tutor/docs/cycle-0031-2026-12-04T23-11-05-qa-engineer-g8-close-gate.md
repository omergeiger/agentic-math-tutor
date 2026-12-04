# QA turn: slice 10 G8 close

- Report: tests/reports/slice10-g8-close-gate.md. make check OK twice (backend 282, frontend 441, QA 308).
- Live P08 run on mock provider, he and en: 48 API checks and 44 headless-browser checks (1280x720, RTL and LTR), 0 failed. Privacy clean.
- New eval test_slice10_p08_quiz_eval.py (11 tests) plus e2e harness and 8 screenshots.
- Slice 10 gate PASS. G9 PARTIAL (panel shows artifact rows only). New minor defects D-S10-11 (teacher panel squeezes chat at 1280x720) and D-S10-12 (same misconception labeled wrong vs partial depending on input path).
