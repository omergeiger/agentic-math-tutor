# Developer turn - quick-quiz defect fixes (cycle 29)

Fixed D-S10-01 to D-S10-06 in `quick_quiz.py`, `registry.py` and the quick-quiz schema: bounded numeric parsing, safe equation equivalence, schema allOf and http rules, Amendment 3 event shape plus `teacher_row`, `repr=False` on keys, keyword-only `worked_example`. 7 xfails flipped. `make check` exit 0 (backend 195, frontend 424, QA 266). Not wired into chat. Unfixed: none of the six. Note: pre-commit removed a trailing blank line in ADR-0007.
