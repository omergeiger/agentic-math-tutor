# Developer turn - D-G44-06 and D-G44-07 pieces

- Answer checker (`artifacts/quick_quiz.py`): inequalities equivalent when lhs-rhs differ by a nonzero constant factor; negative factor flips the relation. `3 < x` matches `x > 3`. 25 new tests (equivalence and negative cases).
- Worked-example restart: `restart_after_return` rule (one restart, only after a later solved main problem), `threshold_adjusted` now derived from state and ladder-config (new `tutor/thresholds.py`, state fields thresholds, returned_at, restart_used).
- `make check` exit 0: backend 872, frontend 593, QA suites 722 passed.
- Spec gaps: no doc for a refused restatement (treated as ordinary ladder turn); AC-06.3 mastery-driven skill move still absent; TEST_PLAN rows AC-07.7, AC-23.4 not yet refreshed.
