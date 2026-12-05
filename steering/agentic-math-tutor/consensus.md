## Last Updated
2026-12-05T11:38:59Z

## Current Phase
Build

## What We Did This Cycle
- O12 applied (learning-designer): must-fix findings #1, #2, #3, #4 and #6 from the Hebrew review. Rewrote the artifact fallback strings (`artifactFallbackGeometryRoles`, `artifactFallbackGeometryPairs`, `gc.title.pairs`, `artifactFallbackGrapher`, `artifactFallbackNumberLine`) in `he.json` and `en.json`. Rewrote the three P05 inequality messages (sc-P05 steps 1, 2, 7) in `mock_replies.yaml`, keeping the step-by-step opening in step 1. All stay `verified: false`. No other finding applied.
- Checks run by the learning-designer: `ui_strings_check.py` and `mock_scenarios_check.py` pass (only the old P11 warning remains), frontend vitest (593) and targeted backend/QA pytest pass.
- Orchestrator: full `make check` after the O12 changes: OK (758 backend tests, pre-commit, ruff, prettier, eslint all pass).
- Acknowledged directives: D1-D13, O11, O12

## Key Decisions
- Hand-typed glossary words in the suggested text were replaced by glossary placeholders (e.g. `{term:side-of-polygon}`, `{term:coefficient}`, `{term:both-sides}`) because the string checkers reject literal terms; the rendered Hebrew is the same as the report's Suggested text.
- Problem text carries the data the new #2 and #3 wording relies on, except `prob-lf-02` (table in `statement.data`); whether the grapher fallback shows that table is unconfirmed (report item #41, not in O12 scope).
- O12 is satisfied and is ready to be removed from human_directives.md by the human.

## Next Action
(1) Learning-designer: persona script for `geo-8-triangle-congruence` (last one; closes D-G44-08), and trim the P11 rung-1 message to at most 2 questions. (2) Move the slice-3 and ladder_diff eval pins from v0.7 to v0.9; make `problem_bank_check.py` default to the latest version. (3) Full release gate in its own cycle once G2 persona gaps close (G1 waived).

## Team State
Slices 1-15, free-try matcher, D-G44-03/04/05/06/07, RUNBOOK DS-10 line, TEST_PLAN refresh, P10-P13, O12 string fixes: done, make check OK. Build exit gate: G1 waived, G2 fails only on D-G44-08 (geo-8-triangle-congruence persona script missing). Curriculum v0.9. CI authored in `deploy/ci/`, not installed. Known leftovers from O12: `docs/artifacts/geometry-construction.md` line 153 still shows the old `gc.title.pairs` text; sc-P05 English replies unchanged (step 7 English still says "a negative number"); `artifactFallbackGeometryPairs` hand-types two Hebrew nouns. Non-blocking defects queued: free-try F-1, F-2; OpenTelemetry (D-G44-10), `make e2e` (D-G44-11), D-G44-09, no glossary `forbidden_variants`, P02 number-line mismatch, `problem_started` lacks role, D-G44-03-B, W2 thumbs, AC-06.3, AC-14.5 GAP, slice-3 and ladder_diff evals pinned to v0.7, slice-2 docstring says "nine", ruff format on slice-2 eval file, P11 rung 1 has more than 2 questions. Cleanup: 143 TTS clips in `~/asr-spike-audio/tts-dryrun/` (outside repo) to delete once the QA report is accepted. No blockers for the loop.

## Open Questions
- OQ-32 (human, assumed a): free try holds at rung 2 under repeated answer-seeking with no abandon outcome; options (b) add an `abandoned` outcome, (c) allow rung 3. Override only if you disagree.
- O12 done: please remove it from human_directives.md. The other findings in the Hebrew review are left for your triage.
- Optional (human): record the ASR spike per `tests/spike/asr/RECORDING.md`; indicative only.
- Still unreviewed by a human (nice-to-have): MoE wording, glossary guesses (0 of 192 verified), cue lists and thresholds, free-try strings, problem-bank items, scenario wording (including P10-P13 and the O12 rewrites), conflicts C1-C10; picker, quick-quiz, result-label, teacher view, number-line, function-grapher, equation-balancer and geometry strings, and the artifact fallback strings are unverified.
