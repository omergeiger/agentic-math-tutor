# Learning-designer turn: persona P12 for alg-8-line-equation (D-G44-08 item 3 of 5)

- Added P12 "Gal" (grade 8, standard track, Hebrew; misconception MC-slope-is-run-over-rise). Opening problem prob-le-02; two wrong answers (wrong_streak 2), guided steps, check question prob-le-c1. Never reaches rung 4.
- Files: curriculum/v0.9 personas.yaml and demo-subset.yaml (persona_gap false), docs/pedagogy/personas.md, app/backend/data/mock_replies.yaml (sc-P12), curriculum/CHANGELOG.md.
- test_signals.py now derives PERSONA_IDS from personas.yaml; FINAL_ANSWER in test_slice2_pedagogy_eval.py extended to P10-P12 (explicit regexes; module still pins v0.7 so they are not yet exercised).
- Tests: backend suite, mock scenario checker, targeted eval tests passed. `make check` not run (exceeds 2 minutes); unconfirmed. Eval file lint/format state not compared to baseline.
- Strings verified: false. No blockers.
