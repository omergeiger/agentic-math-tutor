# Learning-designer: ladder config extraction (cycle 3)

- Wrote `curriculum/ladder-config.yaml`: rungs, frustration signals, thresholds, D9 stepping stone and required check-after-success, D4 mode with return after 2 consecutive follow-up failures, 13 content-free log events.
- Added a source-of-truth note in `docs/pedagogy/escalation-ladder.md` section 7.
- Tracks (basic, standard, advanced) all inherit one default until OQ-12 is answered; proposed overrides are kept inactive.
- Not done: no grade-7 roots skill (OQ-13 not approved), no skill map bump, no CHANGELOG entry.
- Gaps: YAML not parsed or validated; Hebrew `negative_reply` list is `verified: false`; ladder doc sections 4 and 7 still repeat some numbers.
