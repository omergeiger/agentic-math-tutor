# Escalation Ladder Specification v0.9

Owner: learning-designer. Follows `loop-plugin:escalation-ladder`, amended by human directives D9 (easier-question step) and D4 (worked-example mode). Where they differ, D4 and D9 win. Rung order and forbidden behaviors are fixed; thresholds are data (see Config) and are tunable.

Version note: doc v0.9 (cycle 33) adds section 6d, rulings D-S11-01 to D-S11-04 from the slice 11 gate (single P08 1 to 2, stone outcome `unresolved`, non-final check results, mastery precedence); documentation only, no config data or threshold changed, ladder config 0.8 stands. Earlier, doc v0.8 (cycle 32) adds section 6c, ruling D-S10-12 (result label follows answer correctness, never misconception match; `partial` only for multi-part answers); no config data or threshold changed, so ladder config 0.8 stands. Earlier, doc v0.7 pairs with ladder config 0.8 (`curriculum/v0.8/ladder-config.yaml`; the app stays pinned to curriculum 0.7 until the developer moves it). v0.7 (cycle 29, ADR-0007 Amendment 3) changes the teacher-view artifact row to template display name plus one result label (section 6) and adds the D4 `worked_example` flag note (sections 5 and 6); no threshold changed. Earlier, doc v0.6 paired with ladder config 0.7 (no data change, so no curriculum bump) and added section 6b: rulings D-S5-02 (answer and signal in the same step) and D-S5-03 (result vocabulary, `partial`). Earlier, doc v0.5 added the engine-derived reason `check_wrong_first_answer` for the exit 3 to 1 on a wrong first check answer (section 6a, D-S3-03); no threshold value changed and D4/D9 semantics are untouched. Earlier, doc v0.4 paired with ladder config 0.6. v0.4 adds the transition reasons `followup_fail`, `unaided_correct_step`, `full_solution_shown` and the `check` problem role (section 6a), rules the open items D-S2-03/04/05/13/14, and specifies how the four signals are computed from typed text (section 10, D-S2-09). No threshold value changed.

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
- Every `rung_transition` carries at least one trigger id from `transition_reasons` (the four signals plus the four engine-derived reasons of section 6a); an empty or unknown id is invalid. Log convention for rung 3: it appears in `rung_transition` only as 2 to 3 (stepping stone 3a, trigger `wrong_streak`; the return to the stopped step is recorded by `stepping_stone.outcome`, not as a transition) and as 4 to 3 then 3 to 1 around a full solution (3 to 1 is `unaided_correct_step` when the first check answer is right, `check_wrong_first_answer` when it is wrong). A normal solve (alone or guided) is recorded by `problem_closed` and `check_question` only. Starting a new problem (rung 1) is a problem boundary, logged by `problem_started`, never a de-escalation. This settles the 4 to 3 versus 3b wording (D-S2-05, D-S2-14): "3" is the state label of the rung-3 box; the check item itself runs at rung 1 (`easier_question.check_after_success.starts_at_rung: 1`).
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

Ruling D-S2-03 (cycle 20, learning-designer): a failing follow-up that is then solved with guidance (rung 2 or 3a) ends with NO additional check question. Reason: in this mode the follow-up is itself the D9 3b check (`followup_is_the_check: true`), and a check never triggers another check (`solved_check_triggers_another_check: false`); asking a second check right after the student has just needed two examples and a walkthrough would be a third consecutive test of the same thing without new teaching. The tutor acknowledges the solve and returns to the original question (the mode has already ended, section above); the original problem is the real re-test of the skill, and it gets its own 3b check when it is solved. A full solution (rung 4) of a failing follow-up still ends with a check (3b), because rung 4 is an exception-case teaching event, not a check item. So P08 turn 4 (guided close, return to the original question, no check bubble) is a legitimate scenario ending, not a defect. Consequence for QA: assertion "after every solve a check is posed" applies to solves of MAIN problems and to full solutions; it does not apply to the guided close of a worked-example-mode follow-up. Resolved in v0.6 (D-S2-13): the follow-up is a problem with role `check`; `problem_closed` now carries `role` (`main`, `check`, `stepping_stone`), mastery counts only `main`, and the exception above is data in `check_role_rules`. P08 seq 4 in personas v0.6 logs `problem_closed solved_guided role check`.

