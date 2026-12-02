# Cycle 12 review: PRD v0.6 ACs, problem bank, ASR spike harness, ADR-0005/0006

Reviewer: qa-engineer. Date: 2026-12-01. Skills applied: hebrew-math-rtl, minors-privacy, escalation-ladder.
Verdict: PASS with non-blocking findings (no blocking defect). The problem bank is mathematically correct; the spike harness is sound and holds no audio.

## Evidence run
- `.venv/bin/python tests/scripts/problem_bank_check.py`: PASS, 60 items, 8 files, 4 warnings (partial-fit distractors, listed below).
- Independent recomputation, separate from the authors' `verify_sympy` strings: all 60 keys checked by hand arithmetic, and the system, inequality, line, isosceles-area and rectangle keys re-solved with sympy 1.14 (not every item was re-run through sympy), including every system, inequality, line, percent and Pythagoras key (for example sy-03 = (3, 7/2), sy-04 = (6, 4), ie-04 = x < 2, le-04 = y = -2x + 6, py-03 = 60, py-04 = 15 and 120, pc-04 = 200 and 216). No wrong key found. Every distractor value (for example le-c1 c, le-c2 c, pc-c3 b = 375/2, py-c2 c = sqrt(119)) was re-derived and equals what its misconception produces.
- All `mc_id` references (common_errors and choices) resolve in `misconceptions.yaml` and are linked to the item's own skill via `skill_ids`. Each MC item has exactly one correct choice. 0 mismatches.
- `tests/spike/asr/test_spike.py`: 7/7 pass. `asr_spike.py selftest`: 71 items, normalizer oracle mismatches 0.
- `prd_v05_consistency_check.py`: runs clean. PRD scan: 127 AC IDs, 0 undefined cross-references.
- Audio scan: no audio file under the repo (excluding .venv), `git ls-files` shows none, `out/` and audio extensions are gitignored. The 142 TTS clips are in `~/asr-spike-audio/tts-dryrun` (outside the repo, synthetic voice only). Delete after the report is accepted, as the ADR says.

## (a) PRD ACs: testability and traceability
All new ACs are testable, have a test hook, and have a traceability row (lines 399-405) and a parent story. No blocking issue.
- AC-05.4 / 05.5: well specified (fake clock, once per pause, no double count, artifact resets). Open gap, N-1.
- AC-06.7 / 18.6 / 23.1-23.7: measurable validators, counts reported not hardcoded. Fixtures named (deprecated skill, unknown persona). Good.
- AC-11.9: stale (N-2).
- AC-13.6 / 13.7: testable (storage and URL scan, injected-clock TTL, startup refusal).
- AC-14.4 / 14.5: testable. AC-14.5 is a binary report-state check.
- AC-15.3: testable; the threshold is config, which is correct.
- AC-23.2: the minimum is "proposed 3, assumed", and the bank has 6-10 items per skill, so it passes with margin.

## (b) Problem bank v0.3 (60 items, 8 skills)
Correct answers, and distractors mapped to the catalog. Hebrew terms pass the script's glossary lint (ids exist, terms listed). Scan for names or contact data found nothing. All items `verified: false`. Sources are present on all items.
Counts: roles 32 main, 27 check, 1 stepping stone. Difficulty 25 / 27 / 8. MC items 17. Distractors 34, of which 4 partial.

## Findings

### Blocking
None.

