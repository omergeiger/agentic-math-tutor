# DevOps engineer - deploy/RUNBOOK.md (G13)

Wrote projects/agentic-math-tutor/deploy/RUNBOOK.md. Verified: `make demo` rebuilds dist, health/root/personas respond, binds 127.0.0.1 only, SIGINT stops it, `AMT_PROVIDER=live` and `AMT_HOST=0.0.0.0` are refused.

Not verified: `make setup`, dev-server fault-injection rehearsal, `AMT_PORT=8001 make demo`, the vitest AC-20.4 command, browser fullscreen and HDMI tips, free-try flow in a browser.

Findings: `deploy/config/.env.example` has curriculum version 0.5 but config pins 0.9; Makefile mentions a missing `.nvmrc`.
