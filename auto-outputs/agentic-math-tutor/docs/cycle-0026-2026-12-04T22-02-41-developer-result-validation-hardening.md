# Developer: result-word validation hardening (D-S7-01, D-S7-02)

- `normalize_result` raises a fixed "unknown result value" message (no raw word).
- New `check_results(events)`; `ScenarioBook._validate` calls it at load, so a bad word fails at startup with `ScriptError` naming only the step id.
- `agent._apply` calls `check_results` before mutating state (atomic).
- Tests: 3 added, 1 rewritten. `make check` exit 0 (backend 131, frontend 381, QA suites 235).
- Gap noted: `stepping_stone` uses `outcome`, not `result`, so it is not covered; lenient `coerce_result` adapter not built (no non-script result source yet).
