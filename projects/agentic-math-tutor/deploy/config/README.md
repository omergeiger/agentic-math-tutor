# deploy/config

- `.env.example` - every `AMT_*` variable (written by the developer with the config module; no secrets).
- `.pre-commit-config.yaml` - local hooks: gitleaks, ruff, prettier, eslint, no-`.env` guard, ADR index check.

## Install pre-commit (one line, from the repo root, once per clone)

```
brew install pre-commit gitleaks && pre-commit install -c projects/agentic-math-tutor/deploy/config/.pre-commit-config.yaml
```

Run on all files: `pre-commit run --all-files -c projects/agentic-math-tutor/deploy/config/.pre-commit-config.yaml`.
The config lives here because the repo root is outside `projects/`. Hooks are scoped to `projects/agentic-math-tutor/`. Hook repos are fetched from GitHub on first run (tool code only, no project content leaves the machine).
