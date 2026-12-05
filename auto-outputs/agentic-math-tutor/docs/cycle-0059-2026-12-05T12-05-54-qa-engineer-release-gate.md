# QA engineer: full release gate, demo build v0.9

Verdict: PASS, no blocking defects. G1 waived (human, 2026-12-05), CI deferred; local half run.

- `make check` exit 0: 877 backend tests (97% coverage), 593 frontend, 767 QA-suite; lint, format, mypy, tsc, pre-commit pass.
- G2-G12, G14 PASS (G4 caveat: P01 and P06 are on different skills). G13 smoke only (`make demo` served, session created); full from-scratch `make setup` + Wi-Fi-off pass not done.
- Privacy (G10) and safety (G11) clean: no content in logs, no audio, no persistence, loopback only.
- Major non-blocking: AC-14.5 (no test or standalone readiness report), AC-06.3 (mastery not driving skill moves), D-G44-10 (no OpenTelemetry), D-G44-11 (no `make e2e`; 9 e2e scripts run by hand, 0 failures).
- Minor: D-G44-09 (teacher view clipped at 360 px), D-G44-03-B, P02 number-line mismatch, `problem_started` lacks role, free-try F-1/F-2, stale TEST_PLAN rows.
- Report: `projects/agentic-math-tutor/tests/reports/release-gate-2026-12-05-demo-build-v0.9.md`
