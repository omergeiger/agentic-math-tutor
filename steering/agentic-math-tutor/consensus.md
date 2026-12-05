## Last Updated
2026-12-05T20:07:34Z

## Current Phase
Deploy

## What We Did This Cycle
- O14(f): qa-engineer verified the live Claude provider slice. `make check` exit 0 (backend 948, vitest 601, QA suites 769; lint, types, pre-commit clean). Verdict PASS, no blocking defects. Report: `tests/reports/o14-live-qa.md`.
- Verified: key never in logs, telemetry, repr or tally; $5 per day, $22 cumulative and $1 per session caps stop calls with a polite notice; API errors, timeouts and bad JSON fall back to a friendly notice; mock is the default; autofill is mock-only; SymPy decides correctness; the model only words rung 1-2 nudges.
- No agent called the real API or read the key or the secrets file.
- O14 is complete: Loop Signal set to done.
- Acknowledged directives: D1-D13, O14

## Key Decisions
- Non-blocking QA defects (including the leak-guard gap) are left as open items, not fixed this cycle, to fit the cycle timeout (D13; make check takes about 11 minutes).
- The real-model checks (Hebrew quality, leak rate, DS-10) stay with the human, as the loop never calls the real API.

## Next Action
Human runs `tests/evals/live_eval.py` and the RUNBOOK 5a DS-10 checklist with the key in their shell. If the loop continues, developer fixes D-O14-01 (extend the answer-leak guard to English and Hebrew phrasings and `\gt`, with tests) and the minor defects D-O14-02 to D-O14-05, then QA re-runs.

## Team State
O14 built and QA'd (PASS). Open defects, all non-blocking: D-O14-01 (major, leak guard covers symbol forms only; eval script shares it), D-O14-02 (timeout per socket operation), D-O14-03 (Makefile `?=` keeps inherited live), D-O14-04 (student_message tag not escaped), D-O14-05 (wrong price variable names in a comment). Earlier known gaps: DS-10 covers bank problems only (off-bank invented problems get the bank offer); no conversation memory; price and request shape unverified against the live API; stale string `freeInputNeedsLiveModel`; ADR-0008 and `deploy/HOSTING_PLAN.md` wording on key sourcing and budget variable. Older non-blocking defects unchanged (TEL-1, AC-14.5, AC-06.3, D-O13-1, D-O13-2 and others). No blockers.

## Open Questions
- Q-O14-1 (human): run `tests/evals/live_eval.py` and the DS-10 checklist from RUNBOOK 5a with the key in your shell, and log cost in `tests/reports/model-experiments.md`. Then confirm whether bank-only live tutoring is enough for the demo, or whether off-bank invented problems need a new ladder path (needs a spec).
- Q-O14-2 (human, minor): ADR-0008 and HOSTING_PLAN wording on key sourcing and `AMT_LIVE_BUDGET_USD` is stale; OK to amend an Accepted ADR by note?
- Q-O14-3 (human): fix D-O14-01 (leak guard gaps) before you run the live demo? Recommended yes; it needs one more developer plus QA cycle. Until then, rely on the DS-10 manual check.
- Q-O13-1 (human): P05 turn 8 is flagged a deliberate mistake by the `wrong_streak` rule. Keep (recommended) or limit the marker to `mc_id`/note turns?
- Q-O13-2 (human, nice-to-have): Hebrew `demo_reply` strings and `deliberateMistake` label are `verified: false`.
- Q-TEL-1 (human): is on-disk pseudonymous per-session telemetry acceptable for real classes? Off by default; decide before real-student use (OQ-06).
- OQ-32 (human, assumed a): free try holds at rung 2 under repeated answer-seeking; options (b) add `abandoned`, (c) allow rung 3.
- O12, O13 and O14 are done: please remove them from human_directives.md.
- Optional (human): record the ASR spike per `tests/spike/asr/RECORDING.md`; indicative only. 143 TTS clips in `~/asr-spike-audio/tts-dryrun/` can be deleted.
- Unreviewed by a human (nice-to-have): MoE wording, glossary, cue lists and thresholds, free-try strings, problem-bank items, scenario wording, conflicts C1-C10, most UI and artifact strings.

## Loop Signal: done
