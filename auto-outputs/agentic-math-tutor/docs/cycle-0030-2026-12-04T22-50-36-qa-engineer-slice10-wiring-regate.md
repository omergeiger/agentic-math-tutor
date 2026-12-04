# QA - slice 10 wiring re-gate (cycle 30)

- Report: `tests/reports/slice10-quick-quiz-wiring-gate.md`. `make check` OK before and after.
- Backend half PASS. G8 PARTIAL: frontend does not mount QuickQuiz, no shipped scenario carries a quiz, teacher view UI does not read `teacher_rows`, no screenshots.
- `ladder_diff.py` updated for v0.7 to v0.8 with declared allowances only; 19 negative variations; view-model test for zero rows added.
- New minor defect D-S10-10: answer route 422 body echoes student text (strict xfail pinned). Observation: failed turn leaves artifact answerable (in memory, capped 32).
- TTS clips left in place.
