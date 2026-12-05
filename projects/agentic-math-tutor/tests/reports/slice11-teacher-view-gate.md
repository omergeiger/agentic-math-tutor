# Slice 11 gate: full teacher view (cycle 32)

Date: 2026-12-05. Scope: teacher view (`GET /api/sessions/{sid}/teacher-view`, `teacher/view_model.py`, `TeacherView.tsx`), D-S10-12 (quiz label follows correctness) and D-S10-11 (chat not squeezed by the panel). Skills applied: `loop-plugin:qa-release-gate`, `minors-privacy`, `hebrew-math-rtl`, `escalation-ladder`. Mock provider only, no real model calls, synthetic personas P05, P07, P08 only. No app source, steering or framework file edited; nothing committed or pushed.

## Verdict: PASS for slice 11 (no blocking or major defect). Five minor defects, owners below.

D-S10-11 and D-S10-12 are verified fixed. G9 passes for the three persona sessions.

## Gate items (slice scope)

| # | Result | Notes / evidence |
| --- | --- | --- |
| G1 | PASS | `make check` run twice this cycle (start, and after the QA additions): `check: OK`. Backend pytest 323 passed; frontend vitest 440 passed (13 files); QA suites 316 passed, 3 strict xfail (the pinned gaps below); ruff, format, mypy, prettier, eslint, secret scan pass. CI still not installed (carried, devops). |
| G3 | PASS | `tests/evals` all pass (all personas, mock). New `test_slice11_teacher_view_qa.py`: path row order per persona. P05 path shows 1 to 2 (wrong_streak, 2), 2 to 3 stone, 2 to 4 only after 3 guided steps (text "after 3 guided steps, repeated mistakes"), 4 to 3 (full solution), main closed `shown_solution`, 3 to 1 (unaided correct step), check pass; no rung 4 before the entry conditions. P08 never reaches rung 4. P07 never escalates. |
| G5 | PASS | grep of `app/backend/src` and `app/frontend/src` for skill, misconception and problem IDs: no curriculum content (only a comment in `MathText.tsx`). Skill, misconception and template names reach the view only through the catalog. |
| G6 | PASS | `tests/terminology` 6 passed. Served glossary v0.8: 177 terms, 0 verified, all 177 unverified (informational). All teacher-view Hebrew read; no Hebrew math term outside the glossary (names come from the catalog; "הקבצה" is glossary). Test pin fixed (D-S11-05). |
| G7 | PASS (teacher view, chat beside it) | Real Chromium 1280x720, he (RTL) and en (LTR): panel `dir`/`lang` follow the language; every ID and number in `<bdi dir="ltr">` (4 to 10 per view); misconception ID isolated; no horizontal overflow in the panel or the page; chat composer 794 px wide, panel 486 px (38 percent) in both directions; last chat bubble readable; math in the Hebrew chat bubble beside the panel verified in DOM x-order (`x = -4`, `-2 * (-4) = 8 > 6` left to right). Screenshots in `tests/reports/slice11-screenshots/`. Narrow (mobile) width not run in this slice: the CSS has a full-overlay rule under 900 px; unverified. |
| G9 | PASS | Summary (counts, not-secured, one text mastery state, source badge and footnote), misconceptions (name, ID, skill, count) and the teaching path with escalations present and correct for P05, P07, P08 in he and en. Row-type sequences asserted exactly (see below). In-progress: only the notice, no regions, no counts. After End: view gone from the DOM and `/teacher-view` returns 410. |
| G10 | PASS | See privacy below. |
| G11 | PASS | Mock provider, no secrets, secret scan pass. |
| G2, G4, G8, G12, G13, G14 | N/A | Not in slice scope. |

## Task results

### 1. `make check`: PASS (twice, see G1).

### 2. Browser script updated
`tests/e2e/slice10_g8_browser.mjs` moved from the removed `teacher-toggle` rows test ids (`teacher-rows`, `teacher-row`) to the new view: mid-session `teacher-notice` and no regions; panel `dir`/`lang`; chat not squeezed; after step 4 two `artifact_interaction` path rows, both "Wrong" (D-S10-12), no "Partial" anywhere, no answer or sentinel text; regions S, M present. 52 PASS, 0 FAIL (he and en). Behaviour change to note: mid-session artifact rows are no longer visible (W8a notice only); they appear once a problem closes.

New `tests/e2e/slice11_teacher_view_browser.mjs`: P05 (9 turns), P07 (3), P08 (4), he and en, 147 PASS, 0 FAIL. Checks per run: in-progress notice at turn 2 (P05); header (persona code, synthetic mark, worked-example badge only for P07); region S one row with source badge and footnote; region M count; path row types in exact order; row numbers 1..n; no rung numbers, signal IDs, event names, feelings, scores, percent or unresolved keys on screen; no stray English words in the Hebrew panel; teacher-view requests are GET with only `?lang=`; responses 200, `no-store`, no sentinel, session ID, clock or answer fields; storage, cookies, IndexedDB empty; console clean; End leads to no teacher view and 410.

Exact path sequences (identical in he and en):
- P05: problem_start, misconception, escalation (socratic to guided, wrong_streak 2), escalation (guided to easier, wrong_streak 2), stepping_stone, escalation (guided to full, after 3 guided steps), de_escalation (full to check, full solution shown), problem_closed (solution shown), de_escalation (check to socratic, unaided correct step), check_question (easier, attempt 1, pass). Summary: solution shown 1, indicator struggling.
- P07: problem_start, preference, mode_switch, example_shown, followup (pass), example_shown, followup (pass). Badge shown, no misconception, source badge "unverified" (grade 7).
- P08: problem_start, preference, mode_switch, example_shown, misconception, followup (fail 1), example_shown, escalation (socratic to guided, follow-up not solved alone), followup (fail 2), mode_return (after 2), problem_closed (solved with guidance, practice question), problem_start (2). Summary all zero, indicator new (the guided close is a check, not a main problem, by design).

