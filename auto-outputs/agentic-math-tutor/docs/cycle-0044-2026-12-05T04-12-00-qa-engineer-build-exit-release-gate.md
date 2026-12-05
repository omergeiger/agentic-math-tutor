# Cycle 44 - qa-engineer - Build exit release gate

Verdict: FAIL (G1, G2). Phase stays Build. Report: projects/agentic-math-tutor/tests/reports/release-gate-2026-12-05-fad1244.md

## Evidence
- make check exit 0: backend 751 passed (97% cov), frontend 566, QA suites 692, lint/format/types/pre-commit OK.
- Slice 1 e2e re-run 34/34; slices 10-15 e2e 0 failures; geometry 7 passed.
- Privacy: DEBUG logs from 4 servers hold coded fields only; no audio, no persistence. Mock-only: live and anthropic refused. No real model call.
- G5-G9, G12 pass. G13 N/A (no RUNBOOK yet). G14 partial.
- AC traceability: 126 ACs = 95 pass, 8 manual, 7 partial, 9 gap, 7 n/a.

## Blockers
- D-G44-01 free try has no input matcher/planner (AC-14.4, 06.1, 06.4, 06.6); freeInputNeedsLiveModel unused.
- D-G44-03 no cohort switch/aggregator (AC-15.2, 15.3).
- D-G44-04 no artifact render-failure fallback (AC-20.4).
- D-G44-05 no readiness report with DS-10 status (AC-14.5).
- D-G44-02 thumbs/preference (US-07, Should; AC-07.1, 07.2) - blocking unless PM descopes.
- G1 CI not installed (human installs or waives).

## Non-blocking
OpenTelemetry directive not implemented (D-G44-10, major; privacy safe); e2e outside make check (D-G44-11, recommend make e2e); AC-23.4 equivalence gap (D-G44-06); mastery never changes skill (D-G44-07); threshold_adjusted only from P04 script; teacher view clipped 108 px at 360 px (D-G44-09); 5 demo skills lack persona script (D-G44-08); glossary 187/187 unverified, no forbidden_variants; stale v0.7 pins; P02 promises number-line but attaches none.
