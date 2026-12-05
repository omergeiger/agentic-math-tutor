# Developer turn - live Claude provider (O14 b-e)

- Added `AMT_PROVIDER=live` behind the existing interface; mock stays default; O13 autofill stays mock-only and is off in live mode.
- New under `app/backend/src/amt/llm/`: `anthropic_provider.py` (raw POST to `/v1/messages`, structured output), `http.py` (stdlib urllib seam), `keys.py` (env, then secrets file, read at runtime only), `spend.py` (reserve-before-call guard, session, $5/day and $22 cumulative caps, numbers-only tally at `~/.amt/spend_tally.json`, corrupt tally counts as cap reached), `schema.py` (rejects rung above ladder, unknown ids, verdict disagreeing with SymPy, answer leaks).
- Also: `tutor/checker.py` (bank compare, then SymPy), `tutor/live.py`, `data/live_strings.yaml`, `tests/evals/live_eval.py` (human-run only), RUNBOOK section 5a "Live mode" with DS-10 checklist, `.env.example`.
- Scope of model use: in free-try with an open bank problem, the model words rung 1 and 2 nudges. Ladder, counters, check questions and verdicts stay deterministic (SymPy).
- Tests: 51 new (fake HTTP client only). `make check` exit 0: backend 948 passed (96% coverage), vitest 601, QA suites 769, pre-commit pass.
- Spec gaps: DS-10 only partly covered (invented off-bank problems still get the bank offer); no conversation memory; raw HTTP instead of the SDK; price ($2/$10 per M tokens) and request shape unverified against the live API.
- Leftovers: `freeInputNeedsLiveModel` string wrong in live mode; HOSTING_PLAN stale budget variable.
