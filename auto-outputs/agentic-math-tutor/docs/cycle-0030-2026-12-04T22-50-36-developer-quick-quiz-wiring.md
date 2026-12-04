# Developer - quick-quiz wiring (cycle 30)

- Fixed D-S10-07 (Unicode minus), D-S10-08 (normalisation false positives), D-S10-09 (schema link check, correct_index bound). 5 xfails flipped.
- Curriculum pin moved to v0.8; frontend terms regenerated (177 terms).
- Backend wiring: `artifact` and `artifact_failed` SSE parts, `POST /api/sessions/{sid}/artifacts/{aid}/answer` (returns correct or incorrect only), `GET events` returns `teacher_rows` (optional `?lang`). `interaction` and `step_completed` give no row. 8-row cap per problem. Worked-example flag is server-side only.
- `make check` exit 0: backend 279, frontend 424, QA suites 266 passed.
- Gaps: frontend does not mount QuickQuiz; no shipped mock scenario has a quiz message; overflow row shape unspecified; teacher display names in `teacher_strings.yaml` (unverified Hebrew).
