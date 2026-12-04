# QA turn: Slice 7 gate (D-S6-01 re-gate)

- Verdict PASS. `make check` exit 0 incl. pre-commit; 221 QA tests green; 12 new adversarial tests added.
- D-S6-01 and D-S5-03 closed. New minor defects: D-S7-01 (unknown result word only fails at turn time, not at startup), D-S7-02 (`_apply` not atomic; exception echoes raw word).
- Recommendation: validate result words in `ScenarioBook._validate` at startup, normalize before mutating, do not echo raw word; lenient adapter (unknown -> none, coded event) once model/artifact answers supply results.
- Report: projects/agentic-math-tutor/tests/reports/slice7-d-s6-01-gate.md. Not run: G8, G9, live provider, full release gate.
