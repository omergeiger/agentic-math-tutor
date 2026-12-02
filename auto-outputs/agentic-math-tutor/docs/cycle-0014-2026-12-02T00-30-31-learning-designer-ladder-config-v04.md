# Learning-designer, cycle 14: ladder-config v0.4, bank fixes, wireframe review

- Created `curriculum/v0.4/` (copy of v0.3 plus changes); v0.3 left untouched. `problem_bank_check.py` passes on v0.4 (68 items, 0 errors, 4 known partial-fit warnings).
- `curriculum/v0.4/ladder-config.yaml`: three artifact events added to the logging allow-list (coded fields only, forbidden-field list), `artifact_events`, `teacher_view_row_types`, `long_pause_rules`. Root v0.2 ladder-config removed. CHANGELOG and escalation-ladder.md (v0.3) updated.
- QA N-5 (correct choice position rotated, checked by script), N-6 (8 constant verify_sympy checks re-derive keys), N-8 (8 stepping-stone items, pools of 2+ for difficulty 2-3 items).
- Wireframe review appended to `docs/ui/wireframes.md` (accepted with changes: "4 -> 1" de-escalation row, summary contradicting path, hardcoded thresholds in reason texts, long-pause timer during error banners and voice).
- Open: PM repoint AC-11.9, section 7, AC-19.2, AC-10.5; architect update ADR-0004/0007; QA seeded shuffle test; all new items verified: false.
