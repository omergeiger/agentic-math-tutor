# Learning-designer turn: ladder config v0.6

- D-S2-12 ruled: operation verbs are math vocabulary. Added 7 glossary terms (verified: false) and an optional `he_forms` field for inflected forms. Glossary now 177 terms, 0 verified.
- New `curriculum/v0.6/` (copy of v0.5 plus changes). `ladder-config.yaml` gains `transition_reasons` (`followup_fail`, `unaided_correct_step`, `full_solution_shown`), `problem_roles` (`main`, `check`, `stepping_stone`), `check_role_rules`, and student-text signal cues with 17 synthetic test vectors. `problem_closed` now carries `role`.
- `docs/pedagogy/escalation-ladder.md` v0.4 (section 6a, section 10 on student-text signals); `personas.md` v0.3; CHANGELOG v0.6 entry.
- Student-text signals: deterministic, first match wins (answer attempt, help_request, negative_reply, other). Text is discarded after classification.
- Open: no trigger id for a wrong first answer on a check after a full solution (3 to 1), proposed for v0.7. New verb terms and cue lists are unverified.
