# Developer turn: local OpenTelemetry (Q-OTEL a)

Implemented local tracing and metrics under `app/backend/src/amt/telemetry/` (allow-list, facade, exporters none/console/file). Spans: `tutor.turn`, `model.call`, `ladder.transition`, `error`. Network exporters refused. Content capture forced off; session ID exported only as a salted per-process pseudonym; exception messages never recorded.

Pinned `opentelemetry-api` and `-sdk` to 1.46.0 (D-G44-10). 11 new tests; `make check` passed with 767 tests. Docs edits (OBSERVABILITY_SETUP.md, .env.example, ADR-0009) were made after the final check run.

Limits: cost 0 (mock only), no OTLP/Jaeger, one process-wide instance, file metrics flush every 60 s. QA follows next cycle (D13).
