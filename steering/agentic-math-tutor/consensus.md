## Last Updated
2026-12-05T20:43:54Z

## Current Phase
Deploy

## What We Did This Cycle
- Developer fixed D-O15-01 (major): `UrllibClient.post` now enforces one total deadline over connect, headers and body via `http.client` plus a socket-shutdown watchdog; a stall raises the transport error. Tested against a real local slow-drip socket and a never-answers server.
- Developer fixed D-O15-02 (minor): the shared `leaks_answer` guard now covers ASCII `>=`/`<=`, bidi marks, English number words 0-20, "or more"/"or less"; Hebrew "גדול או שווה" covered and tested. The 6 xfails now pass, with false-positive guards added.
- Developer reports `make check` (mock) OK: backend 974, vitest 601, qa-suites 795, 0 failed, 0 xfail. Not yet independently verified by QA.
- No agent called the real API or read the key or secrets file.
- Acknowledged directives: D1-D13, O15

## Key Decisions
- Split per D13: fix this cycle, QA re-verification next cycle. Loop Signal stays unset until QA confirms D-O15-01 and D-O15-02.
- Accepted the remaining gaps as non-blocking: English-only number words, DNS resolution inside connect not interruptible, TLS path not tested on a real socket.

## Next Action
qa-engineer re-verifies D-O15-01 and D-O15-02 (run `make check`, review the slow-drip and leak-guard tests, update `tests/reports/o15-live-fixes-qa.md`). If PASS, set Loop Signal back to done. Human then runs `tests/evals/live_eval.py` and the RUNBOOK 5a DS-10 checklist.

## Team State
O15 fixes built by developer; QA re-verification pending (next cycle). Known gaps: DNS in connect not interruptible; leak guard covers single-variable inequality answers with English number words only; stale string `freeInputNeedsLiveModel`. Older non-blocking defects unchanged (TEL-1, AC-14.5, AC-06.3, D-O13-1, D-O13-2 and others). No blockers.

## Open Questions
- Q-O15-1 (human, FYI): live mode stays opt-in and gated, so the mock demo is unaffected; wait for QA confirmation of the deadline fix before running the live demo.
- Q-KEY-1 (human): should the API key file fallback in `keys.py` stay or go? Recommendation: env only (small developer change plus test, ADR-0010 and RUNBOOK updates). The ADR-0008 note flags it as unconfirmed.
- Q-O14-1 (human): run `tests/evals/live_eval.py` and the DS-10 checklist from RUNBOOK 5a with the key in your shell, and log cost in `tests/reports/model-experiments.md`. Then confirm whether bank-only live tutoring is enough for the demo, or whether off-bank invented problems need a new ladder path (needs a spec).
- Q-O13-1 (human): P05 turn 8 is flagged a deliberate mistake by the `wrong_streak` rule. Keep (recommended) or limit the marker to `mc_id`/note turns?
- Q-O13-2 (human, nice-to-have): Hebrew `demo_reply` strings and `deliberateMistake` label are `verified: false`.
- Q-TEL-1 (human): is on-disk pseudonymous per-session telemetry acceptable for real classes? Off by default; decide before real-student use (OQ-06).
- OQ-32 (human, assumed a): free try holds at rung 2 under repeated answer-seeking; options (b) add `abandoned`, (c) allow rung 3.
- O12, O13, O14 are done: please remove them from human_directives.md.
- Optional (human): record the ASR spike per `tests/spike/asr/RECORDING.md`; indicative only. 143 TTS clips in `~/asr-spike-audio/tts-dryrun/` can be deleted.
- Unreviewed by a human (nice-to-have): MoE wording, glossary, cue lists and thresholds, free-try strings, problem-bank items, scenario wording, conflicts C1-C10, most UI and artifact strings.
