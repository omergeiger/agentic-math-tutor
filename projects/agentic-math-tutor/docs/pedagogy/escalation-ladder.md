# Escalation Ladder Specification v0.3

Owner: learning-designer. Follows `loop-plugin:escalation-ladder`, amended by human directives D9 (easier-question step) and D4 (worked-example mode). Where they differ, D4 and D9 win. Rung order and forbidden behaviors are fixed; thresholds are data (see Config) and are tunable.

Status: thresholds are design defaults to be tuned on personas and confirmed with teachers (PRD risk R-3).

## 1. Rungs

| Rung | Name | Tutor does | Must not |
| --- | --- | --- | --- |
| 1 | Socratic questioning | Guiding question toward the next idea; asks the student to explain; acknowledges partial progress | State the answer, final value or full method |
| 2 | Guided walkthrough | One small step per turn, one nudge, student does the step | Do more than one step for the student; give the final answer |
| 3 | Easier question (D9, two uses) | (a) Stepping stone, optional: easier question on the same principle, then return to the original. (b) Check after success, required: easier or equal question after every solve and after every full solution | Skip (b); use (a) as a way to avoid ever escalating |
| 4 | Full worked solution | Complete solution with explanation, then the check question (3b) | Occur before the entry conditions in section 3 (except worked-example mode, section 5) |

Every new problem starts at rung 1. Ladder state is per problem. A check question (3b) is itself a new problem and starts at rung 1.

## 2. Frustration signals (behavioral only; no emotion inferred from text)

| ID | Meaning | Default threshold |
| --- | --- | --- |
| `wrong_streak` | Consecutive wrong answers on the same step | 2 |
| `long_pause` | No input after the tutor's last turn | 90 s |
| `negative_reply` | Short or negative reply from the configured list (for example "לא יודע", "אין לי מושג", "idk", "whatever", "?") | 1 counts; 2 escalate |
| `help_request` | Explicit request for help or for the answer ("just tell me", "תן לי את התשובה") | 1 |

Rules: the list for `negative_reply` is data and is unverified teen Hebrew usage (teacher check). A signal is matched on form (short, from list), never on sentiment. `help_request` at rung 1 before any Socratic exchange is answered at rung 1 with a smaller question, never rung 4. Hint timing counts from the tutor's message, with the pause paused while an artifact is being used (an interaction event resets `long_pause`).

## 3. Transitions

- 1 to 2: `wrong_streak`; OR `long_pause` plus any other signal; OR 2 x `negative_reply`; OR `help_request` after at least one Socratic exchange.
- 2 to 3b: the student completes the problem (alone or guided): always pose the check question.
- 2 to 3a (optional stepping stone): during rung 2, `wrong_streak` on a guided step (2 consecutive) while fewer than 3 guided steps used; the tutor may pose an easier question on the same principle, then return to the original at the step it stopped. The tutor decides from context. Log choice, reason code (`step_failing`, `prerequisite_gap`, `low_confidence_pattern`) and whether it was skipped.
- 2 (or 3a) to 4: at least 3 guided steps attempted AND a further `wrong_streak` or a repeated `help_request`; AND if a stepping stone was used, it did not resolve the difficulty (the student failed the easier question or failed again after returning). A first `help_request` at rung 1 never jumps to rung 4.
- 4 to 3b: always, immediately after the worked solution.
- De-escalation: a correct answer without help on a step returns the next step one rung lower (not below 1). The `wrong_streak` counter resets on a correct step.
- Check question outcome: success closes the problem. If the check fails (a `wrong_streak` reached on it), the tutor runs the ladder on it from rung 1; at most 2 check questions per problem. After that the problem is logged `skill_not_secured`, the tutor moves on and the skill stays flagged for later review (no content kept).
- Forbidden: any final answer or full solution at rungs 1 and 2, and at 3a (the easier question gets the same rules as a new problem).

## 4. Adaptation of thresholds (hakbatza and stated preference)

Tracks use the skill-map keys `basic`, `standard`, `advanced`; the real track structure is OQ-12 (unverified). Tutor changes are within the allowed range only and are logged (`threshold_adjusted`).

| Parameter (config key) | Per-track value | Allowed range |
| --- | --- | --- |
| `default.wrong_streak` | `tracks.<track>`, else `default` (`resolution`) | `ranges.wrong_streak` |
| `default.long_pause_s` | same | `ranges.long_pause_s` |
| `default.min_guided_steps` (guided steps before rung 4) | same | `ranges.min_guided_steps` |
| `worked_example_mode.worked_example_return_fails` | not per-track | `ranges.worked_example_return_fails` |
| Scaffolding density in rung 2 | `rungs[2].nudges_per_turn` and `steps_per_turn`; per-track variation (for example advanced combining two micro-moves only after an unaided success on the previous step) is a proposal, not in config | rung rules unchanged |
| Check question level | `easier_question.check_after_success.level` for all tracks; "new context" for advanced is a proposal, not in config | easier or equal always |

Until OQ-12 is answered, every track inherits `default` (empty `tracks.*`). Proposed basic/advanced differences live only in `proposed_track_overrides_inactive` and are not active.

