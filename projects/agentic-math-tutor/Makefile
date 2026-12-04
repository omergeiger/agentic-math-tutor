# Agentic Math Tutor - local checks and demo (ADR-0009, ADR-0001 S1).
# Free, local only. Python deps go to app/backend/.venv (uv), JS deps to app/frontend/node_modules.
# Nothing here sends content anywhere; tests run on the mock provider (AMT_PROVIDER=mock).
# Every target degrades with a clear message if app/ has no code yet.

SHELL := /bin/bash
BACKEND  := app/backend
FRONTEND := app/frontend
HAS_BE := $(wildcard $(BACKEND)/pyproject.toml)
HAS_FE := $(wildcard $(FRONTEND)/package.json)
UV := uv run --project $(BACKEND)
export AMT_PROVIDER ?= mock

.PHONY: help setup check test lint format-check typecheck demo audit

help:
	@echo "make setup   install backend (uv, .venv) and frontend (npm ci) dependencies locally"
	@echo "make check   tests + lint + format check + type checks (same steps as CI)"
	@echo "make test    tests only (pytest, vitest)"
	@echo "make demo    build the SPA and start the local demo on http://127.0.0.1:8000"

define need_uv
	@command -v uv >/dev/null || { echo "MISSING: uv (install: brew install uv)"; exit 1; }
endef
define need_npm
	@command -v npm >/dev/null || { echo "MISSING: node/npm (install: brew install node, see .nvmrc)"; exit 1; }
endef

setup:
ifeq ($(HAS_BE),)
	@echo "SKIP backend: $(BACKEND)/pyproject.toml not found (no backend code yet)"
else
	$(need_uv)
	uv sync --project $(BACKEND) --all-extras
endif
ifeq ($(HAS_FE),)
	@echo "SKIP frontend: $(FRONTEND)/package.json not found (no frontend code yet)"
else
	$(need_npm)
	cd $(FRONTEND) && npm ci
endif
	@echo "Optional: pre-commit hooks, see deploy/config/README.md"

test:
ifeq ($(HAS_BE),)
	@echo "SKIP backend tests: no $(BACKEND)/pyproject.toml yet"
else
	$(need_uv)
	cd $(BACKEND) && uv run pytest --cov
endif
ifeq ($(HAS_FE),)
	@echo "SKIP frontend tests: no $(FRONTEND)/package.json yet"
else
	$(need_npm)
	cd $(FRONTEND) && npm run test -- --run --coverage
endif

lint:
ifeq ($(HAS_BE),)
	@echo "SKIP backend lint: no backend yet"
else
	$(need_uv)
	$(UV) ruff check $(BACKEND)
endif
ifeq ($(HAS_FE),)
	@echo "SKIP frontend lint: no frontend yet"
else
	$(need_npm)
	cd $(FRONTEND) && npm run lint
endif

format-check:
ifeq ($(HAS_BE),)
	@echo "SKIP backend format check: no backend yet"
else
	$(need_uv)
	$(UV) ruff format --check $(BACKEND)
endif
ifeq ($(HAS_FE),)
	@echo "SKIP frontend format check: no frontend yet"
else
	$(need_npm)
	cd $(FRONTEND) && npx prettier --check .
endif

typecheck:
ifeq ($(HAS_BE),)
	@echo "SKIP mypy: no backend yet"
else
	$(need_uv)
	$(UV) mypy --config-file $(BACKEND)/pyproject.toml $(BACKEND)/src
endif
ifeq ($(HAS_FE),)
	@echo "SKIP tsc: no frontend yet"
else
	$(need_npm)
	cd $(FRONTEND) && npx tsc --noEmit
endif

check: lint format-check typecheck test
	@if [ -z "$(HAS_BE)$(HAS_FE)" ]; then echo "NOTE: app/ has no code yet, so check ran nothing. Not a pass."; else echo "check: OK"; fi

audit:
	@if [ -n "$(HAS_BE)" ]; then $(UV) pip-audit; fi
	@if [ -n "$(HAS_FE)" ]; then cd $(FRONTEND) && npm audit --omit=dev --audit-level=high; fi

demo:
ifeq ($(HAS_BE)$(HAS_FE),)
	@echo "Demo not available yet: app/ has no code. See deploy/RUNBOOK.md."; exit 1
else
	$(need_uv)
	$(need_npm)
	cd $(FRONTEND) && npm run build
	@echo "Starting mock-provider demo on http://127.0.0.1:8000 (Ctrl-C to stop; sessions vanish on exit)"
	AMT_PROVIDER=mock AMT_HOST=127.0.0.1 $(UV) uvicorn amt.main:app --host 127.0.0.1 --port 8000 --no-access-log
endif
