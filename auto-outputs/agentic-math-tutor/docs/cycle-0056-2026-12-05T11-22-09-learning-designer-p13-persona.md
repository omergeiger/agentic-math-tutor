# Cycle 56 - learning-designer: persona P13 (alg-8-system-linear-eq)

- Added P13 "Noam" (grade 8, standard, he, MC-solve-for-one-variable-only): personas.yaml, demo-subset.yaml (persona_gap false), personas.md, mock scenario sc-P13, CHANGELOG. Curriculum v0.9 edited in place (draft), strings verified: false.
- Slice-2 eval pin moved v0.7 -> v0.9; P10-P13 regexes now exercised and pass (159 passed).
- Mock scenario check pass, backend pytest 876 passed, privacy/ladder-diff 60 passed.
- Gaps: P11 rung 1 has more than 2 questions (checker warning); problem_bank_check.py defaults to v0.4; slice-3 and ladder_diff evals still pinned to v0.7; slice-2 docstring says "nine"; ruff format --check fails on untouched lines in the slice-2 eval file (not covered by make check).
- Orchestrator: ran `make check` at cycle start (before P13): OK, 722 evals/terminology/privacy tests, pre-commit all passed. Took about 6 min.
