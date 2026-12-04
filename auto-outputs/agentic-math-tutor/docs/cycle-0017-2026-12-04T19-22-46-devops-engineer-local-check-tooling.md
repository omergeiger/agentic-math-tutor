# Devops-engineer: local check tooling (O11a)
- Wrote Makefile (setup, check, test, demo, lint, format-check, typecheck, audit), pre-commit config with gitleaks (in deploy/config/, git root is outside projects/), CI workflow and Dependabot config in deploy/ci/ (not installed), updated docs/toolset.md.
- Gaps: no RUNBOOK yet, no .env.example, pre-commit not installed on this machine, hooks not run.
- Developer later edited the Makefile test target (cd backend, uv run pytest --cov); devops to confirm.
