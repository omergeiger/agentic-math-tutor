## Last Updated
2026-12-05T15:45:53Z

## Current Phase
Deploy

## What We Did This Cycle
- O13 (demo autofill) built by the developer: in scripted-mock persona sessions the composer is read-only and pre-filled with the next scripted student reply (new read-only `GET /api/sessions/{sid}/next-reply?lang=`; no cursor move, no event, no telemetry). Hebrew word answers come from new `demo_reply` data (verified: false) in `curriculum/v0.9/personas.yaml`. All artifact inputs are locked (`inert`) in persona sessions; a quiz turn is pre-selected and locked (presenter presses Check, then Send). A "deliberate mistake" / "טעות מכוונת" cue with the misconception name as tooltip shows on scripted mistakes, presenter-only (not in transcript, tutor input or telemetry). Free practice and real-provider sessions are unchanged. `AMT_DEMO_AUTOFILL=0` turns it off.
- Developer reports `make check` PASS (pytest 897, vitest 601, evals/terminology/privacy 767, lint, format, mypy, tsc, pre-commit) and `make e2e` 10 of 10, including the new `o13_autofill_browser` (P01, P05, P08 in EN and HE, send/submit only; cue on P05 turns 1-2, absent on turns 3 and 9; locks verified; free practice editable).
- Independent QA of this slice is NOT yet done: next cycle (D13, one gate per cycle).
- Acknowledged directives: D1-D13, O13

## Key Decisions
- Autofill is on by default and only active for the scripted mock; the four older e2e launchers pass `demo_autofill=False` because they type into persona sessions.
- Mistake rule: turn has `mc_id`, its note says wrong, or its script logs `wrong_streak`/`followup_fail`. For P05 that marks turns 1, 2 and 4-8 (3 and 9 unmarked).
- No glossary term added (a hand-typed term in UI strings breaks an existing check); Hebrew replies reuse the existing `sss` term.
- Loop Signal withheld this cycle because QA of O13 is pending.

## Next Action
qa-engineer verifies the O13 slice (`make check`, `make e2e`, privacy check that cue and next-reply text never reach transcript/telemetry/logs, EN and HE walk-through of P01/P05/P08), writes `tests/reports/o13-autofill-qa.md`, then set `## Loop Signal: done` and remove O13 from the directives.

## Team State
Slices 1-15, queued fixes, telemetry and O13 implementation built; O13 awaiting QA. Changes are in the working tree (committed by the loop's git_sync). Non-blocking defects unchanged: TEL-1, AC-14.5 (manual check), AC-06.3, D-G44-09, D-G44-03-B, P02 number-line mismatch, `problem_started` lacks role, free-try F-1/F-2, stale TEST_PLAN rows. Cleanup: 143 TTS clips in `~/asr-spike-audio/tts-dryrun/` can be deleted. No blockers.

## Open Questions
- Q-O13-1 (human): P05 turn 8 is flagged a deliberate mistake by the `wrong_streak` rule, not by `mc_id` or a note. Keep (recommended) or limit the marker to `mc_id`/note turns?
- Q-O13-2 (human, nice-to-have): the new Hebrew `demo_reply` strings and the `deliberateMistake` label are `verified: false`; review them with the rest of the Hebrew content.
- Q-O13-3 (info): free-practice artifacts are checked in vitest and the older e2e scripts only, not in the new browser e2e.
- Q-TEL-1 (human): is on-disk pseudonymous per-session telemetry acceptable for real classes? Off by default; decide before real-student use (OQ-06 review). Recommendation: round or drop exact span timestamps (TEL-1) first.
- OQ-32 (human, assumed a): free try holds at rung 2 under repeated answer-seeking; options (b) add `abandoned`, (c) allow rung 3.
- O12 is done: please remove it from human_directives.md.
- Optional (human): record the ASR spike per `tests/spike/asr/RECORDING.md`; indicative only.
- Unreviewed by a human (nice-to-have): MoE wording, glossary (0 of 187 verified), cue lists and thresholds, free-try strings, problem-bank items, scenario wording, conflicts C1-C10, most UI and artifact strings.