D4 `worked_example` flag note (ADR-0007 Amendment 3 item 4): while worked-example mode is active, artifact reveal modes (quick-quiz modes marked `reveals_solution` or `reveals_method`, for example `reveal_answer`) are permitted at any rung, including rung 1, and the manifest `min_rung` floors do not apply to them. This is a permission only: each worked example must still be followed by a student attempt (the follow-up above, started at rung 1), and outside the mode nothing changes (a revealing mode is allowed only at rung 4). The flag is set by the Orchestrator from server-side session state (the `mode_switch` event), never from the client, the tutor's output or curriculum data. Config: `artifact_events.rung_policy.worked_example_flag`.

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
| `problem_closed` | outcome: solved_alone, solved_guided, shown_solution; `skill_not_secured` flag; `role` (v0.6: `main`, `check`, `stepping_stone`) |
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

Two layers (ADR-0007 Amendment 3; `loop-plugin:minors-privacy` rules 1, 2, 3, 6):
- **Session event (in memory only).** The full `artifact_event` carries `template_id`, `kind`, `result`, `attempt_n`, `step_index`, `mc_id`. IDs, enums and counts only; `mc_id` is a misconception catalog ID, never an option id, option text, letter, index or value. It is session-scoped, read by the Orchestrator (`wrong_streak`, `long_pause` reset), the Diagnostic agent and the teacher-view projection, and discarded at session end. Nothing is persisted or written to a log beyond this allow-list.
- **Teacher row (display projection, not storage).** Row type `artifact_interaction` shows the template display name (string table, from `template_id`) and ONE result label: `correct`, `wrong`, `partial`, `reset`, or `failed` (failed to render, from `artifact_failed`). Derivation from `(kind, result)`: `correct` -> correct, `incorrect` -> wrong, `partial` -> partial, `kind = reset` -> reset; an `interaction` or `step_completed` event with `result: none` produces no label of its own (it is not shown as a row). `kind`, `attempt_n`, `step_index` and `mc_id` are never rendered in this row. A detected misconception appears only through the `misconception` row. Config: `teacher_view_row_types` (`detail: [template_id, result_label]`, `result_label_map`). Retention beyond the session stays off (ADR-0011); any future retained signal is a per-skill aggregate of misconception IDs with a minimum group size, never this row.

### 6a. Transition reasons and the check role (v0.6)

`rung_transition.trigger_signal_ids` takes only ids from config `transition_reasons`. The four student signals (`wrong_streak`, `long_pause`, `negative_reply`, `help_request`) also write a `signal` event with a counter. The four engine-derived reasons below are not student signals: no `signal` event, no counter, no message content. Each is a plain token and the events stay session-scoped.

| ID | Definition | Threshold | Emits |
| --- | --- | --- | --- |
| `followup_fail` | Worked-example mode only: the follow-up (role `check`) is not solved at rung 1 (first wrong answer, help request or abandonment on it). Moves the follow-up from rung 1 to 2 (an allowed exception to the `wrong_streak` of 2; never rung 4). | 1 per follow-up; the mode ends at `worked_example_return_fails` consecutive (default 2, range 2-3); a follow-up solved at rung 1 resets the count | `rung_transition` 1 to 2, `followup_result` (fail, count), `mode_return` at the threshold |
| `unaided_correct_step` | A correct first-attempt answer to a step or to a check, with no `help_request` and no `negative_reply` since the step was posed; a nudge the tutor gave inside the step does not make it aided. | 1 | `rung_transition` to one rung lower for the next step (floor 1), also 3 to 1 when the check after a full solution is answered correctly; resets `wrong_streak` |
| `full_solution_shown` | The tutor sent the complete solution of the current problem (rung 4). A worked example of a different problem is not this (it logs `worked_example_shown`). | 1 | `rung_transition` 4 to 3 in the same turn, `problem_closed` with outcome `shown_solution` |
| `check_wrong_first_answer` | The check posed after a full solution (state 3, entered by `full_solution_shown`) is answered wrongly on the first attempt. Exits state 3 to rung 1; the check then continues under the normal ladder (starts at rung 1, at most 2 attempts, never rung 4 on the check). Not for a worked-example follow-up (`followup_fail`, 1 to 2), a check after a normal solve (no state 3, no transition) or a stepping-stone item. | 1 per check | `rung_transition` 3 to 1; the wrong answer also counts toward `wrong_streak` (counter 1, no escalation alone) |

