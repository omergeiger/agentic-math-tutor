# Telemetry slice QA (OpenTelemetry, local exporters only)

Scope: `app/backend/src/amt/telemetry/core.py`, `app/backend/tests/test_telemetry.py`. Checked against `minors-privacy` and the relevant `qa-release-gate` items (G1, G10, G11).
Result: PASS (no blocking defects; 1 minor note and 1 open question below).

| # | Item | Result | Evidence (this run) |
| --- | --- | --- | --- |
| 1 | `make check` (lint, format, typecheck, tests, qa-suites, precommit) | PASS | "check: OK". Backend/frontend unit and integration suites green; qa-suites (evals, terminology, privacy) 767 passed, 0 failed. ~6m40s. |
| 2a | Allow-list tests (`test_allow_list_drops_disallowed_attributes`, `test_span_and_metric_drop_disallowed_attributes`, `test_exporter_stage_filters_even_if_attributes_were_set_directly`) | PASS | `test_telemetry.py`: 11 passed, 0 failed. |
| 2b | Content-capture-off (`test_content_capture_stays_off`; `Telemetry` forces `OTEL_INSTRUMENTATION_GENAI_CAPTURE_MESSAGE_CONTENT=false`), no exception text, pseudonymised session | PASS | Same run. |
| 3 | `make e2e` | PASS | "e2e: 0 of 9 scripts failed", 2m26s. G11 mock provider, no secrets. |
| 4a | Live file-exporter session, marker grep | PASS | `AMT_OTEL_EXPORTER=file`, persona P05, 12 turns carrying `QAMARKER-9913`, a fake name, e-mail, phone and Hebrew text. `app/backend/.otel/spans.jsonl` (22 lines) and `metrics.jsonl` (442 lines): 0 matches for the marker, name, e-mail, phone digits, the Hebrew text and the raw session id. Span attribute keys seen: `amt.cost_usd, amt.duration_ms, amt.lang, amt.session, amt.tokens, amt.trigger`, all in the allow-list. `events` and `links` empty. |
| 4b | Network exporters refused | PASS | `AMT_OTEL_EXPORTER=otlp` raises `ConfigError: ... no network exporter in the demo build`; `test_config_refuses_network_exporter` passes. Only none, console and file are accepted. |
| 4c | `.otel/` gitignored | PASS | `git check-ignore -v` -> `app/backend/.gitignore:7:.otel/`; `git status` clean after the run. The generated `.otel/` was deleted afterwards. |
| G10 | minors-privacy checklist for this slice (logs and storage carry no content or PII; third parties none; config default off) | PASS | Default exporter is `none` (no-op, `test_default_is_off_and_noop`); session id never exported (per-process salted SHA-256 pseudonym, `test_pseudonym_is_not_the_session_id`). |

## Defects
- TEL-1 [minor] Span `start_time` / `end_time` are exported with millisecond-resolution wall-clock timestamps, and the 12-char session pseudonym is stable within a process. Rule 1 forbids "exact timestamps tied to a person". The pseudonym is not linkable to a person and the output is local-only, so this is not blocking. Repro: run step 4a and read `start_time` in `spans.jsonl`. Suggested fix: round timestamps to the minute or drop them (keep `amt.duration_ms`).

## Open question for the human
- Q-TEL-1: Is local per-session pseudonymous telemetry on disk acceptable for real classes? It is off by default and the demo uses personas only. Rule 3 says never retain per-session rows beyond the session, and the `.otel/` files persist until deleted. Decide before any real-student use.

## Not done / skipped
- The `console` exporter (stderr) was not exercised live. It shares the filter path, and the unit tests cover the filtering.
- CI status for the build commit was not checked (local run only).

Files written: this report only. No app, steering or framework files were changed.
