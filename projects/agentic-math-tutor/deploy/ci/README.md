# CI wiring (human, OQ-29)

Authored here, not installed. From the repo root:

```
mkdir -p .github/workflows
cp projects/agentic-math-tutor/deploy/ci/ci.yml .github/workflows/ci.yml
cp projects/agentic-math-tutor/deploy/ci/dependabot.yml .github/dependabot.yml
```

Then in GitHub settings (private repo omergeiger/agentic-math-tutor): require the `ci` jobs on PRs, block force-push to main, enable secret scanning and push protection. Free; no new account.
The workflow mirrors `make check` (lint, format-check, typecheck, test, qa-suites, precommit) plus `make audit` and skips a side that has no code yet. It expects `.nvmrc` and `package-lock.json` in the project (developer, ADR-0009 item 11).