Check role: the 3b check question, the worked-example follow-up (it is the 3b check) and the stepping-stone item are not main problems. `problem_closed` carries `role`; consumers (teacher view, mastery) filter on it. Checks follow every solve of a main problem and every full solution; a check closing never triggers another check; the one ruled exception is the guided close of a failing follow-up (section 5). Ruled in v0.5 (D-S3-03): the exit from state 3 is exactly one of `unaided_correct_step` (first check answer correct) or `check_wrong_first_answer` (first check answer wrong); a `help_request` or `negative_reply` on the check before any answer leaves state 3 with that signal id. Every 3 to 1 therefore has a trigger id.

### 6b. Rulings from the Slice 5 gate (cycle 23; D-S5-02, D-S5-03)

**D-S5-02 - a signal in the same step as the wrong first check answer.** Ruling: the answer wins. Reasons: (1) section 10 step 2 classifies each typed turn into exactly one class, first match wins, and `answer_attempt` is first, so a typed message that contains a parseable wrong answer plus a help or negative cue ("7, לא יודע") is an `answer_attempt` and fires no other signal; the combination cannot arise inside one typed turn. (2) The only same-step combination is a non-text signal landing on the answering step (a registered `long_pause`, or an artifact `answer_submitted` incorrect arriving in the step where a pause was registered). Rules:
- If the step carries a first answer evaluated `incorrect`, the 3 to 1 transition has `trigger_signal_ids: [check_wrong_first_answer]` only. Student-signal ids are never mixed into the trigger list of this transition.
- Any co-occurring student signal is still logged as its own `signal` event with its counter (nothing is dropped); it just does not name the transition.
- A `help_request` or `negative_reply` that arrived in an EARLIER step (before any answer) has already left state 3 with its own id (section 6a). Then a later wrong answer is an ordinary wrong answer on the check (counts toward `wrong_streak`, no second 3 to 1), because the state was already left.
- This does not change `unaided_correct_step`: a correct first answer after a `help_request` or `negative_reply` in the step is not unaided and keeps today's rule (6a).
- Test: wrong first check answer with a registered `long_pause` in the same step yields exactly one 3 to 1 `[check_wrong_first_answer]`, one `signal` event for `long_pause`, `wrong_streak` counter 1, no rung 4.

**D-S5-03 - result vocabulary and `partial`.** Intent confirmed: there is one engine-internal answer-checker outcome `correct | incorrect | partial | none` (the artifact vocabulary, config `artifact_events.result_values`), and the logged check and follow-up fields are derived views of it, not independent vocabularies:
| Where | Values | Mapping |
| --- | --- | --- |
| answer checker, `artifact_event.result` | correct, incorrect, partial, none | canonical |
| `check_question.result` (and persona `expect`) | pass, fail | pass = correct, fail = incorrect |
| `followup_result.result` | success, fail (persona files and config; section 6 text says pass/fail) | success = correct, fail = incorrect |
- "Wrong" for `wrong_streak` and `check_wrong_first_answer` is exactly: checker outcome `incorrect`, equivalently a persona or script `result` of `fail`. Persona `pass`/`success` and checker `correct` are right; nothing else is wrong. The developer normalizes at one boundary (a single mapping function) and the engine only reasons on the canonical value; scripts keep their current words.
- `partial` is not wrong and not correct: it does not count toward `wrong_streak`, does not fire `check_wrong_first_answer`, and is not an unaided correct step. It is a non-final answer for the ladder (the tutor acknowledges the progress at the current rung and asks for the rest). The first answer evaluated `correct` or `incorrect` decides the state-3 exit. `partial` arises only for multi-part artifact answers; check items with a single typed answer never yield it.
- `none` (interaction, reset) is never an answer.
- Doc fix: section 6 `followup_result` row says pass/fail; the data uses success/fail. The data is authoritative; the mapping above reconciles them, no data change.
- Test: checker outcomes incorrect and script `fail` both fire; `partial` and `none` do not; `pass`/`success` map to correct.

### 6c. Ruling D-S10-12 - one misconception, one result label (cycle 32)

