# Cycle 60 - devops-engineer: runbook verification and make e2e

- Added `make e2e` (Makefile + `tests/scripts/run_e2e.sh`): fresh mock-provider server on 127.0.0.1 per script, 9 of 9 e2e scripts passed (2m26s). `make check` unchanged.
- `make demo` verified: listener on 127.0.0.1 only, `/` and `/api/personas` answer; AMT_HOST=0.0.0.0 and AMT_PROVIDER=live refused with the runbook's quoted messages; AMT_PORT works.
- `deploy/RUNBOOK.md` corrected: verification table (section 13), [HUMAN STEP] tags (Wi-Fi off, mirroring, zoom, backup screenshots), Chromium prerequisite, make e2e section, health-check curl, badge text "Scripted demo mode", fallback wording.
- Unverified: clean `npm ci`, Wi-Fi-off run, physical projector at 1280x720, DS-10 (needs live model), CI workflow (not installed).
- Throw-away env deleted. No blockers.
