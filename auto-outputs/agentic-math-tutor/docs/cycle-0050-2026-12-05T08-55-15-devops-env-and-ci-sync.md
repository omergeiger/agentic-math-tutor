# Devops - .env.example and CI sync (cycle 50)
- `deploy/config/.env.example` curriculum version 0.5 -> 0.9.
- `.nvmrc` (22) already consistent with package.json engines, CI and RUNBOOK; no change.
- `deploy/ci/ci.yml` and README brought in step with `make check` (added qa-suites and pre-commit steps). `ci.yml` not executed. `.github/` untouched.
- `make check` OK.
