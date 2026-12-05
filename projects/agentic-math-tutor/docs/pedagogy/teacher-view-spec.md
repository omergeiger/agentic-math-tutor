# Teacher View Spec - Slice 11 (full teacher view) v0.2

Version note (v0.2, cycle 33): rulings D-S11-01 to D-S11-04 from `tests/reports/slice11-teacher-view-gate.md` (section 8). Changed: P08 expected path (section 5, one 1 to 2, not two), stone outcome `outcomeUnresolved` (4.4, section 6), check_question result row for `partial`/`none` (4.5, section 6), mastery precedence (section 2 and ladder doc 6d). No threshold or config data changed.

Owner: learning-designer. Cycle 32. Skills applied: escalation-ladder, hebrew-math-rtl, minors-privacy.
Inputs reviewed: `docs/ui/wireframes.md` W7, W8, W13, W15 and the review notes F-1 to F-10 and C-1 to C-11; ADR-0011 (guardrails 1 to 9 and the 2026-12-05 note); D4 (worked-example mode), D9 (stepping stone and check); `docs/pedagogy/escalation-ladder.md` sections 5, 6, 6a to 6c; `curriculum/v0.8/ladder-config.yaml` (`teacher_view_row_types`, `mastery`, `artifact_events`).
This file is a spec, not a design change: it fixes what each field and row shows and where its text comes from. Layout is W7 (Hebrew, RTL) and W13 (English, LTR); do not redraw.

## 0. Non-negotiables (test each)

1. **No message content, ever.** No student or tutor text, problem statement, answer, option text, option id, coordinate or value. Every cell is a count, an enum resolved through a string key, a catalog name or an ID in `<bdi dir="ltr">`. Test: the view model is built from the event list alone; a forbidden-field scan (`artifact_events.forbidden_fields`) of the serialized view finds nothing (AC-10.5, ADR-0011 guardrail 2).
2. **No identity, no clock.** No session ID, no timestamps; order is `seq`, timing is only the existing buckets (and none is required in slice 11). Persona sessions show the persona code (for example P05) plus the synthetic notice; a free try shows grade, track, language and `trialNotice` (guardrail 3).
3. **No rung numbers, signal IDs or event names on screen.** Rungs are shown by the support-level names, reasons by the `reason_*` strings (section 4.2).
4. **Behavior, not feelings.** No "frustrated", "gave up", "weak", "lazy". The worked-example rows say the student asked to learn this way.
5. **No score, percent, grade or ranking.** The mastery column is one text state with the note "indicator, design defaults" (`masteryIndicatorNote`) while `mastery.status` is proposed.
6. **Lifecycle** per W8 and ADR-0011 guardrail 4: in progress with no closed problem = notice only (`inProgressNoProblem`); in progress with a closed problem = full view with the header "בתהליך - אירועים עד כה" (`inProgressHeader`); ended = HTTP 410 and `endedTeacherNotice`, no region. Nothing cached.
7. Teaching-path rows are derived 1:1 from allow-listed events in `seq` order through `teacher_view_row_types`. The view invents no event. If an event has no row type it is not shown.

## 1. Header (all non-ended states)

| Field | Source | String key |
| --- | --- | --- |
| Title and synthetic notice | constant, persona session | `teacherViewTitle` |
| Status | `statusCompleted` or `statusInProgress` | `statusLabel`, `statusCompleted`, `statusInProgress` |
| Persona code, grade, track, language | session config (persona code or the free-try selectors) | existing grade, track keys; persona code in an LTR isolate |
| Curriculum version, ladder config version | loaded versions | `curriculumVersionLabel`, `ladderVersionLabel`; value in `<bdi>` |
| Worked-example badge (teacher only) | shown from `mode_switch` (on) until `mode_return`, or end of session | `workedExampleBadge` (human-confirmed) |
| Language switch, back to chat | controls | `backToChat` |

The badge is never rendered in the student chat (AC-16.5).

## 2. Region S - session summary

One table row per skill that has at least one `problem_started` in the session, in order of first `problem_started`.