### 3. Quiz `partial` and chat squeeze
- D-S10-12 verified fixed: P08 quiz steps 1 and 2 both read "Wrong" in the teacher path (he and en); no `artifactLabel_partial` in any view; API view payloads carry no `result_label` key and no forbidden field.
- D-S10-11 verified fixed: see G7. Note the existing `slice1` e2e is not affected (not re-run beyond `make check`).

### 4. Privacy (minors-privacy)
- View payload for 6 persona sessions (3 personas x 2 languages) after turns with a sentinel containing a name and a phone number: no sentinel, no session ID, no clock or timestamp, no key from `artifact_events.forbidden_fields`; counts, enums, catalog names and IDs only.
- Live server run with DEBUG root logger to a file (all runs of this cycle, about 170 lines): 0 hits for the sentinel, the phone number, the name, any 32-hex ID, any IP, any problem or formula text; no Hebrew text at all; lines are event types and coded fields (`turn lang n`, `session_created grade lang scripted_persona track`, `artifact_answer result`, `session_ended`). The teacher-view route logs nothing.
- Browser: same-origin requests only, no storage, no cookies, no IndexedDB, console clean.
- Session lifecycle: unknown or ended session returns 410; a bad `lang` gives a 422 body without the input (loc and type only); distinct 32-char random IDs per session.
- Observation (not a defect): `/teacher-view` ignores unknown query parameters (200) and does not echo them.

### 5. Developer-reported gaps, classified

| ID | Severity | Gap | Finding and owner |
| --- | --- | --- | --- |
| D-S11-01 | minor | P08 logs one transition, not two | Spec defect, not an app defect. `docs/pedagogy/teacher-view-spec.md` line 127 lists two escalations 1 to 2 for P08; personas v0.6 and ladder doc section 6a log exactly one (1 to 2, `followup_fail`, after the first failed follow-up), and the app matches the data. Owner: learning-designer, correct line 127 (and the P08 example in the wireframes if it repeats it). |
| D-S11-02 | minor | P05 unresolved stone outcome has no string | Confirmed: the P05 event is `stepping_stone {used: true, outcome: "unresolved"}`; the view drops the outcome part, so the row ends after the reason ("Easier question on the same principle; reason: A failing step"), while the spec says the row carries the outcome. P05 is the main escalation demo, so the omission is visible. Pinned by strict xfail `test_gap_unresolved_stone_outcome_is_shown`. Owner: learning-designer adds `outcomeUnresolved` (he, en) and states when it applies (stone not solved, ladder went on to rung 4); developer maps it. |
| D-S11-03 | minor | check_question partial/none yields no row | Confirmed: `on_check` returns on any result other than pass or fail, so a skipped attempt leaves a gap in attempt numbers (the next row reads attempt 2 with no attempt 1). Not reachable in the mock scenarios today (quiz no longer emits partial). Pinned by strict xfail. Owner: learning-designer rules the behaviour (row with a neutral "not finished" string, or renumber); developer implements. |
| D-S11-04 | minor | mastery precedence | Confirmed: `mastery_state` returns `new` for an empty main-outcome list before it applies the `skill_not_secured_cap`, so a skill whose only flagged close is a non-main close shows "Not secured: yes" with indicator "new". The order not-secured over struggling and mastered is right per `skill_not_secured_cap`, but the spec does not say where `new` sits. Not reachable in the persona scripts. Pinned by strict xfail. Owner: learning-designer states the precedence (proposed: not_secured, then new, struggling, in_progress, mastered); developer aligns. |
| D-S11-05 | minor, fixed by QA | Terminology tests pinned to curriculum v0.7 while v0.8 is served | The glossary files differ only in the version line, so no false result, but the gate evidence was stale. `tests/terminology/test_slice1_glossary.py` now follows `PINNED_CURRICULUM_VERSION`. |
| D-S11-06 | minor | `TeacherView.tsx` has no unit test | vitest coverage of `TeacherView.tsx` is 0 percent (only the e2e covers it); `src/components` coverage drops to 40 percent. The thresholds in `make check` still pass. Owner: developer adds a vitest for he and en rendering, the in-progress notice, the 410 state and `bdi` isolation. |

## Open items and carried
- CI not installed (carried, devops). `deploy/RUNBOOK.md` (G13) not in scope.
- Mobile width for the teacher view (full-overlay rule under 900 px) not checked in a browser; add to the next rendering pass.
- The Hebrew teacher strings are design defaults, English all unverified, glossary 177 unverified (informational); mastery wording ("מתקשה" / "Struggling") is a proposed indicator pending teacher confirmation.
- `tests/TEST_PLAN.md` has a new slice 11 section.

## Files
- `tests/e2e/slice11_teacher_view_browser.mjs` (new), `tests/e2e/slice10_g8_browser.mjs` (updated), `tests/evals/test_slice11_teacher_view_qa.py` (new), `tests/terminology/test_slice1_glossary.py` (version pin), `tests/reports/slice11-screenshots/` (8 PNG).
- Run the live checks: `python tests/e2e/slice10_g8_server.py <port> app/frontend/dist <log>` (from `app/backend/.venv`), then `BASE=http://127.0.0.1:<port> node tests/e2e/slice11_teacher_view_browser.mjs`.

## Recommendation
Advance: slice 11 can be marked done. Learning-designer: D-S11-01 to D-S11-04 rulings. Developer: D-S11-02 to D-S11-04 once ruled, D-S11-06 now.
