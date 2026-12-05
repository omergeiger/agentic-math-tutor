# Learning-designer turn: persona P11 (alg-8-linear-function)

- Added P11 "Tamar" (grade 8, standard track, MC-intercept-is-slope): personas.yaml, demo-subset.yaml, personas.md, mock scenario sc-P11, CHANGELOG (v0.9 draft, in place).
- Flow: prob-lf-03 (taxi fare), two wrong answers (wrong_streak, rung 1 to 2), guided solve, no rung 4, easier check question prob-lf-c1.
- test_tutor.py now derives PERSONAS from curriculum personas.yaml.
- Reported `make check` OK (backend 872, frontend 593, evals 722, pre-commit). Orchestrator re-run timed out at 2 min (tool limit), not a failure.
- Gaps: test_signals.py:100 hard-codes P01-P09; FINAL_ANSWER map in test_slice2_pedagogy_eval.py stops at P09. Strings verified: false.