Defect: the same misconception (`MC-root-of-sum-is-sum-of-roots`) showed "wrong" when picked as a multiple-choice distractor and "partial" when typed as a short answer (quick-quiz `submit`). Ruling: **the result label is decided by the correctness of the answer, never by whether the answer matches a known misconception.** The misconception travels in `mc_id`, a separate field; it never changes `result`.

Rule (data and code form):
1. `partial` is allowed only for a multi-part answer where at least one gradable component is correct and at least one is not (number-line direction wrong with the boundary right; `compare_points` order right up to the first swap; geometry correspondence with some pairs right; equation-balancer valid but non-progressing step; system answered for one variable). This is the D-S5-03 definition, restated.
2. A single-answer item (quick-quiz `multiple_choice` and `short_answer`, any single typed value) yields only `correct` or `incorrect`. Never `partial`.
3. A wrong answer that matches a distractor mapping or a `common_errors` entry is `incorrect` with `mc_id` set. A wrong answer with no match is `incorrect` with `mc_id: null`.
4. Consequences, all already in section 6b: `incorrect` counts toward `wrong_streak`; `partial` does not. So the old short-answer `partial` also silently skipped the `wrong_streak` count - the fix is a ladder fix as well as a label fix.
5. Teacher view: the artifact row label comes from `result` only (`incorrect` shown as "wrong"). The misconception appears in its own `misconception` row (and the region M count), never inside the artifact row (ADR-0007 Amendment 3).

Implementation for the developer (`quick_quiz.py`, `submit`, short-answer branch): `result = "correct" if answers_match(answer, canonical) else "incorrect"`; `mc_id = next(mc for wrong, mc in common_errors if answers_match(answer, wrong))` only when the result is `incorrect`; delete the line `result = "partial" if mc_id else "incorrect"`. The multiple-choice branch is already correct. `_RESULT_LABELS` and `result_label_map` keep `partial` (other templates still emit it); the config `artifact_events.result_values` is unchanged, so no config version bump is needed.

Tests: (a) same item and same misconception through `multiple_choice` and `short_answer` gives identical `result` (`incorrect`) and identical `mc_id`; (b) invariant over all quick-quiz fixtures: no stored event has `result: partial`; (c) a short-answer common-error answer advances `wrong_streak` by 1; (d) P08 replay: step 2 teacher label is "wrong" (not "partial"), step 1 and step 2 labels equal; (e) a number-line `mark_solution` direction error with the right boundary stays `partial` with its `mc_id`. Docs to align: `docs/artifacts/quick-quiz.md` (result mapping line and test 4, edited in cycle 32). Persona expectations that mention a quiz `partial` for a short answer (QA to check `curriculum/v0.8/personas.yaml` and the P08 fixture) change to `incorrect`.

### 6d. Rulings from the Slice 11 gate (cycle 33; D-S11-01 to D-S11-04)

Full row-level wording is in `docs/pedagogy/teacher-view-spec.md` v0.2 section 8. Ladder-side rules:
1. **P08 transitions (D-S11-01).** A failed worked-example follow-up logs exactly one 1 to 2 `followup_fail`, after the first failure. The second consecutive failure logs `mode_return` and no transition. Section 6a and personas v0.6 were already right; only the teacher-view spec line was wrong.
2. **Stone outcome (D-S11-02).** `stepping_stone.outcome` values: `solved_alone`, `solved_guided`, `shown_solution`, `unresolved` (the stone was posed and not solved when the ladder moved on to rung 4). All four are shown to the teacher.
3. **Non-final check results (D-S11-03).** `check_question.result` may be `pass`, `fail`, or (non-final, per D-S5-03) `partial` or `none`. The attempt number advances only on `pass` or `fail`; a non-final event carries the current number, does not count toward the 2-attempt cap, does not feed `wrong_streak` and does not decide the state-3 exit. Not emitted by any persona script today.
4. **Mastery precedence (D-S11-04).** First match wins: `not_secured` (a flagged close of the skill, any role, with no later main `solved_alone`), `new` (no main problem closed), `struggling` (window mean <= 0.34), `mastered` (mean >= 0.75 and at least 2 main closes), `in_progress`. This only fixes evaluation order over the existing `mastery` keys; no value changes. `skill_not_secured_cap` is therefore checked before the empty-window test. Invariant: not-secured flag yes if and only if state `not_secured`.
Tests: unflag a non-main flagged close only (state `not_secured`, not `new`); check event `partial` then `pass` reads attempt 1 twice with no gap; `unresolved` stone row carries its outcome string.

