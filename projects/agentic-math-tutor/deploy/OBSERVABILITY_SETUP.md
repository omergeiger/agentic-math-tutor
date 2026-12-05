# Observability setup

Applies D12, the observability answer (2026-12-01), D2 and PR-5. Design is in ADR-0009 item 6.

## What is collected (always)
Traces and metrics of tutor turns, model calls, ladder transitions, checks, artifact events and errors, as IDs, event types, rung numbers, durations, token counts, estimated cost and version strings (prompt, curriculum, ladder config). Never message content, prompts, completions, transcripts, student input, IP addresses or user agents. The session is identified only by an anonymous per-process pseudonym (salted hash, not the real session ID, not linkable across runs). An allow-list span processor drops any other attribute. GenAI content capture is explicitly off (`OTEL_INSTRUMENTATION_GENAI_CAPTURE_MESSAGE_CONTENT=false`) and a test fails the build if any span or metric carries text from a session.

## Part A: free local setup (no account, works now)
1. Default: `AMT_OTEL_EXPORTER=none`. Nothing is emitted. The demo build uses this.
2. Developer terminal: `AMT_OTEL_EXPORTER=console` prints spans and metrics to stderr (content-free).
   File: `AMT_OTEL_EXPORTER=file` appends `spans.jsonl` and `metrics.jsonl` under `app/backend/.otel/` (gitignored; delete the folder when done). Metrics are written when the app exits or the interval (60 s) elapses.
3. (Not implemented in this build; `otlp` is refused at startup.) Optional local viewer (free, nothing leaves the machine): run Jaeger all-in-one in a container on your laptop, then set `AMT_OTEL_EXPORTER=otlp` and `OTEL_EXPORTER_OTLP_ENDPOINT=http://localhost:4318`. Open `http://localhost:16686`. Stop the container when done; traces live in its memory only. The endpoint must be `localhost`; the app refuses a non-local endpoint unless Part B is enabled by the human.
4. The app writes no trace files unless you choose `file`. Pinned: `opentelemetry-api==1.46.0` and `opentelemetry-sdk==1.46.0` (D-G44-10: FastAPI pulls in the API package, so the SDK must be the same version; bump both together).

## Part B: hosted backend (PENDING HUMAN, OQ-26)
Not started. It needs an account (and a paid plan at real volume), so it is the human's decision (D6). Until then the team uses Part A.

Options to consider (check current free-tier terms yourself):
| Option | Why | Caution |
| --- | --- | --- |
| Grafana Cloud (free tier, OTLP) | General traces and metrics, free tier | Account; choose a region; data leaves the machine |
| Honeycomb (free tier) | Good trace exploration | Account; data leaves the machine |
| Langfuse (cloud free tier or self-hosted) | LLM-specific views | Captures prompts and completions by default in many integrations; keep content capture off and use only the OTLP endpoint with the allow-list |
Recommendation: stay on Part A through the demo; adopt a hosted backend only if the hosted link (`deploy/HOSTING_PLAN.md`) is approved.

Steps if you approve:
1. Create the account yourself in the vendor's site. Do not give credentials to agents or put them in the repository.
2. Create an ingest token with write-only scope. Store it only in your shell environment or the host's secret manager.
3. Set, in the environment (names only here, no secrets):
   - `AMT_OTEL_EXPORTER=otlp`
   - `AMT_OTEL_ALLOW_REMOTE=true` (the explicit consent that lets a non-local endpoint work)
   - `OTEL_EXPORTER_OTLP_ENDPOINT=<endpoint from the vendor>`
   - `OTEL_EXPORTER_OTLP_HEADERS=<authorization header from the vendor>`
   - `OTEL_INSTRUMENTATION_GENAI_CAPTURE_MESSAGE_CONTENT=false` (keep)
4. Run one persona session on the mock provider. In the vendor UI, open a trace and confirm that you see only IDs, event types, durations, counts and versions, and no message text, no IP, no session ID. If anything else appears, switch the exporter back to `none` and tell the team.
5. Set the vendor's data retention to the shortest available, and note the vendor's data-handling terms in an ADR before any real-student use (OQ-06).
6. Disable any vendor feature that records requests, headers or user agents.

## Error tracking (PENDING HUMAN, OQ-27)
Local first: the app writes exception type, module and line as a structured log event. A hosted tracker (Sentry or self-hosted GlitchTip) needs an account; if you approve it, it must be configured with no personal data, no local variables, no request bodies and a scrubber, and tested with a forced error on a persona session before use. Not started.

## Variables
All variables are listed with safe defaults in `deploy/config/.env.example`.
