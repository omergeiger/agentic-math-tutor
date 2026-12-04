# Learning-designer: rulings D-S5-02 / D-S5-03

- New section 6b in docs/pedagogy/escalation-ladder.md (now v0.6, paired with ladder config 0.7).
- D-S5-02: the answer wins. A wrong first check answer gives 3 to 1 with `[check_wrong_first_answer]` only; co-occurring signals (e.g. long_pause) are logged as separate signal events, not in the trigger list.
- D-S5-03: one canonical outcome `correct|incorrect|partial|none`; pass/success = correct, fail/incorrect = wrong. `partial` and `none` are neither wrong nor correct and fire nothing (design decision, new).
- Developer to add one normalization function. No curriculum or glossary change.
