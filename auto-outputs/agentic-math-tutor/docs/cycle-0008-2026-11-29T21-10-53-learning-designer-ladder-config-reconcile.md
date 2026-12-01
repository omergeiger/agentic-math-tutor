# Learning-designer: ladder config reconcile (O8a)
- `curriculum/ladder-config.yaml` parses (PyYAML, `python3 -I`).
- `docs/pedagogy/escalation-ladder.md` sections 4 and 7: repeated numbers replaced with config key references; illustrative yaml excerpt removed (it showed inactive per-track values as if active).
- D4 and D9 events and thresholds match between config and doc; no fixes needed.
- Remaining: sections 2, 3, 5, 8 still repeat numbers (agree with config today, out of O8a scope). Config `stepping_stone.enter_when.max_guided_steps_used: 2` is coupled to `min_guided_steps` default; flag for architect/developer.
