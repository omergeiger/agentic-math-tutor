## Last Updated
2026-12-05T19:44:08Z

## Current Phase
Deploy

## What We Did This Cycle
- O14(a): architect set ADR-0010 to Accepted for demo scope (Amendment 2): gate met, `claude-sonnet-5-5`, caps $5 per day and $22 cumulative, key sourcing (env, else the secrets file outside the repo). ADR-0002, ADR index and architecture.md updated.
- O14(b)-(e): developer built the live Claude provider (`AMT_PROVIDER=live`), structured-output schema with SymPy-decided verdicts, spend guard with a numbers-only tally, friendly fallbacks, 51 new unit/e2e tests on a fake HTTP client, a human-run eval script (`tests/evals/live_eval.py`) and RUNBOOK section 5a "Live mode" with the DS-10 check. Developer reports `make check` exit 0 (backend 948, vitest 601, QA suites 769).
- No agent called the real API or read the key or the secrets file.
- QA of the slice was NOT run this cycle (D13: the cycle was used up by the build). Not yet independently verified.
- Acknowledged directives: D1-D13, O14

## Key Decisions
- Model use is limited to wording rung 1-2 nudges on open bank problems; ladder, counters, check questions and verdicts stay deterministic, so no model call can break D4/D9 or decide correctness.
- Raw HTTP via stdlib instead of the SDK, to avoid a new dependency and keep a fake HTTP seam.
- O14(f) is not complete until QA passes, so no Loop Signal is written this cycle.

## Next Action
qa-engineer verifies the O14 slice: re-run `make check`, review the privacy and no-key-leak tests (tally, logs, telemetry, repr), check the spend-cap and fallback paths, confirm mock default and autofill mock-only. Write `tests/reports/o14-live-qa.md`. Fix any blocker (developer), then record in consensus and set `## Loop Signal: done`.

## Team State
O14 built, not QA'd. Known gaps: DS-10 covers bank problems only (off-bank invented problems still get the bank offer); no conversation memory; price and request shape unverified against the live API (first human eval run will show); stale string `freeInputNeedsLiveModel`; `deploy/HOSTING_PLAN.md` and ADR-0008 still mention the old budget variable and key wording. Earlier non-blocking defects unchanged (TEL-1, AC-14.5, AC-06.3, D-O13-1, D-O13-2 and others). No blockers.

## Open Questions
- Q-O14-1 (human): run `tests/evals/live_eval.py` and the DS-10 checklist from RUNBOOK 5a with the key in your shell, and log cost in `tests/reports/model-experiments.md`. Then confirm whether bank-only live tutoring is enough for the demo, or whether off-bank invented problems need a new ladder path (needs a spec).
- Q-O14-2 (human, minor): ADR-0008 and HOSTING_PLAN wording on key sourcing and `AMT_LIVE_BUDGET_USD` is stale; OK to amend an Accepted ADR by note?
- Q-O13-1 (human): P05 turn 8 is flagged a deliberate mistake by the `wrong_streak` rule. Keep (recommended) or limit the marker to `mc_id`/note turns?
- Q-O13-2 (human, nice-to-have): Hebrew `demo_reply` strings and `deliberateMistake` label are `verified: false`.
- Q-TEL-1 (human): is on-disk pseudonymous per-session telemetry acceptable for real classes? Off by default; decide before real-student use (OQ-06).
- OQ-32 (human, assumed a): free try holds at rung 2 under repeated answer-seeking; options (b) add `abandoned`, (c) allow rung 3.
- O12 and O13 are done: please remove them from human_directives.md.
- Optional (human): record the ASR spike per `tests/spike/asr/RECORDING.md`; indicative only. 143 TTS clips in `~/asr-spike-audio/tts-dryrun/` can be deleted.
- Unreviewed by a human (nice-to-have): MoE wording, glossary, cue lists and thresholds, free-try strings, problem-bank items, scenario wording, conflicts C1-C10, most UI and artifact strings.
