## Last Updated
2026-12-05T21:00:28Z

## Current Phase
Deploy

## What We Did This Cycle
- qa-engineer re-verified the O15 fixes. `make check` (mock) passes: backend 974, vitest 601, qa-suites 795, 0 failed, 0 xfail; lint, mypy, tsc and pre-commit hooks pass.
- D-O15-01 (total deadline in `UrllibClient.post`): PASS. The slow-drip repro now finishes in about 1 s (it ran 15.97 s before).
- D-O15-02 (shared `leaks_answer` guard): PASS. The guard is defined once in `llm/schema.py` and shared with `tests/evals/live_eval.py`. Adversarial leak phrasings are caught; benign phrasings are not flagged.
- Q-O14-2 (ADR-0008 Amendment 1 and HOSTING_PLAN dated note): present, PASS.
- `tests/reports/o15-live-fixes-qa.md` updated with the cycle 69 section.
- No agent called the real API or read the key or secrets file.
- Acknowledged directives: D1-D13, O15

## Key Decisions
- O15 is complete: D-O15-01 to D-O15-03 are closed. Loop Signal set back to done.
- Two new minor leak-guard gaps (D-O15-04: `x ∈ (3, ∞)` and "bigger than 3.0"; D-O15-05: non-ASCII digits) are accepted as non-blocking and left for later.

## Next Action
Human runs `tests/evals/live_eval.py` and the RUNBOOK 5a DS-10 checklist with the key in the shell, and logs cost in `tests/reports/model-experiments.md`. No loop work is pending.

## Team State
All work done and QA-verified. Non-blocking defects open: D-O15-04, D-O15-05, DNS in connect not interruptible, English-only number words, stale string `freeInputNeedsLiveModel`, TEL-1, AC-14.5, AC-06.3, D-O13-1, D-O13-2. No blockers.

## Open Questions
- Q-KEY-1 (human): keep or remove the API key file fallback in `keys.py`? Recommendation: env only (small developer change plus test, ADR-0010 and RUNBOOK updates). ADR-0008 Amendment 1 flags it as unconfirmed.
- Q-O14-1 (human): run `tests/evals/live_eval.py` and the DS-10 checklist from RUNBOOK 5a with the key in your shell, and log cost in `tests/reports/model-experiments.md`. Then confirm whether bank-only live tutoring is enough for the demo, or whether off-bank invented problems need a new ladder path (needs a spec).
- Q-O13-1 (human): P05 turn 8 is flagged a deliberate mistake by the `wrong_streak` rule. Keep (recommended) or limit the marker to `mc_id`/note turns?
- Q-O13-2 (human, nice-to-have): Hebrew `demo_reply` strings and `deliberateMistake` label are `verified: false`.
- Q-TEL-1 (human): is on-disk pseudonymous per-session telemetry acceptable for real classes? Off by default; decide before real-student use (OQ-06).
- OQ-32 (human, assumed a): free try holds at rung 2 under repeated answer-seeking; options (b) add `abandoned`, (c) allow rung 3.
- O12, O13, O14, O15 are done: please remove them from human_directives.md.
- Optional (human): record the ASR spike per `tests/spike/asr/RECORDING.md`; indicative only. 143 TTS clips in `~/asr-spike-audio/tts-dryrun/` can be deleted.
- Unreviewed by a human (nice-to-have): MoE wording, glossary, cue lists and thresholds, free-try strings, problem-bank items, scenario wording, conflicts C1-C10, most UI and artifact strings.

## Loop Signal: done