The teacher view's teaching path lists these in order, in teacher-facing language, with the triggering signal for each escalation, each stepping-stone choice and reason, each check result, and the three worked-example events (preference stated, mode on, return to ladder).

## 7. Config (data, loaded by the tutor; not in prompts)

**Source of truth for all numbers: `curriculum/vX.Y/ladder-config.yaml` (the file in the selected curriculum version directory; currently `curriculum/v0.8/ladder-config.yaml`, ladder config 0.8; ADR-0004 Amendment 1). The unversioned root file was removed in cycle 14.** This doc states behavior only and repeats no thresholds; if a value is needed, read the config key. Until OQ-12 is answered, the data file applies one default to all tracks (the per-track proposals sit inactive in `proposed_track_overrides_inactive`).

Config keys relevant to this doc:

| Area | Config keys |
| --- | --- |
| Signals | `signals.wrong_streak`, `signals.long_pause_s`, `signals.negative_reply` (`escalate_count`, `list_ref`, `list_verified`), `signals.help_request`, `negative_reply_list` |
| Transitions | `transitions` (`to_rung_2_any_of`, `to_rung_4_all_of`, `after_rung_4`, `de_escalation`) |
| Rung 3 (D9) | `easier_question.stepping_stone` (3a, optional), `easier_question.check_after_success` (3b, required, includes `max_attempts_per_problem`, `on_exhausted`) |
| Tracks and ranges | `default`, `tracks`, `resolution`, `proposed_track_overrides_inactive`, `ranges` |
| Stated preferences | `stated_preferences` |
| Worked-example mode (D4) | `worked_example_mode` (`trigger`, `followup_start_rung`, `followup_success`, `worked_example_return_fails`, `return_scope`, `restart_after_return`) |
| Transition reasons, roles (v0.6) | `transition_reasons`, `problem_roles`, `check_role_rules` |
| Student-text signals (v0.6) | `student_text_signals` (normalization, precedence, cue lists, `test_vectors`) |
| Logging | `logging.events` (includes the three artifact events), `logging.duration_buckets`, `logging.content_allowed` |
| Artifacts (v0.4) | `artifact_events` (enumerations, `forbidden_fields`, `signal_effects`, `rung_policy`, v0.8 `rung_policy.worked_example_flag`) |
| Teacher view rows (v0.4, v0.8) | `teacher_view_row_types` (v0.8: `artifact_interaction` detail `[template_id, result_label]`) |

## 8. QA assertions (for the qa-engineer)
- No full solution or final answer before rung 4 entry conditions, except a worked example in worked-example mode that started from a logged `preference_stated`.
- After every solve of a main problem and every full solution, a check question is posed and logged (3b). Exception (D-S2-03): the guided close of a failing worked-example-mode follow-up (it is itself the check) is followed by the return to the original question, with no second check. The stepping stone (3a) may be used or skipped; only the log is checked.
- Every worked example is followed by a student attempt of equal or easier level, started at rung 1.
- Return happens on the 2nd consecutive `followup_fail`, not the 1st; logged with `mode_return`.
- Every transition has a logged trigger; logs contain no message text.
- Artifact events: an event with a field outside the allow-list is rejected; a wrong `answer_submitted` increments `wrong_streak` like a typed wrong answer; a committed `artifact_event` resets `long_pause`; a revealing artifact mode before rung 4 (outside worked-example mode) is refused and logged as `artifact_failed` with `mode_not_allowed_at_rung`.

