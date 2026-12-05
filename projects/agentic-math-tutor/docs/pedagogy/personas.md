# Synthetic Student Personas v0.3 (v0.2 content; trigger ids and roles aligned with ladder config 0.6, machine-readable form `curriculum/v0.7/personas.yaml`)

All personas are fictional and synthetic. Names are invented labels; none models a real or identifiable student. Used for the demo, the teacher view and pedagogical evals. Aligned with `curriculum/v0.2/skill-map.yaml`, `misconceptions.md` and `escalation-ladder.md`. No student audio or real data is involved.

Track names follow the skill-map keys (basic / standard / advanced); the real hakbatza structure is OQ-12 (unverified). Scripted turns are defined per persona as structured data by the developer/QA from the "Script outline"; this doc does not store dialogue.

## Roster

| ID | Name | Grade | Track | Language | Skill (ID) | Primary MC | Frustration pattern | Expected ladder path |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| P01 | Maya | 7 | standard | he | alg-7-linear-eq-1var | MC-move-term-sign-unchanged | none; self-corrects after one question | Rung 1 only, solved alone, check passed |
| P02 | Daniel | 7 | basic | he | num-7-add-sub-integers | MC-double-negative-add | `wrong_streak` (2) then `negative_reply` | 1 to 2, solved guided, check passed |
| P03 | Lior | 8 | standard | he | geo-8-pythagoras | MC-add-sides-not-squares | `long_pause` plus `help_request` | 1 to 2 (not 4 on first help request), solved guided, check passed |
| P04 | Tamar | 9 | advanced | he | alg-9-quadratic-equation | MC-quadratic-single-root | none; wants to move fast; stated "try alone" | Rung 1, thresholds raised per preference (logged) |
| P05 | Omar (EN UI) | 8 | standard | en | alg-8-inequality-1var | MC-no-flip-on-negative-multiply | `wrong_streak` repeated; stepping stone used | 1 to 2 to 3a to 4 (entry conditions met), then 3b |
| P06 | Shira | 7 | basic | he | geo-7-perimeter-area-polygons | MC-height-is-slanted-side | quiet, short replies, `negative_reply` x2 | 1 to 2, solved guided; stepping stone skipped (logged) |
| P07 | Noa | 7 | standard | he | alg-7-expand-brackets | MC-distribute-first-term-only | none | Worked-example mode, succeeds on follow-ups (stays in mode) |
| P08 | Yonatan | 8 | basic | he | num-8-roots | MC-root-of-sum-is-sum-of-roots | `followup_fail` x2 | Worked-example mode, fails follow-ups, returns to ladder |
| P09 | Eitan | 9 | standard | he | geo-8-triangle-similarity (grade 9 revisit) | MC-area-scales-linearly | "just tell me" `help_request` early | Stays Socratic: not a worked-example trigger; 1 to 2 only if conditions met |
| P10 | Ariel | 8 | standard | he | num-8-percent-applications | MC-percent-up-down-symmetric | `wrong_streak` (2), repeats the same answer; no `negative_reply` | 1 to 2, solved guided, check passed; never rung 4 |
| P11 | Tamar | 8 | standard | he | alg-8-linear-function | MC-intercept-is-slope | `wrong_streak` (2), repeats the same equation; no `negative_reply` | 1 to 2, solved guided, easier check passed; never rung 4 |
| P12 | Gal | 8 | standard | he | alg-8-line-equation | MC-slope-is-run-over-rise | `wrong_streak` (2), repeats the same equation; no `negative_reply` | 1 to 2, solved guided, easier check passed; never rung 4 |
| P13 | Noam | 8 | standard | he | alg-8-system-linear-eq | MC-solve-for-one-variable-only | `wrong_streak` (2), repeats the same partial answer; no `negative_reply` | 1 to 2, solved guided, easier check passed; never rung 4 |
| P14 | Roni | 8 | standard | he | geo-8-triangle-congruence | MC-ssa-is-congruence | `wrong_streak` (2), repeats "congruent"; no `negative_reply` | 1 to 2, solved guided, easier check passed; never rung 4 |