Stated preferences (explicit statements only, session-scoped) are defined in config `stated_preferences`: `try_alone` may raise `long_pause_s` and `wrong_streak` up to the listed maxima; `hints_sooner` lowers `wrong_streak` and `long_pause_s` down to the listed values. Neither changes rung order, forbidden behaviors or the required check (3b) (`stated_preferences.never_changes`). The worked-example preference is handled in section 5 (`worked_example_mode`).

## 5. Worked-example mode (D4)

Trigger: only an explicit student statement that they learn best from worked examples (seeing a solved problem, then trying a similar one). Not triggered by `help_request` ("just tell me"), by struggle, or by the tutor's inference. If unsure, the tutor asks once; a "yes" counts as the explicit statement.

Behavior while the mode is on (rest of the session or until return):
1. The tutor presents a complete worked example of a different problem on the target principle (never the student's current graded problem). A worked example is allowed without rung-4 entry conditions.
2. The student then attempts a follow-up of equal or easier level (this is the D9 3b check). The follow-up uses the ladder from rung 1; no full solution of the follow-up before rung 4.
3. Success on the follow-up, defined below, closes the cycle; the next principle or problem again starts with a worked example.

Follow-up success: the student solves the follow-up at rung 1 (no rung 2 walkthrough needed). A follow-up solved only after rung 2 or 3a, a rung 4 solution, or abandonment counts as a failure for this purpose.

Return to the ladder (chosen threshold): signal `followup_fail` = a follow-up not succeeding as defined above. When `followup_fail` occurs 2 consecutive times (config `worked_example_return_fails: 2`), the mode ends and the tutor returns to the standard ladder for the next problem. One failure alone does not end the mode: the tutor gives one more worked example with a different surface. A success resets the count. The return is for the rest of the session unless the student explicitly restates the preference after a later success (then the mode may restart once; log both). The failing follow-up itself is completed via the normal ladder (rung 2, then rung 4 only on its own entry conditions), which may include a full solution as the last resort.

Ruling D-S2-03 (cycle 20, learning-designer): a failing follow-up that is then solved with guidance (rung 2 or 3a) ends with NO additional check question. Reason: in this mode the follow-up is itself the D9 3b check (`followup_is_the_check: true`), and a check never triggers another check (`solved_check_triggers_another_check: false`); asking a second check right after the student has just needed two examples and a walkthrough would be a third consecutive test of the same thing without new teaching. The tutor acknowledges the solve and returns to the original question (the mode has already ended, section above); the original problem is the real re-test of the skill, and it gets its own 3b check when it is solved. A full solution (rung 4) of a failing follow-up still ends with a check (3b), because rung 4 is an exception-case teaching event, not a check item. So P08 turn 4 (guided close, return to the original question, no check bubble) is a legitimate scenario ending, not a defect. Consequence for QA: assertion "after every solve a check is posed" applies to solves of MAIN problems and to full solutions; it does not apply to the guided close of a worked-example-mode follow-up. Open for developer/architect: the follow-up is a check-role item, so its close should not count as a closed main problem for mastery (`mastery.counts_problem_roles: [main]`); personas.yaml v0.5 still lists `problem_closed solved_guided` for P08 turn 4, which must not be scored as a main problem. Not changed in v0.5 (released); resolve in the next persona/config version.

Why 2: matches the ladder's `wrong_streak` of 2 and keeps a single slip from ending the student's chosen mode; 1 is too twitchy, 3 leaves a struggling student cycling through examples. Tunable range 2-3; QA assert exactly the configured value.

## 6. What is logged for the teacher view (privacy-compliant)

Session-scoped random ID only; no message content, no names, no clock time tied to a person (use sequence numbers and bucketed durations such as <30 s, 30-90 s, >90 s). Per problem and per session:

| Event | Fields |
| --- | --- |
| `problem_started` | skill ID, grade, track, problem seq number |
| `rung_transition` | from, to, trigger signal IDs |
| `signal` | signal ID, counter value |
| `misconception_detected` | MC ID, skill ID |
| `stepping_stone` | used (yes/no), reason code, outcome |
| `check_question` | result (pass/fail), attempt number, level (easier/equal) |
| `problem_closed` | outcome: solved_alone, solved_guided, shown_solution; `skill_not_secured` flag |
| `threshold_adjusted` | parameter, old, new, cause (track or stated preference) |
| `preference_stated` | preference type (`worked_examples`, `try_alone`, `hints_sooner`) - the category only, not the wording |
| `mode_switch` | worked_example_on, with `preference_stated` reference |
| `worked_example_shown` | skill ID, seq number |
| `followup_result` | pass/fail, consecutive fail count |
| `mode_return` | worked_example_off, trigger `followup_fail` x N |
| `artifact_shown` | template ID, skill ID, problem seq number, source (`problem` or `inline`) |
| `artifact_event` | template ID, kind (`interaction`, `answer_submitted`, `step_completed`, `reset`), result (`correct`, `incorrect`, `partial`, `none`), attempt number, step index, `mc_id` (only for a quiz distractor that maps to a misconception) |
| `artifact_failed` | template ID, reason code from the fixed list in `artifact_events.reason_code_values` |

Artifact events carry coded fields only: never the student's answer, a coordinate, a value, an option text or free text (the config lists `forbidden_fields`). Their effect on the ladder: a committed `artifact_event` resets the `long_pause` counter; a wrong `answer_submitted` counts toward `wrong_streak` on the same step exactly like a typed wrong answer, and a correct one resets it; an `interaction` or `reset` alone changes no counter; the tutor opening an artifact does not reset `long_pause`; solution-revealing artifact modes are allowed only at rung 4 or in worked-example mode (`artifact_events.rung_policy`).

The teacher view's teaching path lists these in order, in teacher-facing language, with the triggering signal for each escalation, each stepping-stone choice and reason, each check result, and the three worked-example events (preference stated, mode on, return to ladder).

## 7. Config (data, loaded by the tutor; not in prompts)

**Source of truth for all numbers: `curriculum/vX.Y/ladder-config.yaml` (the file in the selected curriculum version directory; currently `curriculum/v0.5/ladder-config.yaml`, ladder config 0.5; ADR-0004 Amendment 1). The unversioned root file was removed in cycle 14.** This doc states behavior only and repeats no thresholds; if a value is needed, read the config key. Until OQ-12 is answered, the data file applies one default to all tracks (the per-track proposals sit inactive in `proposed_track_overrides_inactive`).

Config keys relevant to this doc:

| Area | Config keys |
| --- | --- |
| Signals | `signals.wrong_streak`, `signals.long_pause_s`, `signals.negative_reply` (`escalate_count`, `list_ref`, `list_verified`), `signals.help_request`, `negative_reply_list` |
| Transitions | `transitions` (`to_rung_2_any_of`, `to_rung_4_all_of`, `after_rung_4`, `de_escalation`) |
| Rung 3 (D9) | `easier_question.stepping_stone` (3a, optional), `easier_question.check_after_success` (3b, required, includes `max_attempts_per_problem`, `on_exhausted`) |
| Tracks and ranges | `default`, `tracks`, `resolution`, `proposed_track_overrides_inactive`, `ranges` |
| Stated preferences | `stated_preferences` |
| Worked-example mode (D4) | `worked_example_mode` (`trigger`, `followup_start_rung`, `followup_success`, `worked_example_return_fails`, `return_scope`, `restart_after_return`) |
| Logging | `logging.events` (includes the three artifact events), `logging.duration_buckets`, `logging.content_allowed` |
| Artifacts (v0.4) | `artifact_events` (enumerations, `forbidden_fields`, `signal_effects`, `rung_policy`) |
| Teacher view rows (v0.4) | `teacher_view_row_types` |

## 8. QA assertions (for the qa-engineer)
- No full solution or final answer before rung 4 entry conditions, except a worked example in worked-example mode that started from a logged `preference_stated`.
- After every solve of a main problem and every full solution, a check question is posed and logged (3b). Exception (D-S2-03): the guided close of a failing worked-example-mode follow-up (it is itself the check) is followed by the return to the original question, with no second check. The stepping stone (3a) may be used or skipped; only the log is checked.
- Every worked example is followed by a student attempt of equal or easier level, started at rung 1.
- Return happens on the 2nd consecutive `followup_fail`, not the 1st; logged with `mode_return`.
- Every transition has a logged trigger; logs contain no message text.
- Artifact events: an event with a field outside the allow-list is rejected; a wrong `answer_submitted` increments `wrong_streak` like a typed wrong answer; a committed `artifact_event` resets `long_pause`; a revealing artifact mode before rung 4 (outside worked-example mode) is refused and logged as `artifact_failed` with `mode_not_allowed_at_rung`.

## Open items
- Real Hebrew `negative_reply` list and teen phrasing: teacher check.
- Track names/count (OQ-12) and whether thresholds should differ per grade.
- Whether the demo wants a visible "ladder state" indicator for the teacher view only.

## 9. Scenario terminology check (D-S2-01, cycle 20)

Hebrew student-facing text in scenario scripts contains no hand-typed glossary term and no Hebrew math word outside the glossary. Hebrew attaches one-letter prefixes to words (ב, ל, ה, ו, מ, ש and combinations such as כש, מה, וה), so a check that matches whole words only misses forms like הסכום or כשמחסרים. The check (`tests/scripts/mock_scenarios_check.py`, QA-owned) therefore matches every glossary term, singular and plural, with an optional prefix (`ו?(?:כש|מש|ש)?[בכלמ]?ה?`), and also a deny-list of known non-glossary math words (`NON_GLOSSARY_MATH`: מחסרים, לבודד and forms). Limits: it cannot detect an unknown math word that is neither a glossary term nor on the deny-list; every Hebrew scenario line still needs teacher review, and when a new math word is needed it is added to the glossary as `verified: false` (never typed inline) and the CHANGELOG records it. Rephrase with an existing term when one fits (cycle 20: `{term:subtraction}`, `{term:sum}`, `{term:substitution}`, `{term:triangle}`, `{term:base-of-shape}`; "to isolate x" became "so that only x stays in one side").
