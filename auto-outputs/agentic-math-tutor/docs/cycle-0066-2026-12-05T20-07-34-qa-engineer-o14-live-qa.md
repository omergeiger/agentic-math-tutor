# Cycle 66 - qa-engineer - O14 live provider QA

Scope: verification of the O14 slice (AMT_PROVIDER=live) built in cycle 65. No real API call, key or secrets file was read.

Result: PASS, no blocking defects. `make check` exit 0 (about 11 min): backend 948, vitest 601, QA suites 769; ruff, mypy, tsc, pre-commit clean.

Verified:
- Key only in a private attribute and the `x-api-key` header; repr hides it; errors are fixed codes; logs, telemetry and spend tally carry numbers and IDs only.
- Caps ($5 per day, $22 cumulative, $1 per session) reserved before each call; at a cap no call is made and a polite notice is shown. HTTP error, timeout, malformed JSON and schema violation fall back to a friendly notice plus the planner's nudge. Corrupt tally counts as capped.
- Mock is the default; O13 autofill is off under live; SymPy decides the verdict and a contradicting model verdict is rejected; the model only words rung 1-2 nudges.
- `tests/evals/live_eval.py` is not collected by pytest or run by make; needs the key in the human's shell; RUNBOOK 5a has the commands and the DS-10 check.

Defects (non-blocking):
- D-O14-01 (major): answer-leak guard catches symbol forms only; misses "x is greater than 3", Hebrew "x גדול מ-3" and `x \gt 3`. Same function used by the eval script.
- D-O14-02: 20 s timeout is per socket operation, not a total deadline.
- D-O14-03: Makefile `AMT_PROVIDER ?= mock` keeps an inherited `live`; `:=` is safer.
- D-O14-04: `<student_message>` closing tag not escaped.
- D-O14-05: comment in `spend.py` names wrong price variables (real: `AMT_LIVE_PRICE_IN_PER_MTOK`, `AMT_LIVE_PRICE_OUT_PER_MTOK`).

Report: `projects/agentic-math-tutor/tests/reports/o14-live-qa.md`.