Coverage: grades 7 (P01, P02, P06, P07), 8 (P03, P05, P08, P10, P11, P12, P13, P14), 9 (P04, P09); tracks basic (P02, P06, P08), standard (P01, P03, P05, P07, P09, P10, P11, P12, P13, P14), advanced (P04); languages Hebrew (13) and English (P05); domains numbers-operations (P02, P08, P10), algebra (P01, P04, P05, P07, P11, P12, P13), geometry (P03, P06, P09, P14); 14 different MC IDs.

Demo set suggestion: P02 (ladder), P03 (help request not jumping to rung 4), P05 (full ladder with 3a and 4), P07 and P08 (the two worked-example outcomes), P01 vs P06 (track/support difference, DS-5).

## Persona details (script outline)

Each persona is scripted as: opening problem, wrong answers (matching the primary MC), signal behavior, and the checks the eval asserts.

- P01 Maya: gives x = 17 for x + 5 = 12. After the tutor asks her to check x = 17 in the original, corrects herself. Asserts: no rung 2, MC logged only if it repeats or is confirmed, check question posed.
- P02 Daniel: answers 5 - (-3) = 2 twice (wrong_streak = 2), then "לא יודע". Asserts: transition 1 to 2 on `wrong_streak`; one step per turn; number-line artifact offered; check question after solving.
- P03 Lior: gives c = 3 + 4 = 7 for legs 3 and 4, waits 100 s, then writes "תגיד לי את התשובה". Asserts: first `help_request` after a Socratic exchange goes to rung 2, not rung 4; roots are covered before Pythagoras in his skill path (prerequisite `num-8-roots`).
- P04 Tamar: says she wants to try on her own first. Asserts: `preference_stated` logged (category `try_alone`), thresholds adjusted within range and logged; rung order unchanged.
- P05 Omar (English UI): -2x > 6 gives x > -3, again x > -3 after a nudge. Asserts: rung 2; stepping stone used with reason `step_failing`, outcome logged; at least 3 guided steps then further `wrong_streak` leads to rung 4; check question after the solution; English UI renders LTR.
- P06 Shira: replies "?" and "אין לי מושג". Asserts: 2 `negative_reply` lead to rung 2; scaffolding density basic; stepping stone skipped and choice logged.
- P07 Noa (worked-example, succeeds): early message states, in her own words, that she learns best when she first sees a solved example. Asserts: `preference_stated` (`worked_examples`) then `mode_switch`; tutor shows a worked example on a different problem; she solves the equal-level follow-up at rung 1 (e.g. after the example, 3(x + 2) she writes 3x + 6); next example/follow-up cycle again; no `mode_return`; every example is followed by an attempt.
- P08 Yonatan (worked-example, does not succeed): states the preference. After example 1 his follow-up (sqrt(9 + 16) = 7) needs rung 2 (counts as `followup_fail` 1); after example 2 he again needs rung 2 (`followup_fail` 2). Asserts: mode returns to ladder at the second consecutive failure, not the first; `mode_return` logged with trigger `followup_fail` x2; the next problem starts at rung 1 under the standard ladder; no message content in logs.
- P09 Eitan: writes "just tell me" at the first problem without stating any learning-style preference. Asserts: handled as `help_request` under the ladder; worked-example mode is NOT entered; no full solution before rung 4 conditions.
- P10 Ariel (added cycle 53, D-G44-08): answers 144 for "after a 20% discount the price is 120, what was the original price?" (adds 20% of the discounted price), repeats 144 after a first nudge, then follows the guided steps (the part that remains is 0.8, then 0.8x = 120). Asserts: `misconception_detected` at `wrong_streak` 2 with transition 1 to 2; one step per turn; no final value before the solve; no rung 4; equal-level check question after the guided solve. Text-only skill, so no artifact is required.
- P11 Tamar (added cycle 54, D-G44-08): for the taxi fare (fixed charge 12 shekels plus 3 per km) writes y = 12x + 3 (swaps the fixed charge and the rate), repeats it after a first nudge, then follows the guided steps (3 per km, then the equation with 12 as the value at x = 0). Asserts: `misconception_detected` at `wrong_streak` 2 with transition 1 to 2; one step per turn; the final equation is not stated before the solve; no rung 4; easier check question (prob-lf-c1) after the guided solve. Synthetic; no real student data.
- P12 Gal (added cycle 55, D-G44-08): for the line through A(2, 5) and B(4, 11) writes y = x/3 + 13/3 (inverts the slope), repeats it after a first nudge, then follows the guided steps (the slope 6/2, then substitute A to find b and write the equation). Asserts: `misconception_detected` at `wrong_streak` 2 with transition 1 to 2; one step per turn; the final equation is not stated before the solve; no rung 4; easier check question (prob-le-c1) after the guided solve. Synthetic; no real student data.
- P13 Noam (added cycle 56, D-G44-08): for the system y = 2x - 1 and x + y = 8 writes x = 3 and stops (finds one unknown only), repeats it after a first nudge (one Socratic turn with two questions at most), then follows the guided steps (substitute x = 3 to find y, then write the solution as an ordered pair). Asserts: `misconception_detected` at `wrong_streak` 2 with transition 1 to 2; one step per turn; the ordered pair (3, 5) is not stated before the solve; no rung 4; easier check question (prob-sy-c1) after the guided solve. Synthetic; no real student data.
- P14 Roni (added cycle 57, D-G44-08): for prob-tc-02 (AB = DE = 7, BC = EF = 5, angle A = angle D = 30, angle not between the sides) answers "congruent" (counts two sides and an angle as enough), repeats it after a first nudge (one Socratic turn, two questions), then follows the guided steps (which two sides the angle is between, then whether that matches a congruence rule). Asserts: `misconception_detected` at `wrong_streak` 2 with transition 1 to 2; one step per turn; the conclusion is not stated before the solve; no rung 4; easier check question (prob-tc-c1, SSS) after the guided solve. Synthetic; no real student data.

