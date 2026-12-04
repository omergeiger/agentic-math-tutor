# Toolset

Source: human directive D12, recorded in ADR-0009. Free and local first. Status: `adopted` = free local tool approved for use, set up in Build; `proposed` = optional, or needs a file or setting outside `projects/` or a human choice of option; `pending human` = paid, account-bound, or needs a privacy review (D6, listed in Open Questions, carry on without it).

Privacy rule for every row (D2, PR-5): no message content, prompts, completions, transcripts or PII in logs, traces, error reports or third-party services.

| Area | Tool | Free or paid | Status | Notes and free fallback |
| --- | --- | --- | --- | --- |
| CI and branch checks | GitHub Actions workflow (authored in `deploy/ci/`), same steps as `make check` | Free (existing repo, minutes limit applies) | proposed (authored, not wired) | Written: `deploy/ci/ci.yml`, not wired; human copies it to `.github/workflows/` (OQ-29, steps in `deploy/ci/README.md`). Fallback: `make check` locally |
| Branch protection | GitHub branch protection (required checks, no force-push) | Free | pending human | Repository setting (OQ-29); no new account |
| Lint and format (backend) | ruff (lint and format) | Free | adopted | |
| Type check (backend) | mypy (strict on events, privacy, llm, curriculum) | Free | adopted | |
| Lint, format, types (frontend) | eslint, prettier, `tsc --noEmit` | Free | adopted | |
| Pre-commit | pre-commit framework (ruff, prettier, eslint, gitleaks, no-`.env` guard, ADR index check) | Free | adopted (config written: `deploy/config/.pre-commit-config.yaml`; install line in `deploy/config/README.md`) | CI is the backstop if a contributor skips it |
| Unit and integration tests, coverage | pytest, pytest-cov; vitest with v8 coverage | Free | adopted | Mock provider only; floors set by qa-engineer |
| End-to-end tests | Playwright (persona flow, language switch, teacher view, RTL screenshots, no third-party requests) | Free | adopted | Runs against the local server |
| LLM evals (offline) | pytest pedagogy and privacy scenarios over synthetic personas on the mock provider (`tests/evals/`) | Free | adopted | Deterministic; runs in CI |
| LLM eval runner | promptfoo CLI over the same scenarios, telemetry and sharing off | Free (open source) | proposed | Optional; adopt only if it adds value |
| LLM evals with the live model, LLM-as-judge | Claude API calls | Paid | pending human | Needs OQ-01 cap (OQ-28); mock evals meanwhile |
| Prompt and config versioning | Prompt templates, curriculum and ladder config in git, version plus content hash manifest, stamped as IDs on spans | Free | adopted | Change needs a changelog line and a green eval run |
| Observability (traces, metrics) | OpenTelemetry SDK, allow-list span processor and metric views, content capture off and tested | Free | adopted | Exporter default `none` |
| Local trace viewer | Console exporter; optional Jaeger all-in-one on localhost via OTLP | Free | proposed | Developer starts it if wanted; not needed for the demo |
| Hosted trace backend | Options in `deploy/OBSERVABILITY_SETUP.md` (for example Grafana Cloud free tier, Honeycomb, Langfuse) | Free tier needs account; paid at volume | pending human | OQ-26; local setup meanwhile |
| Dependency scanning | pip-audit, `npm audit --omit=dev` in CI | Free | adopted | Fail on high or critical |
| Dependency updates | GitHub Dependabot | Free | pending human (file written: `deploy/ci/dependabot.yml`, not wired) | Human copies it to `.github/dependabot.yml` (OQ-29) |
| Secret scanning | gitleaks (pre-commit and CI) | Free | adopted | |
| Secret scanning (platform) | GitHub secret scanning with push protection | Free | pending human | Repository setting (OQ-29) |
| Error tracking (local) | Structured exception events: type, module, line only; no messages, no locals | Free | adopted | |
| Error tracking (hosted) | Sentry or self-hosted GlitchTip, no PII, no locals, `before_send` scrubber | Free tier needs account; paid at volume | pending human | OQ-27; local events meanwhile |
| Structured logging | stdlib `logging` with JSON formatter and allow-list filter, uvicorn access log off | Free | adopted | |
| Feature flags and config | pydantic-settings, `AMT_*` env vars, startup-only flags, demo-build locks, `deploy/config/.env.example` | Free | adopted | No flag service |
| Reproducible environments | uv with lockfile, `.python-version`; `npm ci` with lockfile, `.nvmrc`; `Makefile` | Free | adopted (Makefile written: `setup`, `check`, `test`, `demo`; lockfiles and version pins come with the app) | Targets skip with a message while `app/` is empty |
| Dev container or image | devcontainer or container image | Free | proposed | Optional; demo path stays one command |
| Release notes and changelog | `CHANGELOG.md` (keep-a-changelog style) at project root; curriculum has its own | Free | adopted | Human tags the demo build |
| Decision tracking | ADRs in `docs/adr/` with index and a CI check script; Open Questions in the PRD | Free | adopted | |
| Hosting a shared link | See `deploy/HOSTING_PLAN.md` (free-tier candidates) | Free tier needs account; real model paid | proposed (not deployed; needs human approval, OQ-02, OQ-06) | MVP stays a local run (ADR-0008) |
