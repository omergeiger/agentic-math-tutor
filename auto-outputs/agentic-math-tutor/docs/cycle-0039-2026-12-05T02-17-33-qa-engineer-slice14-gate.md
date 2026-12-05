# QA engineer - slice 14 (equation-balancer) gate

Orchestrator synthesis of the qa-engineer report.

- Slice 14 was already implemented in the tree with no gate report. QA gated it: PASS (`tests/reports/slice14-equation-balancer-gate.md`).
- `make check` OK (backend 631, frontend 525, QA suites 641 + 1 strict xfail). Browser e2e: 238 PASS, 6 FAIL, all D-S14-02.
- D-S13-01, D-S13-02 and D-S13-03 are closed.
- No solution values in payloads at rungs 2-3; `show_solution` refused below rung 4; privacy log scan clean; D9 check after success and D4 behaviour verified.
- Open defects: D-S14-01 (major, prob-sy-02 rung-4 worked sequence lacks the final `y = 5`; strict xfail), D-S14-02 (minor, equals signs not aligned), D-S14-03 (minor, no `applied` flag after the 60-event cap; label wording). Observations: D-S14-04 (answer row and Reset refused after max_steps; learning-designer to rule), D-S14-05 (Hebrew teacher name for the template is just "equation").
- Cleanup note: QA rebuilt `app/frontend/dist` (git-ignored). No real model calls. No commits or pushes.