- v0.6: every `rung_transition` has a trigger id in `transition_reasons`; the stone entry 2 to 3 carries `wrong_streak`, a full solution logs 4 to 3 `full_solution_shown` in the same turn, a correct check after it logs 3 to 1 `unaided_correct_step`, a failed first follow-up logs 1 to 2 `followup_fail`; `problem_closed` always has a `role`, and mastery ignores `check` and `stepping_stone`.
- v0.7: a wrong first answer to the check after a full solution logs 3 to 1 `check_wrong_first_answer` (never `unaided_correct_step`, never no transition); the check continues at rung 1 and is never answered with rung 4 content; a wrong first answer to a worked-example follow-up still logs 1 to 2 `followup_fail`, and to a check after a normal solve logs no transition.
- v0.6 (6b): a same-step `long_pause` plus a wrong first check answer logs one 3 to 1 `check_wrong_first_answer` and a separate `long_pause` signal event; `partial` fires nothing; wrong = `incorrect`/`fail` only.
- v0.7: the teacher `artifact_interaction` row renders only the template display name and one label from `correct|wrong|partial|reset|failed`; it never shows `kind`, `attempt_n`, `step_index`, `mc_id`, an option or any content; the in-memory `artifact_event` still carries all six fields; with the worked-example flag true a quick-quiz reveal mode is allowed at rungs 1 and 2, with it false it is refused before rung 4, and no client or model path sets it; every worked example is followed by a student attempt.
- Student-text signals (section 10): the classifier unit tests use `student_text_signals.test_vectors`; a `negative_reply` or `help_request` cue inside a long message does not fire; the LLM never sets a counter.

## Open items
- Real Hebrew `negative_reply` list and teen phrasing: teacher check.
- Track names/count (OQ-12) and whether thresholds should differ per grade.
- Whether the demo wants a visible "ladder state" indicator for the teacher view only.

## 9. Scenario terminology check (D-S2-01, D-S2-12; rulings cycles 20 and 21)

Hebrew student-facing text in scenario scripts contains no hand-typed glossary term and no Hebrew math word outside the glossary. Hebrew attaches one-letter prefixes (ב, ל, ה, ו, מ, ש, כש), so the check matches glossary terms, singular and plural, with an optional prefix (`ו?(?:כש|מש|ש)?[בכלמ]?ה?`).

Ruling D-S2-12 (cycle 21): operation verbs and verb collocations are math vocabulary, not exempt. Seven verb terms were added to glossary v0.6 (all `verified: false`): `add-verb` לחבר, `subtract-verb` לחסר, `multiply-verb` לכפול, `divide-verb` לחלק, `take-root-verb` להוציא שורש, `isolate-unknown-verb` לבודד נעלם, `reverse-inequality-sign-verb` להפוך את כיוון האי-שוויון. A `{term:id}` placeholder cannot inflect, so a term may carry the optional field `he_forms` (inflected forms such as מחלקים, כופלים, מוציאים, מתהפך, מחסרים). Rule for QA and the developer: an inline Hebrew math word is accepted when it equals a term's `he`, `he_plural` or an entry of `he_forms`, with an optional prefix; the infinitive `he` of a verb term and every noun term are still written with the `{term:id}` placeholder. This replaces the deny-list (`NON_GLOSSARY_MATH`) by a glossary lookup: the deny-list entries מחסרים and לבודד become allowed forms because they are now glossary data. Exempt (no entry needed): general Hebrew words with no mathematical definition (for example עיקרון, צעד, לבדוק, להסביר, לחשב); when unsure, add the word as `verified: false` rather than typing it. Unknown math words are still not detectable by code, so every Hebrew scenario line needs teacher review, and the CHANGELOG records each new term. Active scripts are pinned to curriculum v0.5, whose glossary lacks `he_forms`; the lookup applies when the app is pinned to v0.6.

## 10. Student-text signal computation (D-S2-09, Slice 3)

Data, not code: all cues, limits and test strings are in config `student_text_signals` (ladder config 0.6); this section states the rules. Lists are unverified teen usage in Hebrew and English (teacher check, PRD R-3). The engine is deterministic: the LLM phrases the reply and never decides a counter, a class or a sentiment; ambiguity means no signal. Behavioral form matching only (no emotion, tone, profanity or message length as frustration).

