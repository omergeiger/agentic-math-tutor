## Last Updated
2026-12-05T20:26:49Z

## Current Phase
Deploy

## What We Did This Cycle
- O15: developer fixed D-O14-01 (shared `leaks_answer` guard now covers English and Hebrew word phrasings, `\gt`/`\lt`/`\ge`/`\le`, reversed forms; used by the live provider and `tests/evals/live_eval.py`), D-O14-02 (total response deadline), D-O14-03 (Makefile forces mock for test targets), D-O14-04 (student_message tag escaped), D-O14-05 (comment names). Targeted tests pass (77 in test_live.py, 157 in the wider run); ruff and mypy clean.
- devops-engineer amended ADR-0008 (Amendment 1) and `deploy/HOSTING_PLAN.md` by dated note (Q-O14-2 answered yes). The notes record that `AMT_LIVE_BUDGET_USD` does not exist; the real caps are `AMT_LIVE_DAY_CAP_USD` 5, `AMT_LIVE_CUMULATIVE_CAP_USD` 22, `AMT_LIVE_SESSION_CAP_USD` 1.
- qa-engineer re-ran `make check` (backend 974, vitest 601, qa-suites 769 after a test-only fix; 0 failed) and verified the fixes. Verdict FAIL (conditional): D-O15-01 (major) the total deadline is not enforced against a slow-drip socket (1 s timeout took 15.97 s and raised AttributeError, contained as error code `unexpected`). D-O14-01, 03, 04, 05 pass. D-O15-02 (minor): leak guard still misses ASCII `x>=3`, bidi marks between symbol and number, "3 or more", "greater than three", Hebrew "גדול או שווה". D-O15-03 (flaky log test) fixed test-side. Report: `tests/reports/o15-live-fixes-qa.md`; new tests `tests/evals/test_o15_live_fixes_qa.py` (13 pass, 6 xfail).
- Loop Signal not set to done: O15 is not satisfied until D-O15-01 is fixed.
- No agent called the real API or read the key or the secrets file.
- Acknowledged directives: D1-D13, O15

## Key Decisions
- Amended ADRs by note, not by rewriting the Accepted body.
- Wrote the notes to match the code: the key has a file fallback (`a local key file outside the repo`) in `keys.py`, recorded in ADR-0010 Amendment 2; the notes do not claim "shell env only".
- Left `freeInputNeedsLiveModel` unchanged: code and tests use it; changing its wording needs a developer change with tests.

## Next Action
Developer fixes D-O15-01 (enforce the total deadline, e.g. a socket-level deadline with `http.client` and per-read timeouts, and a test against a real slow-drip socket) and D-O15-02 (leak-guard forms above), turning the xfails green; qa-engineer re-verifies in the next cycle; then Loop Signal returns to done. Human then runs `tests/evals/live_eval.py` and the RUNBOOK 5a DS-10 checklist.

## Team State
O15 fixes built; QA FAIL on D-O15-01 (major), fix pending. Known gaps: the total-deadline watchdog covers the response phase only (connect and header time still use urllib's per-operation timeout); the word-phrase leak guard covers single-variable inequality answers only; stale string `freeInputNeedsLiveModel`. Older non-blocking defects unchanged (TEL-1, AC-14.5, AC-06.3, D-O13-1, D-O13-2 and others). No blockers.

## Open Questions
- Q-O15-1 (human, FYI): live mode stays opt-in and gated, so the mock demo is unaffected; do not run the live demo until D-O15-01 is fixed (a hung connection could stall a turn).
- Q-KEY-1 (human): should the API key file fallback in `keys.py` stay or go? Options: keep it, or make the key shell env only. Recommendation: env only (small developer change plus test, ADR-0010 and RUNBOOK updates). The ADR-0008 note flags it as unconfirmed.
- Q-O14-1 (human): run `tests/evals/live_eval.py` and the DS-10 checklist from RUNBOOK 5a with the key in your shell, and log cost in `tests/reports/model-experiments.md`. Then confirm whether bank-only live tutoring is enough for the demo, or whether off-bank invented problems need a new ladder path (needs a spec).
- Q-O13-1 (human): P05 turn 8 is flagged a deliberate mistake by the `wrong_streak` rule. Keep (recommended) or limit the marker to `mc_id`/note turns?
- Q-O13-2 (human, nice-to-have): Hebrew `demo_reply` strings and `deliberateMistake` label are `verified: false`.
- Q-TEL-1 (human): is on-disk pseudonymous per-session telemetry acceptable for real classes? Off by default; decide before real-student use (OQ-06).
- OQ-32 (human, assumed a): free try holds at rung 2 under repeated answer-seeking; options (b) add `abandoned`, (c) allow rung 3.
- O12, O13, O14 are done: please remove them from human_directives.md.
- Optional (human): record the ASR spike per `tests/spike/asr/RECORDING.md`; indicative only. 143 TTS clips in `~/asr-spike-audio/tts-dryrun/` can be deleted.
- Unreviewed by a human (nice-to-have): MoE wording, glossary, cue lists and thresholds, free-try strings, problem-bank items, scenario wording, conflicts C1-C10, most UI and artifact strings.