| Column | Definition | String key |
| --- | --- | --- |
| Skill | skill display name (`name_he` or `name_en` from the curriculum) plus grade | `colSkill` |
| Solved alone | count of `problem_closed` with `role = main` and `outcome = solved_alone` for the skill | `colSolvedAlone` |
| Solved with guidance | same, `solved_guided` | `colSolvedGuided` |
| Solution shown | same, `shown_solution` | `colSolutionShown` |
| Not secured | yes/no: any `problem_closed` of the skill with `skill_not_secured = true` and no later `main` problem of the skill `solved_alone` (the config's `skill_not_secured_cap` rule) | `colNotSecured` |
| Status indicator | `mastery.states` computed by the existing mastery function over `main` problems only (window 3, `mastered_at`, `struggling_at`, `min_problems_for_mastered`) in the fixed precedence of section 8 (D-S11-04: not_secured first, then new); never score or percent | `colMastery`, `masteryNew`, `masteryInProgress`, `masteryNotSecured`, `masteryStruggling`, `masteryMastered` |
| Source badge | skill `source` field: `MoE ...` gives `sourceMoe`; `grade8-spec ...` gives `sourceSpec`; `unverified` or spec-only gives `sourceUnverified`. A spec-only or unverified skill never shows `sourceMoe` (AC-10.9). Full label as a footnote under the table, no tooltip (C-5). | `sourceMoe`, `sourceSpec`, `sourceUnverified` |

Rules:
- Items with `role = check` or `stepping_stone` are never counted in the four count columns (they are not closed main problems; `check_role_rules`). Their results appear only in region P.
- Consistency invariant (F-2, test): for each skill, the sum of the three outcome columns equals the number of `problem_closed role=main` events for it, and the numbers agree with the path rows.
- A skill with a `problem_started` but no `problem_closed` yet (in-progress view) shows 0, 0, 0, "no" and the indicator "new" or "in progress" as the mastery function returns.
- If the session shows no skill at all, region S is not rendered (W8a covers that state).

## 3. Region M - misconceptions detected

- One entry per distinct `mc_id` in `misconception_detected` events, ordered by first detection `seq`.
- Entry: `name_he` or `name_en` from `misconceptions.yaml` (language per UI toggle), the linked skill display name (`skillPrefix`), the MC ID in `<bdi dir="ltr">`, and `detectionCount` with n = number of `misconception_detected` events for that ID (aggregate only, no content).
- Source of truth for detection is `misconception_detected` only. An `artifact_event.mc_id` or a quiz distractor alone is a signal for the Diagnostic agent and is never an entry here (detection rule in `misconceptions.md`: pattern plus confirmation or repeat). This also means the artifact row can never double as a misconception row (ADR-0007 Amendment 3; D-S10-12 ruling in `escalation-ladder.md` 6c).
- Empty state: `misconceptionsEmpty`.
- The misconception name never states the student's wrong answer or value. If `name_he` contains a formula it comes from the catalog (already isolated LTR per rule 2); no formula is composed by the view.

## 4. Region P - teaching path

Table columns: `colRowNumber`, `colRowType`, `colRowDetail`. Row number is the display index (1..n) in `seq` order; the row type is a text label (not color alone, AC-19.2). The body scrolls inside the region; no horizontal overflow at 1280x720; regions S, M, P headings visible without scrolling (AC-19.1, AC-21.1).

### 4.1 Row table

| Row type (config) | From event | Label key | Detail (parameterized) | Show when |
| --- | --- | --- | --- | --- |
| `problem_start` | `problem_started` | `rowProblemStart` | `rowProblemStartDetail` {n = problem seq, skill}. For a check or stone item the label is the same row type; detail uses the role name (4.3). | always |
| `misconception` | `misconception_detected` | `rowMisconception` | name of the misconception (catalog name); ID in `<bdi dir="ltr">` | always |
| `escalation` | `rung_transition`, `to > from` | `rowEscalation` | `rowEscalationDetail` {from, to = support-level names, reason} | always |
| `de_escalation` | `rung_transition`, `to < from` | `rowDeEscalation` | same template | always |
| `stepping_stone` | `stepping_stone` | `rowSteppingStone` | `rowSteppingStoneDetail` {reason} + outcome (4.4) | **only when `used = true`**; `used = false` is logged but never a row (ADR-0011 guardrail 5) |
| `check_question` | `check_question` | `rowCheck` (human-confirmed) | `rowCheckDetail` {level, n = attempt number, result} | always; attempt 1 and 2 are separate rows |
| `problem_closed` | `problem_closed` | `rowProblemClosed` | `rowProblemClosedDetail` {outcome}; if `skill_not_secured`, outcome text is `outcomeNotSecured` instead; role shown for check or stone (4.3) | always; last row of each problem |
| `threshold_adjustment` | `threshold_adjusted` | `rowThreshold` | `rowThresholdDetail` {parameter name, old, new, cause} | always |
| `worked_example` | `preference_stated` | `rowPreference` | `prefRow_<type>` (4.5) | always |
| `worked_example` | `mode_switch` | `rowModeSwitch` | `rowModeSwitchDetail` | on `worked_example_on` |
| `worked_example` | `worked_example_shown` | `rowExampleShown` | `rowExampleShownDetail` {skill}; no example text | always |
| `worked_example` | `followup_result` | `rowFollowup` | `rowFollowupDetail`: result, plus `rowFollowupFailCount` {n} when fail | always |
| `worked_example` | `mode_return` | `rowModeReturn` | `rowModeReturnDetail` {n = logged failure count} | always |
| `artifact_interaction` | `artifact_event`, `artifact_failed` | `rowArtifact` | template display name + ONE result label (4.6) | only the labelled outcomes in 4.6 |

Not rows: `signal`, `artifact_shown`, `artifact_event` with `kind = interaction` or `step_completed`, `stepping_stone` with `used = false`, any event outside the allow-list. There is no "4 to 1" row (F-1).

### 4.2 Ladder rows: support-level names and reasons

- Support-level names (human-confirmed, F-7): rung 1 `supportLevel_socratic`; rung 2 `supportLevel_guided`; 3a the easier question `supportLevel_easier`; 3b check `supportLevel_check`; rung 4 `supportLevel_full`. Mapping is data keyed by (rung, 3a/3b state). Never print the number.
- Reasons (`trigger_signal_ids` resolved to keys):
  - Student signals, human-confirmed (F-9): `reason_wrong_streak`, `reason_long_pause`, `reason_negative_reply`, `reason_help_request`. With the logged counter via `reasonCounter` ("{reason} ({n})"), n from the `signal` event counter at that moment, never typed text (F-3).
  - Engine-derived reasons (new strings, 4.7): `reason_followup_fail`, `reason_unaided_correct_step`, `reason_full_solution_shown`, `reason_check_wrong_first_answer`.
  - 2 to 4: the row reads "from step-by-step guidance to full solution" with the reason "after {k} guided steps, further repeated mistakes" (`reasonAfterGuidedSteps`, k = the active `min_guided_steps` of the track or preference, read from the `threshold_adjusted`-aware config, not hardcoded). If the trigger was a repeated `help_request`, use `reason_help_request` instead.
  - Multiple trigger IDs on one transition: join with a comma in the list order.
- De-escalation row (`unaided_correct_step`): "from X to Y; reason: correct step without help" (`reason_unaided_correct_step`).
- Every escalation and de-escalation row must carry at least one reason; a transition without a trigger ID is a bug (QA: "every transition explained by a logged signal").

### 4.3 Roles

For `problem_closed` and `problem_started` with `role != main` append the role label: `roleCheck` ("שאלת תרגול", reuse `supportLevel_check`) or `roleStone` (reuse `supportLevel_easier`). A worked-example follow-up is a check (role `check`); its guided close shows outcome `solved_guided` with the check label and no second check row (D-S2-03).

### 4.4 Stepping stone (D9, 3a)

One row only when used: "easier question on the same principle; reason: {reason}" with reason keys `stoneReason_step_failing`, `stoneReason_prerequisite_gap`, `stoneReason_low_confidence_pattern` (new, 4.7) and the stone outcome appended as `rowSteppingStoneOutcome` {outcome}. Outcome map (the event field `outcome`, ruling D-S11-02): `solved_alone` to `outcomeSolvedAlone`; `solved_guided` to `outcomeSolvedGuided`; `shown_solution` to `outcomeShownSolution`; `unresolved` to `outcomeUnresolved` (new). `unresolved` means the stone was posed but not solved when the ladder moved on to rung 4 (P05: the 2 to 3 stone, then 2 to 4 after the guided steps). The outcome part is mandatory on every used stone row. An outcome value outside this map is a load or test error, never a silent omission (that was the D-S11-02 defect); a stone row whose event has no `outcome` yet (stone still open, in-progress view) shows no outcome part. A skipped stone is a QA-only logged decision (D9: QA must not fail either choice) and never shown.

### 4.5 Check question (D9, 3b)

Row per `check_question` event, always (ruling D-S11-03; an event is never dropped): level (`levelEasier` or `levelEqual`), attempt number n (1 or 2) read from the event, result. Result map: `pass` (canonical `correct`) to `resultPass`; `fail` (`incorrect`) to `resultFail`; `partial` to `resultPartial` (new); `none` to `resultNotFinished` (new). Any other value is a load or test error. The attempt number is never recomputed or renumbered by the view. Engine side (ladder doc 6d): the attempt counter advances only on a final result (`pass` or `fail`), because `partial` and `none` are non-final answers (D-S5-03); a non-final check event carries the current attempt number, so the path may read "attempt 1, not finished" then "attempt 1, passed", never a gap. A `partial` or `none` event does not count toward the 2-attempt cap and does not feed `wrong_streak`. If both attempts fail, the next `problem_closed` row of the main problem says `outcomeNotSecured`. A check after a rung-4 solution is posed and logged like any other check (same divider text, no marker).

### 4.6 Artifact rows

- One row per labelled outcome: `answer_submitted` with result `correct` / `incorrect` / `partial`; `reset`; `artifact_failed`. Label map (config `result_label_map`): correct `artifactLabel_correct`, wrong `artifactLabel_wrong`, partial `artifactLabel_partial`, reset `artifactLabel_reset`, failed `artifactLabel_failed_to_render`.
- Detail = template display name (string table, from `template_id`) + the label. No attempt number, no kind, no values (ADR-0007 Amendments 3 and 4). The older `rowArtifactDetail` with "ניסיון {n}" is superseded: use a template without {n}, for example "{tool}: {result}" (key `rowArtifactDetail` text change, unverified).
- Cap: after `max_artifact_rows_per_problem` (8) rows in one problem, collapse the rest into one row "{tool}: עוד {n} אינטראקציות" (`artifactRowCollapsed`, exists). The collapsed count n is the number of suppressed labelled rows.
- Label meaning (ruling D-S10-12): the label follows the answer's correctness only. "Wrong" for a single-answer quiz item is wrong whether the student picked a distractor or typed a known-wrong answer; the misconception shows in region M and its row, not here. `partial` appears only for multi-part artifact answers.
- The existing `teacher_rows` endpoint (`quick_quiz.teacher_rows`) already projects these; slice 11 merges them into the path by `seq` instead of a separate "tool activity" block (`teacherRowsHeading` is then retired or kept only as a fallback).

### 4.7 Worked-example mode rows (D4, W15)

Shown in `seq` order exactly as events arrive; each is a distinct row type with its own label.
1. `preference_stated`: `prefRow_worked_examples` = existing `workedExamplePreferenceRow` ("התלמיד/ה ביקש/ה ללמוד כך: דוגמאות פתורות", category only). For `try_alone` and `hints_sooner` use `prefRow_try_alone` and `prefRow_hints_sooner` (new). Wording: a stated preference, never a weakness.
2. `mode_switch` (on): "כניסה למצב דוגמה פתורה".
3. `worked_example_shown`: "דוגמה פתורה לבעיה אחרת באותו עיקרון" plus skill. No example text, no numbers.
4. `followup_result`: "תוצאה: הצליח" (`resultPass` wording for `success`) or "תוצאה: לא הצליח, כשלון רצוף {n}" (n from the logged count). Data uses `success`/`fail`; map at one boundary (D-S5-03).
5. `mode_return`: "חזרה אחרי {n} כשלונות רצופים בשאלת המשך" (n from the log, equals `worked_example_return_fails`).
The single 1 to 2 `followup_fail` rung transition (logged once, after the first failed follow-up; the second failure is `mode_return`, D-S11-01) appears as a normal escalation row at its `seq` position with `reason_followup_fail`; the view never reorders or adds a second one. The badge in the header is on from row 2 until row 5.

## 5. Expected paths (QA fixtures; compare after the D-S10-12 fix)

P05 (rung 1 to 4 with a stepping stone left unresolved, then solution shown, then a check): problem start; misconception (`MC-no-flip-on-negative-multiply`); escalation socratic to guided (wrong_streak, 2); [artifact: wrong, if the number line was used]; stepping stone row (reason `step_failing`, outcome `outcomeUnresolved` "not solved", D-S11-02); escalation guided to full (after k guided steps, repeated mistakes) and `problem_closed` shown_solution; check row (attempt 1, level, result pass); de-escalation row (`unaided_correct_step`) after a correct check; problem_closed role check. Region S: solution shown 1, others 0; indicator "struggling" or as the mastery function returns for one problem at 0.0.
P08 (worked-example mode, two follow-up failures, return; ruling D-S11-01): exactly ONE escalation 1 to 2 (`followup_fail`), logged after the first failed follow-up (personas v0.6, ladder doc 6a); the second failure logs `mode_return`, not a second transition. Row sequence (the app's verified order, QA fixture): problem start; preference; mode switch; example shown; misconception; follow-up fail row (count 1); example shown; escalation socratic to guided (`reason_followup_fail`); follow-up fail row (count 2); mode return row (after 2); problem_closed role check (solved with guidance); problem start (2). Artifact rows for the quiz steps read "wrong" for both the distractor step and the typed-21 step (D-S10-12).
P07: preference, mode switch, example shown, follow-up pass, example shown, follow-up pass; no mode return row; badge on at the end.
QA asserts the row sequence from the events, not from the screen text, and a snapshot for Hebrew and English.

## 6. New strings (all `verified: false`; the human or a teacher confirms; add to `he.json`, `en.json`, `strings.meta.json`)

Human-confirmed strings already in the table and reused unchanged: `trialNotice`, `supportLevel_*`, `reason_wrong_streak`, `reason_long_pause`, `reason_negative_reply`, `reason_help_request`, `checkDividerLabel`, `workedExampleBadge`, `rowCheck`. Do not edit them. All other existing teacher-view strings stay `verified: false`.

| Key | Proposed Hebrew (unverified) | English |
| --- | --- | --- |
| `reason_followup_fail` | שאלת ההמשך לא נפתרה בלי הנחיה | The follow-up question was not solved without guidance |
| `reason_unaided_correct_step` | צעד נכון ללא עזרה | A correct step without help |
| `reason_full_solution_shown` | הוצג פתרון מלא | A full solution was shown |
| `reason_check_wrong_first_answer` | תשובה שגויה בניסיון הראשון בשאלת התרגול | Wrong first answer on the practice question |
| `reasonAfterGuidedSteps` | אחרי {k} צעדים מודרכים, טעויות חוזרות | After {k} guided steps, repeated mistakes |
| `stoneReason_step_failing` | צעד שנכשל | A failing step |
| `stoneReason_prerequisite_gap` | חסר בידע קודם | A gap in prior knowledge |
| `stoneReason_low_confidence_pattern` | תשובות מהוססות חוזרות | Repeated hesitant answers |
| `rowSteppingStoneOutcome` | תוצאה: {outcome} | Outcome: {outcome} |
| `rowThresholdDetail` | {param}: מ-{old} ל-{new}. סיבה: {cause} | {param}: from {old} to {new}. Cause: {cause} |
| `cause_track` | הקבצה | Track |
| `cause_stated_preference` | העדפה שהוצהרה | Stated preference |
| `thresholdParam_<range key>` | one key per name under config `ranges` (developer lists them; wording by the learning-designer after the list exists) | one per parameter |
| `prefRow_try_alone` | התלמיד/ה ביקש/ה ללמוד כך: לנסות לבד | The student asked to learn this way: try alone |
| `prefRow_hints_sooner` | התלמיד/ה ביקש/ה ללמוד כך: לקבל רמזים מוקדם יותר | The student asked to learn this way: hints sooner |
| `rowModeSwitchDetail` | כניסה למצב דוגמה פתורה | Entering worked-example mode |
| `rowExampleShownDetail` | דוגמה פתורה לבעיה אחרת באותו עיקרון. מיומנות: {skill} | A worked example of a different problem on the same principle. Skill: {skill} |
| `rowFollowupDetail` | תוצאה: {result} | Result: {result} |
| `rowFollowupFailCount` | כשלון רצוף {n} | Consecutive failure {n} |
| `rowModeReturnDetail` | חזרה אחרי {n} כשלונות רצופים בשאלת המשך | Returned after {n} consecutive follow-up failures |
| `rowArtifactDetail` (text change) | {tool}: {result} | {tool}: {result} |
| `summaryFootnoteHeading` | מקורות | Sources |
| `outcomeUnresolved` (D-S11-02) | לא נפתרה | Not solved |
| `resultPartial` (D-S11-03) | חלקית | Partial |
| `resultNotFinished` (D-S11-03) | לא הושלמה | Not finished |

Notes: math terms in these strings come only from the glossary via `{term:id}`; none of these is a math term. "הקבצה" is the team's track word and is not in the glossary (check with a teacher). Placeholders `{n}`, `{k}`, `{old}`, `{new}` are digits and render as LTR isolates inside the RTL sentence; the "מ-{old}" prefix attaches with a hyphen so the digit stays visually adjacent (rendering rules 2 and 5). Hebrew "מ" or "ל" prefixes in `rowEscalationDetail` attach to the support-level names ("מהדרכה צעד אחר צעד לפתרון מלא"): the names were chosen so the prefix reads correctly; do not insert a definite article.

## 7. Developer notes (what the developer must know)

- Build `TeacherViewModel` as the pure function of ADR-0011; no handle on the session beyond the event list. Add the strict-input test (an object that raises on any other attribute).
- The view needs these events in the allow-list; check each is emitted by the tutor (not only by persona scripts): `problem_started`, `rung_transition`, `signal`, `misconception_detected`, `stepping_stone`, `check_question`, `problem_closed` (with `role`), `threshold_adjusted`, `preference_stated`, `mode_switch`, `worked_example_shown`, `followup_result`, `mode_return`, `artifact_event`, `artifact_failed`. Any missing one is a blocker for its row; report instead of synthesizing from the transcript.
- Parameterized reasons read counters from the event, thresholds from the active config (track or preference aware). Never hardcode "2" or "3".
- The label and the misconception are independent (D-S10-12): region M counts only `misconception_detected`.
- Privacy test for slice 11 (minors-privacy checklist): after the session ends the view returns 410 and storage holds nothing; the view model contains no forbidden field; no analytics or third-party script on the page.
- RTL: region headings, table and notices `dir` from the UI language; IDs, versions and counts in `<bdi dir="ltr">`; English toggle mirrors per W13.

## 8. Rulings from the Slice 11 gate (cycle 33; D-S11-01 to D-S11-04)

Owner: learning-designer. Developer list; every string is `verified: false`, a design default for teacher confirmation. No new glossary term: the three new strings contain no math term (no `{term:id}`), so `glossary.yaml` is unchanged (177 terms, 0 verified). The words "partial" and "solved" are everyday wording, not glossary math terms.

1. **D-S11-01 (spec defect, line 127 fixed).** P08 has exactly one 1 to 2 (`followup_fail`); the app and data were right. Section 5 and 4.7 corrected. QA fixture = the section 5 sequence.
2. **D-S11-02.** New string `outcomeUnresolved` (he "לא נפתרה", en "Not solved"). Applies whenever the stone event has `outcome: "unresolved"`. Stone row reads "easier question on the same principle; reason: {reason}. Outcome: not solved". Unmapped outcome = error, not omission. Flip the strict xfail `test_gap_unresolved_stone_outcome_is_shown`.
3. **D-S11-03.** One row for every `check_question` event. Results: pass, fail, `resultPartial`, `resultNotFinished`. No renumbering by the view; the engine advances the attempt number only on pass or fail (non-final events reuse the current number and do not count toward the 2-attempt cap). Flip the strict xfail.
4. **D-S11-04.** Mastery precedence, first match wins: (1) `not_secured` if any flagged close of the skill (any role) has no later main problem `solved_alone`; (2) `new` if no main problem of the skill is closed; (3) `struggling` if mean of the last 3 main scores <= `struggling_at` (0.34); (4) `mastered` if mean >= `mastered_at` (0.75) and main closes >= `min_problems_for_mastered` (2); (5) `in_progress`. Invariant (test): "Not secured: yes" if and only if indicator `not_secured`. Consequence: a skill whose only flagged close is a non-main close shows `not_secured`, not `new` (the cap check moves before the empty-list check). The cap lifts only by a later main `solved_alone`. Struggling and mastered cannot both match. Flip the strict xfail.

## 9. Open items

- Teacher to confirm all new Hebrew in section 6 and the existing unverified teacher-view strings (human content review D6).
- `thresholdParam_*` names: developer lists the config `ranges` keys, then wording is added.
- D-11 guardrail redirect event: still not in the allow-list, so the view shows nothing for it (ADR-0011 guardrail 9); unchanged.
- Cross-session or class view: not part of slice 11 (ADR-0011 guardrails 6 and 7).