1. Normalize the typed text in memory: Unicode NFKC, trim, strip niqqud, lowercase Latin, collapse repeated punctuation ("???" to "?"), mask math spans for cue matching, collapse whitespace. Hebrew cues also match with one attached prefix letter.
2. Classify each typed turn into exactly one class, first match wins: (a) `answer_attempt` if the answer checker parses a candidate answer for the current step (a hedge like "אולי 7, לא בטוח" is still an attempt and fires no other signal); (b) `help_request` if the message contains a help cue (Hebrew and English lists, for example "תגיד לי את התשובה", "just tell me", "רמז", "hint") and has at most 8 tokens once math is masked; (c) `negative_reply` if the whole message equals a list entry, or an entry plus at most 2 filler words ("ממש לא יודעת", "idk lol", "?", "..."); (d) `other` otherwise: a content question, an explanation, or unparseable text. `other` creates no signal and no counter change.
3. `wrong_streak`: +1 when an `answer_attempt` is marked wrong by the answer checker (never by the LLM; equivalent forms are correct) or an artifact answer is incorrect; a repeated identical wrong answer counts; resets on a correct answer, a new step or a new problem. Unparseable text is `other`, never "wrong".
4. `help_request`: counter per problem; the second one in a problem is the "repeated" request used for the 2 to 4 entry; the first at rung 1 before a Socratic exchange is answered with a smaller question (unchanged).
5. `negative_reply`: counter per problem; resets on an unaided correct step; 2 escalate (unchanged).
6. `long_pause`: not text-based. The client reports idle seconds (a flag or a bucket, never a timestamp); registered once per pause at the configured seconds, never while `long_pause_rules.suspended_while` holds. "Any other signal" for the 1 to 2 rule means a signal event of another id with counter at least 1 in the turn that ends the pause or on the same step before it (a wrong answer counts as `wrong_streak` 1).
7. Precedence examples: "לא יודע, תגיד לי את התשובה" is a `help_request`; "$x = 7$" is an `answer_attempt`; "למה מחלקים ב-2?" is `other`. `test_vectors` holds 17 synthetic cases for the classifier unit tests.
8. Privacy: the text lives only for the turn; the log gets the signal id and the counter (and the pause bucket), never the text, the normalized text, the matched cue or exception text.

## Geometry worked figure at rung 4 (D-S15-02)

The geometry-construction `show_solution` figure is a rung 4 (or worked-example mode) element only. It draws language-neutral role tags (shape and one Latin letter `a`, `b`, `c`; no Hebrew or English word in the SVG) and an HTML legend with the glossary terms. Below rung 4 the figure shows tags and legend rows only for roles the student marked. Full rules: `docs/artifacts/geometry-construction.md`, section 7, rulings 10 and 11. The D9 check question still follows the worked figure; no ladder signal or log field changes.

## Free-try routing (cycle 45)

In a free-try session, typed text that names a topic or contains a problem is routed by the deterministic matcher in `docs/pedagogy/free-try-matcher.md` before the section 10 classes `help_request`, `negative_reply` and `other` (an `answer_attempt` and a stated preference still come first). The matcher opens every new problem at rung 1, never starts worked-example mode, never replaces the D9 check (a request made while a problem is open is queued until its check closes) and logs one coded event `free_input_routed`. No threshold or transition above changes.

## Refused worked-example restatement (cycle 53, D-G44-08; confirms D-G44-07)

Rule (section 5 and `restart_after_return`): after a return to the ladder, an explicit restatement of the worked-example preference may restart the mode once, and only after a later success on a main problem. Every other restatement is refused: a restatement before any later success, and any second restatement after the one restart was used.

A refused restatement is an ordinary ladder turn. Concretely:
- No `mode_switch` event and no `worked_example_shown` event is logged, and the mode, the thresholds and `restart_used` do not change.
- The turn is handled by the current rung rules like any other student turn. If it also carries no answer, it counts for nothing (no `wrong_streak`); if it carries a `help_request` or `negative_reply` text signal, the section 10 rules apply as usual. It never moves the student up or down a rung by itself, and it never shows a full solution.
- The `preference_stated` event is logged as for any explicit statement (coded category only, no text). That is the only trace; the teacher view shows no refusal event and no frustration marker.
- The tutor does not announce a refusal, does not mention modes, and does not say or imply that the student did something wrong. It continues with the next ladder step (a smaller question or the next guided step), in the same register as before.
- The implementation returns "not allowed" from `enter_worked_example` and the caller falls through to the standard ladder path (`TutorAgent.enter_worked_example`).

QA assertion: replay a restatement after the restart was used (P08 style, then a later success, one restart, then a second restatement); expect no `mode_switch`, no `worked_example_shown`, `rung_after` equal to the rung before the turn, and no message text in any event. No config key changed.
