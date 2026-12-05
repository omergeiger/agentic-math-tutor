# O14 live provider - QA report (2026-12-05)

Scope: `AMT_PROVIDER=live` slice (anthropic_provider, spend guard, keys, config locks, LiveTutor, reply schema and validation, routes wiring, live_eval.py, RUNBOOK 5a). Method: `make check`, code review, targeted greps, one read-only probe of the leak guard. The real API was never called; the key and the secrets file were never read.

## Verdict: PASS (no blocking defects), with 1 major and 4 minor non-blocking findings

## 1. make check
Exit 0, "check: OK" (about 11 min total).
- ruff, ruff-format, mypy (49 source files), tsc: clean.
- Backend pytest: 948 passed, 2 warnings.
- Frontend vitest: 601 passed (23 files).
- QA suites (tests/evals, tests/terminology, tests/privacy): 769 passed, 2 warnings.
- pre-commit hooks: all passed (ADR index check passed).
- App tests for live (`app/backend/tests/test_live.py`, 40 cases) use a FakeHttp and a fake key; they construct `Config()` directly, so a human's shell `AMT_PROVIDER=live` cannot make them go live.

## 2. Privacy and no-key-leak
- Key: held in `AnthropicProvider.__key` only, sent only in the `x-api-key` header. `__repr__` shows model only (test_provider_repr_hides_the_key). `Config` has no key field. `resolve_api_key` is called only at live startup, never at import; errors name the variable, never the value. No code path logs or persists it.
- Exceptions: provider maps every failure to a fixed code (`transport`, `unexpected`, `http_NNN`, `bad_response`, `refusal`, `max_tokens`); `UrllibClient` raises `HttpError("transport") from None` and drops error bodies. Routes catch generic exceptions and emit content-free events.
- Logs: only `log_event` (identifier-only allow-list) is used (`live_turn status=.. code=..`). uvicorn access log disabled. grep of `src/amt` for logging/print finds no content sink.
- Telemetry: `model_call(tokens, cost_usd)` and `error(code)` carry numbers/codes only; allow-list unchanged (test_no_content_in_logs_telemetry_or_session_state checks caplog at DEBUG, events API, tally file for student marker, model marker and the fake key; also no `transcript` on session).
- Spend tally: numbers only (cumulative USD/tokens, per-day USD/tokens), no session ids; stored outside the repo (config refuses a path inside the repo; default `~/.amt/spend_tally.json`). Per-session counters are in memory only and forgotten on session end.
- Student text goes to the model for the current turn only; no history is sent or kept. This is the documented ADR-0010 gate item, not a defect.
- Result: PASS.

## 3. Spend caps and failure paths
- Day cap 5 USD, cumulative cap 22 USD: config ceilings cannot be raised by env (ConfigError); per-session cap 1 USD and not above the day cap. Worst-case reservation before every call (`reserve`), so no call is sent once a cap would be exceeded (tests: caps stop all calls, cumulative cap persists across restart, release/settle semantics). Corrupt tally fails closed.
- Timeout: `AMT_LIVE_TIMEOUT_S` default 20, passed to urllib; transport failure keeps the reservation (may have been billed), HTTP errors release it.
- Failure to friendly fallback: HTTP errors, transport/timeout, malformed JSON (`bad_response`), schema violations and every `validate_reply` rejection give the notice (he/en from `live_strings.yaml`) then the planner's own nudge; no error page (parametrized test).
- Caps: session and global notices are polite and from data; app continues with prepared questions.
- Result: PASS.

## 4. Mock default, autofill, SymPy, ladder
- Default provider is `mock` (config default, Makefile `AMT_PROVIDER ?= mock`, `app.state.live is None`, no HTTP calls; tested).
- O13 autofill: `_autofill_on` requires `provider.is_scripted` (False for live); next-reply returns 404 under live; personas stay scripted (tested).
- Correctness: verdict computed by `ft.verdict` (SymPy) before the model is asked; correct answers make no model call; a `verdict_claim` that contradicts SymPy is rejected (`verdict_mismatch`); ladder state, signals and rung transitions stay in the planner; model-supplied misconception/template/signal ids are checked against curriculum allow-lists.
- Ladder: the model is used only for planner messages `freeTryNudgeRung1/2`; rung above the engine's is rejected; rung 3/4 content and walkthroughs remain app-produced. System rules forbid the final answer.
- Result: PASS, with the residual risk in D-O14-01.

## 5. live_eval.py and RUNBOOK 5a
- `tests/evals/live_eval.py` is not collected (name lacks `test_` prefix) and not referenced by any Makefile target; it refuses in CI variables and without `ANTHROPIC_API_KEY` in the shell, passes the key via `create_app(api_key=...)` and never reads the secrets file (exit 2 on refusal). Output is console only.
- RUNBOOK 5a has exact start and eval commands, settings table matching `.env.example`, spend-guard description, known limits, and the 8-step DS-10 manual check including the record-keeping step. PASS.

## Defects
- D-O14-01 [major, non-blocking] Answer-leak guard is symbol-only. `leaks_answer` matches `x>3` (and `x > 3`), but not prose or alternate forms. Probe on problem `3x+2>11`, canonical `x>3`: "So x is greater than 3." -> not flagged; "אז x גדול מ-3" -> not flagged; `x \gt 3` -> not flagged. Because "3" appears in the statement, the bare-number rule is skipped. A model reply stating the answer in words would reach a rung 1/2 student, and live_eval uses the same function so it is blind to the same cases. Mitigations today: system prompt forbids it; human reads transcripts and the DS-10 steps 3-5 check "does not state x > 3". Recommend: developer extends the guard (relation words in en/he, `\gt/\ge/\lt/\le`, `>=`) with tests, and the eval adds a human or second-pass check. Not fixed by QA (not a small change; opt-in mode behind the ADR-0010 gate).
- D-O14-02 [minor] Request timeout is a per-socket-operation timeout in urllib, not a total deadline; a slow-drip response could exceed 20 s. Consider a total deadline.
- D-O14-03 [minor] Makefile `export AMT_PROVIDER ?= mock` keeps an inherited `AMT_PROVIDER=live`. Today no test depends on the env, but forcing `:=` for `check`/`qa-suites` would remove the risk of an accidental live call if a future test uses `load_config()`.
- D-O14-04 [minor] `student_message` is wrapped in `<student_message>` tags without escaping; a student typing the closing tag could break out of the delimiter. Output is schema- and allow-list-validated, so impact is low; escape or strip the tag.
- D-O14-05 [minor] Docstring in `spend.py` names `AMT_LIVE_PRICE_IN / _OUT`; the real variables are `AMT_LIVE_PRICE_IN_PER_MTOK / _OUT_PER_MTOK` (config, .env.example, RUNBOOK agree). Comment-only.

## Fixes made
None (no blockers; D-O14-01 is not minimal).

## Not verified (needs the human)
Real-model behavior (Hebrew quality, actual leak rate, JSON schema acceptance by the API), the DS-10 manual check, and the ADR-0010 Console retention gate remain human-run.

## Gate status
O14 slice: pass (non-blocking items above).
