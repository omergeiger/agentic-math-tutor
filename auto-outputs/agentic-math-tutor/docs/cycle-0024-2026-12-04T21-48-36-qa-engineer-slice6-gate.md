# QA: Slice 6 gate (FAIL on D-S6-01)

- Report: tests/reports/slice6-d-s5-01-gate.md; new tests/evals/test_slice6_rulings_6b.py (17 cases, 15 pass).
- D-S5-01 verified fixed; D-S5-02 closed; D-S5-03 partly closed (no single normalization function yet).
- D-S6-01 (minor, latent): a `partial`/`none` check outcome clears `after_solution`, so a following incorrect answer logs `[unaided_correct_step]` instead of `[check_wrong_first_answer]`. Not reachable with the mock. Two tests deliberately left red.
- `make check` red only on those 2; precommit hooks pass.
