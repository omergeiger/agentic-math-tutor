# QA engineer - telemetry slice verification

- `make check`: PASS (767 tests, 0 failures, about 6m40s).
- `test_telemetry.py`: 11 passed (allow-list, exporter-stage filter, content capture off, no exception text).
- `make e2e`: PASS (0 of 9 scripts failed).
- Live file-exporter run (persona P05, mock, marker string, fake PII): no content or raw session id in `.otel/spans.jsonl` or `metrics.jsonl`; only allow-listed attributes. `otlp` exporter refused with ConfigError; `.otel/` gitignored.
- Defect TEL-1 (minor): exported spans carry millisecond wall-clock start/end times; suggest rounding or dropping (duration_ms exists). Not blocking (local, off by default, per-process pseudonym).
- Q-TEL-1: is on-disk pseudonymous per-session telemetry acceptable for real classes? Decide before real-student use.
- Skipped: live console exporter run, CI status check.
- Report written: `projects/agentic-math-tutor/tests/reports/telemetry-qa.md`.