### Non-blocking
- N-1 `docs/PRD.md` AC-05.4: the client `idle` heartbeat is a content-free event that is sent only when the tab is open. If the browser throttles background timers, the signal can be missed. The AC covers the no-heartbeat case explicitly ("nothing registered"), so this is accepted behavior, but the test plan needs a throttled-timer case. Add it to TEST_PLAN.
- N-2 `docs/PRD.md` AC-11.9 (line 174) and section 7 still name `curriculum/ladder-config.yaml` ("now 0.2"). ADR-0004 Amendment 1 and `curriculum/v0.3/ladder-config.yaml` (version "0.3", `bound_curriculum_version`) supersede that. The AC-11.9 test as written would load the wrong file. Fix: PM patch to point at `curriculum/vX.Y/ladder-config.yaml` and the version "0.3".
- N-3 Open-question numbering is inconsistent. The PRD table now defines OQ-23 (DS-10) and OQ-24 (reload and k=10), but PRD change-log row 0.6 (line 572) still says OQ-21 and OQ-22. `docs/adr/0006-voice-pipeline-and-asr-spike.md` and `docs/architecture.md` use OQ-21 (Web Speech vendor terms) and OQ-22 (voice default if no recorders). Those two voice questions are not rows in the PRD table, so the human cannot find them. Fix: add OQ-21 and OQ-22 as PRD rows (or renumber), and correct the change-log reference.
- N-4 `docs/adr/0006-...` Decision 6: AC-09.3 in the PRD says "no audio retained in any third-party store" but the ADR admits this cannot be proven for C1 (Web Speech API). The ADR flags it as a PRD gap; the AC still needs rewording ("documentary verification plus human acceptance of vendor terms") before C1 can be a product option. Not blocking because the default is local Whisper.
- N-5 Problem bank, MC position bias: in all 17 multiple-choice items the correct option is id `a`. The renderer must shuffle (seeded for tests), and a test should assert that the correct position is not fixed. Add to AC-23.5 or AC-08.5 tests.
- N-6 Problem bank, weak `verify_sympy`: 8 items use `'True'` (lf-01, tc-01, tc-02, tc-03, tc-c1, tc-c2, tc-c3) and py-c4 uses `70 != 90`. The script cannot catch a wrong key on these. I checked them by hand (all correct), but the learning-designer should replace them with real checks (for example enum key and rule), or QA should state in TEST_PLAN that these are hand-verified only.
- N-7 Problem bank, 4 partial-fit distractors (ie-c3 c, ie-c4 c, pc-c3 c, pc-c4 c) are reported by the script, as FORMAT.md says. AC-06.5 requires that each distractor map to an MC linked to the skill, which holds. Teacher review under OQ-20 should confirm the mapping. Reporting only.
- N-8 Ladder consistency: the bank has only 1 stepping-stone item (prob-ie-s1). `stepping_stone_pool` is empty for 7 of 8 skills, which is allowed by `ladder-config.yaml` (`stepping_stone.required: false`), but D9 step 3a (the stone rung) can be demonstrated only on inequalities (P05). Check pools have at least 2 items for every main item, so step 3b and a second attempt work (the script verified this). The stone for other skills would fall back to the tutor's own easier question, which is a risk for AC-04.3 on the mock provider. Raise with the learning-designer.
- N-9 ASR harness `tests/spike/asr/score.py` verdict logic: PASS and FAIL appear only for all-human rows; mixed or TTS rows give NOT DECISIVE; fewer than 60 rows or fewer than 3 speakers adds INVALID. This is correct. The tests do not cover the boundary (79.x versus 80 percent exactly) or a mixed-source set, and `source=human` is self-declared in the manifest. Add two unit tests (exact 80 percent passes, 79 percent fails, mixed source not decisive). The TTS dry run (exact 71.8, one-edit 80.3, equivalence 84.4) is correctly marked not decisive in ADR-0006.
- N-10 ADR-0005 gates: the geometry and DOM assertions are measurable and the screenshot snapshots are advisory, which is right. Missing: the D-10 numbers (18 px, 4.5:1) are "proposals for QA to confirm", so no fixed pass line yet. QA to fix them after the spike. The segmenter's streaming behavior (open `$` tail) and `\$` escape need explicit fixtures in the 30-fixture list. QA will add them to TEST_PLAN.
- N-11 ADR-0006 privacy rules are testable and correct in design: in-memory only, ffmpeg pipe with no temp file, no request-body logging, loopback-only socket guard, tests 6(a)-6(d) fail the gate on a violation. The repo-only audio scan in the harness is not enough for those; 6(a) also needs the OS temp and cache directories. These are Build-phase tests, not yet written. They stay conditional on `voice.enabled`.

## Hebrew and RTL checks
- Glossary lint passes for the bank; no Hebrew letters label geometry, vertices are Latin (A, B, C, D, E, F), and parts use keys rendered from i18n.
- ADR-0005 rules match the hebrew-math-rtl skill (LTR isolates, punctuation outside the isolate, no Hebrew inside math, artifacts not mirrored). No conflict found.
- The misconception file has 3 `name_he` values containing a Latin axis letter (x or y). Acceptable as math symbols; mentioned for completeness.

## Privacy
No PII in the bank (names and contexts invented, VAT rate flagged as an exercise value). Persona labels are synthetic. No audio in the repo or in git. Harness refuses in-repo audio folders and writes transcripts only for TTS rows. No privacy defect.

## Gate status
Not a release gate run. Cycle 12 deliverables are acceptable for the Architecture phase. Follow-ups N-2, N-3, N-4 go to the PM; N-5, N-6, N-8 to the learning-designer and developer; N-9 to QA (tests, can be done in the next cycle).