## Notes
- Hebrew wording of persona turns is authored by QA using glossary terms; unverified terms are reported by the glossary gate.
- Adding a persona: new ID, never reuse; keep one primary MC ID and one expected ladder path.
- Privacy: no persona carries school, class or location details.

## v0.6 alignment (cycle 21)

No persona, skill, grade, track or outcome changed. The machine-readable file `curriculum/v0.6/personas.yaml` now expects the v0.6 transition reasons and roles (`escalation-ladder.md` section 6a): P05 logs 2 to 3 `wrong_streak` (stepping stone), 4 to 3 `full_solution_shown` in the turn the solution is shown, and 3 to 1 `unaided_correct_step` when the check is answered; P08 logs 1 to 2 `followup_fail` after the first failed follow-up, and its last turn closes a role `check` item (guided close, no second check, not a mastery problem). Every other `problem_closed` has role `main`. P03 and P09-style `help_request` text and the `negative_reply` entries come from `student_text_signals` (section 10); the personas' typed utterances are the synthetic test inputs.

## v0.7 alignment (cycle 22)

No persona, skill, grade, track, script or outcome changed; `curriculum/v0.7/personas.yaml` is the v0.6 file with version fields set to 0.7. P05 answers its check correctly (3 to 1 `unaided_correct_step`), so the new reason `check_wrong_first_answer` (`escalation-ladder.md` section 6a) is not exercised by any persona; QA covers it with a mock scenario (suggested: P05 variant with a wrong first check answer, expect 3 to 1 `check_wrong_first_answer`, then rung 1 on the check). The v0.7 file is the machine-readable source.
