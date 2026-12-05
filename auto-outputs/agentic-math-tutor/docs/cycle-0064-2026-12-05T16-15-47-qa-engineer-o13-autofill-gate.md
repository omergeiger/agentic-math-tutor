# QA engineer: O13 demo autofill gate

- Scope: independent QA of the O13 slice (autofill, Hebrew replies, locked inputs, mistake cue, e2e).
- `make check`: pass (767 QA-suite tests, pre-commit hooks). `make e2e`: 0 of 10 failed, including the O13 browser script (P01, P05, P08 in EN and HE).
- Added `tests/privacy/test_o13_autofill_privacy.py` (3 tests, pass): the pre-filled reply and the cue never reach logs, stdout/stderr, telemetry or events; a non-scripted provider gets no autofill. Not followed by a second `make check` run.
- Verdict: PASS on criteria a-e. No blocking defects.
- Non-blocking: D-O13-1 Hebrew `demo_reply` strings are `verified: false`; D-O13-2 autofill relies on the `is_scripted` check (now tested). Hebrew was checked from data and e2e output, not screenshots.
- Report: `projects/agentic-math-tutor/tests/reports/o13-autofill-qa.md`.
