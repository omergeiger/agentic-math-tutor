# Slice 2 gate - tutor agent and escalation ladder on the mock provider - 2026-12-04

Scope: slice-level application of `loop-plugin:qa-release-gate` (items the slice owns), plus `escalation-ladder`, `minors-privacy`, `hebrew-math-rtl`.
Build: working tree on branch `domain/agentic-math-tutor` (uncommitted), curriculum pinned v0.5, mock provider only.

Result (first run): **FAIL** (one blocking item, G6). Superseded by the re-run below: **PASS** (cycle 20). Slice 2 is otherwise sound; the fix is small data edits. Not a Slice 2 stopper for the ladder logic, but G6 is blocking at the release gate, so the orchestrator should schedule D-S2-01 before the gate.
Blocking failures: G6 (D-S2-01).

## Evidence of this run

- `make check`: OK. Backend 59 passed, 99 percent coverage (tutor package 100 percent). Frontend 8 files, 381 tests passed, 96.8 percent statements.
- QA suites: `tests/evals` + `tests/terminology` + `tests/privacy`: 107 passed, 9 xfailed (each xfail is an open defect below).
- `tests/scripts/mock_scenarios_check.py`: PASS, 9 scenarios, 41 steps, 0 warnings.
- Live checks: `python -m amt` with `AMT_HOST=0.0.0.0` and with `WEB_CONCURRENCY=2` refuse to start; extra CLI args refused (rc 2). Bare `uvicorn --host 0.0.0.0` (bypassing the launcher) listens on `*` but returns 403 to the LAN address (10.100.102.13) and 200 to 127.0.0.1. Automated as a real-socket test.
- Secret scan of the project tree (excluding node_modules, .venv, dist): clean. No `.env` file present.
- New test file: `tests/evals/test_slice2_pedagogy_eval.py` (the pedagogy eval over all 9 personas, he and en).

## Verification of the requested points

| Point | Result | Evidence |
| --- | --- | --- |
| No full solution before rung 4 except explicit D4 | PASS | QA-written final-answer oracle per persona, 9 personas x 2 languages, no leak in any pre-rung-4 bubble or in the openings; solution-revealing artifact modes only at rung 4 or in D4 steps; P03, P09 (help_request) and the others never reach rung 4; P05 reaches rung 4 only after 3 guided steps, an unresolved stepping stone and a wrong_streak trigger. Gap: load-time validation does not enforce those entry conditions (D-S2-06). |
| Post-success check always happens and is last | PASS with one exception | Every close in P01-P07, P09 and P05's full solution ends with a `check_question` bubble behind the C-9 divider, the answer is recorded as a `check_question` event with level easier or equal, nothing follows it, script end invents nothing. Exception: P08 (D-S2-03). |
| Events carry no message content | PASS | Canary text (name, phone, email) sent on every turn: absent from events, session repr, logs (DEBUG), stdout, stderr. Every event name and field is in the ladder-config allow-list; every value is a number, bool, null or a coded token; no Hebrew letters or whitespace in any value. Events endpoint 410 after end, `no-store`. |
| Stepping-stone choice and reason logged | PASS | P05: `used true, step_failing, unresolved`; P06: `used false, not_used, skipped`; no other persona logs one; codes come from ladder-config; the stone is its own bubble kind at rung 3 and the student returns to rung 2 at the stopped step. |
| D4 events logged | PASS (timing defect D-S2-08) | P07 and P08: `preference_stated` before `mode_switch` before `worked_example_shown`; follow-up results with counters 0,0 (P07) and 1,2 (P08); `mode_return` only at the second consecutive fail; no D4 event for any other persona (help_request never starts D4). |
| Loopback enforced on 0.0.0.0 bind | PASS | See live checks. Defense-in-depth middleware closes http and websocket for non-loopback clients. |
| AI disclosure shown | PASS | Strip rendered for every session (vitest: Hebrew and English strings, plus the scripted line); strings name AI, "not a person", "written in advance". Note: shown only once a session exists (not on the start screen), which is acceptable because no tutor text exists before that. |

## Previous defects

| ID | Status | Evidence |
| --- | --- | --- |
| D-S1-01 loopback and single worker | **CLOSED** | Config refuses non-loopback host and workers != 1; launcher passes locked values and refuses arguments; middleware refuses LAN clients even on a wide bind (real-socket test). Residual: D-S2-07 (messy refusal) and D-S2-10 (bare uvicorn access log). |
| D-S1-02 leave-page warning | CLOSED | `beforeunload` handler in `TutorChat.tsx`, vitest covered. |
| D-S1-03 glossary words | **NOT CLOSED, reopened as D-S2-01 (major, blocks G6)** | The three words from the default script (אגפים, לבודד, מחסרים) are gone from the default script, but `מחסרים` is back in the P02 script (`mock_replies.yaml` line 127) and `לבודד` in P05 (line 256), both typed inline. `הסכום` is typed inline in P08 (line 439) although `sum` is a glossary term. |
| D-S1-04 no-store | CLOSED | Session create, personas and events carry `Cache-Control: no-store` (tests). |
| D-S1-07 pinned v0.5 | CLOSED | `PINNED_CURRICULUM_VERSION = "0.5"`; loader and `gen-terms.mjs` pinned; test asserts it. |
| D-S1-03a AI disclosure | CLOSED (strip present) | See point above. |

## Gate items (slice level)

| # | Result | Notes / evidence |
| --- | --- | --- |
| G1 | PASS (local) / CI N/A | `make check` green this run. CI is authored but not installed, so "CI green on the build commit" cannot be evidenced; carried. |
| G2 | N/A for this slice | Slice 2 rows added to TEST_PLAN.md; full AC traceability is a release-gate task. |
| G3 | PASS with caveats | See D-S2-03 to D-S2-05, D-S2-09. The mock proves script conformance; the transitions are data, not an engine. |
| G4 | PASS (observable) | Grade and track come from the persona; basic personas get scaffolds (number line, stepping stone), P04 (advanced) gets in-range threshold adjustments with cause. Engine thresholds are identical per track until OQ-12. |
| G5 | PASS | Terminology suite: no curriculum content hardcoded in backend or frontend code; every `{term:}` and `{item:}` placeholder resolves in both languages. |
| G6 | **FAIL (blocking)** | D-S2-01. |
| G7 | PASS for what exists | Vitest covers the divider, multi-bubble streaming and per-bubble `dir`; no persona UI yet, so no browser run of a persona session (picker is a later slice). Minor rendering data defect D-S2-11. |
| G8, G9 | N/A | Artifacts and teacher view are later slices. Events feeding the teacher view are verified (see D-S2-04, 05, 08 for gaps that will show up there). |
| G10 | PASS | Content-free events and logs, in-memory store, random session ids, nothing written to disk (existing slice-1 privacy suite re-run: pass). |
| G11 | PASS | Mock provider only, no secrets in the tree. |
| G12, G13, G14 | N/A | Not in this slice. |

## Unverified glossary terms

170 terms, all `verified: false` (informational, unchanged since v0.5). Human or teacher confirmation is still pending for all of them; the persona-negative-reply list is also unverified.

## Defects

- D-S2-01 [major, blocks G6] Hebrew math words typed inline outside the glossary in persona scripts (reopens D-S1-03). Repro: `grep -n "מחסרים\|לבודד\|הסכום" app/backend/data/mock_replies.yaml` gives lines 127 (P02 step 3), 256 (P05 step 2), 439 (P08 step 2); P02 he turn 3 shows "כשמחסרים $3$", P05 he turn 2 shows "כדי לבודד את $x$". Fix: add glossary entries (unverified, with source) or rephrase using existing terms (חיסור/סכום via `{term:}`). `mock_scenarios_check.py` passes because it matches only whole words, not the prefixed forms (ה, כש, ל). Test: `test_persona_scripts_type_no_math_words_outside_the_glossary` (xfail strict).
- D-S2-02 [major] The new problem after a D4 return is never logged. P08 seq 4 expects `problem_started`; `TutorAgent._apply` skips every `problem_started` ("logged once by open()") and `problem_seq` never increments. Teacher view would show no problem boundary. Repro: replay P08 and read events after turn 4: one `problem_started` only. Test: `test_p08_return_logs_a_new_problem_started`.
- D-S2-03 [major, needs a pedagogy decision] P08 turn 4 logs `problem_closed solved_guided` and the tutor replies with the "return to the original question" and no check question, which breaks "post-success check always happens" (D9 3b requires a check after solved_guided; ladder-config `failing_followup_completed_via: normal_ladder` is silent on whether a check follows). Repro: P08 he/en turn 4. Test: `test_p08_guided_close_is_followed_by_a_check`. Owner: learning-designer to rule, then developer.
- D-S2-04 [minor] P08 logs an escalation 1 to 2 with `trigger_signal_ids: []` after the first failed follow-up. No signal explains it, so the teaching path cannot justify it; also P08 turn 2 holds rung 2 while still in D4 mode. Test: `test_p08_escalation_has_a_trigger`.
- D-S2-05 [minor] After a full solution the log shows no `4 to 3` transition. Protocol says 4 to 3 "always, immediately"; the engine logs `4 to 1` with empty triggers one turn later, when the student answers the check (docs say 4 to 3b, config says the check starts at rung 1; the three disagree). All de-escalations (P02, P03, P05, P06, P08) also have empty `trigger_signal_ids`. Test: `test_p05_logs_rung_4_to_3_immediately_after_the_solution`.
- D-S2-06 [minor] Load-time validation allows a rung 4 jump that skips the entry conditions (min guided steps, further wrong_streak, stone unresolved). Only the ladder order is enforced. Repro: set P03 step 4 `rung_after: 4` in a copy of `mock_replies.yaml`; `ScenarioBook` loads it. Test: `test_loader_rejects_a_rung_four_jump_without_entry_conditions`.
- D-S2-07 [minor] `python -m amt` with an unsafe config dies with a traceback and rc 1 instead of the clean "refusing to start" message with rc 2, because `amt.main` builds the app at import time (`app = _default_app()`) before `main()` runs. The lock holds (nothing starts); the clean path is unreachable except under test monkeypatching. Repro: `AMT_HOST=0.0.0.0 python -m amt`. Test: `test_launcher_refusal_is_a_clean_message`.
- D-S2-08 [minor] `worked_example_shown` (seq 2) is logged one turn after the second example is shown (P07 and P08, turn 2 reply shows example 2, event arrives with turn 3). A teacher view read mid-session lags the chat. The persona file places the event at seq 3, so the file and the script disagree; learning-designer and developer align. Test: `test_d4_worked_example_event_is_logged_in_the_turn_it_is_shown`.
- D-S2-09 [major for the live slice, not blocking the mock] The tutor never reads student text or computes signals: the reply and every logged event come from the persona script (events are copied from the persona file's own `expect` list, so the eval compares the file with itself for events). Any input, for example `x`, gets "Correct, x = 7". The rung, thresholds from `ladder-config`, `wrong_streak` counters and the answer checker are not implemented, so the ladder is not unit-testable as an engine as the escalation-ladder skill requires. Acceptable for a scripted demo (stated in the module docstring) but a presenter typing anything off-script will see false praise. Recommendation: build the engine with the live provider slice; until then the demo script must keep the student turns on-script or the UI must show them. Re-run `tests/evals` against the engine.
- D-S2-10 [minor] Starting the app with bare `uvicorn` (not the launcher) leaves the access log on, so request paths with session ids are logged (`POST /api/sessions/<sid>/turns`). Content is not logged. The launcher disables it. Repro: `uvicorn --factory amt.main:create_app` then any request. Fix: configure the access logger off inside `create_app`.
- D-S2-11 [minor] English UI shows glossary disambiguation notes as text: "the sign (of a number or term) of the inequality", "height (altitude)", "base (of a triangle or cylinder)"; and the P09 problem statement has a raw `cm^2` outside math (`$10$ cm^2`, also in its check), while other items use `cm$^2$`. Repro: P05 en turn 3, P06 en turn 1, P09 en opening. Fix: use a display form without the note, and wrap the unit in math.

## Recommendation

Return only the G6 item to Build (D-S2-01, a data edit), together with D-S2-02 and the D-S2-03 ruling. Slice 2 can then be marked done; the minor items can ride along. Carry D-S2-09 as the main risk into the live-provider slice. Slice 2 introduces no privacy defect.

## Notes for the orchestrator

- `make check` does not run `tests/evals`, `tests/terminology` or `tests/privacy` (they live outside `app/backend`). Consider adding them to a Makefile target (devops) so CI runs them; the exact command is in TEST_PLAN.md.
- The nine strict xfails flip red when the matching defect is fixed, so the developer must delete the marker in the same change.


---

# Re-run - cycle 20 (2026-12-04)

Result: **PASS** (Slice 2, tutor ladder on the mock provider). Blocking failures: none. Remaining defects: 1 major-for-live (D-S2-09, carried by design), 3 minor/new (D-S2-12, 13, 14).

## Evidence of this run

- `make check`: **OK**, run by QA. Backend 71 passed (99 percent coverage), frontend 381 passed (96.8 percent), QA suites (`tests/evals`, `tests/terminology`, `tests/privacy`) **138 passed, 0 xfailed**, pre-commit all hooks passed. `make check` now runs the QA suites and pre-commit (Makefile `qa-suites`, `precommit`), which closes last run's note to the orchestrator.
- xfail removals are genuine: all 9 markers deleted in `test_slice2_pedagogy_eval.py` (grep finds no xfail left); each assertion was kept or tightened, not weakened, except D-S2-03 (below). Each defect was also re-reproduced by hand, not through the test.

## Defect closure (independently verified)

| ID | Status | Independent evidence |
| --- | --- | --- |
| D-S2-01 | CLOSED (see D-S2-12) | `grep` for מחסרים, לבודד, הסכום in `mock_replies.yaml`: no hit. Prefixed-form regex over the data file: no hit. Rendered all 9 personas in Hebrew and compared every word with the glossary (prefix-aware): הסכום now comes from `ה{term:sum}`. The test regex covers prefixes (ו, כש, מש, ש, ב, כ, ל, מ, ה). |
| D-S2-02 | CLOSED | Replay P08: `problem_started` problem_seq 2 logged at turn 4 after `problem_closed`. |
| D-S2-03 | CLOSED by ruling (see D-S2-13) | Ruling in `docs/pedagogy/escalation-ladder.md` section 5 and 8: the failing follow-up is itself the 3b check, so its guided close has no second check. P08 turn 4 returns to the original question. The test now asserts the absence of a check for that one close. Full solutions and all main-problem solves still end with a check (D9 check-after-solve re-run: P01-P07, P09 and P05's rung-4 close all end with a `check_question` behind the divider, nothing after it). |
| D-S2-04 | CLOSED | P08 `1 to 2` now carries `followup_fail`. See D-S2-13 for the id. |
| D-S2-05 | CLOSED | P05: `2 to 4 [wrong_streak]`, `4 to 3 [full_solution_shown]` in the same turn, `3 to 1 [unaided_correct_step]` when the check is answered. Every de-escalation in P02, P03, P06, P08 has a trigger. |
| D-S2-06 | CLOSED | Mutation: P03 step 4 forced to rung 4 is rejected with "rung 4 after 1 guided steps, 3 required". The test only asserts `Exception`, which is weak (minor, D-S2-14). Entry also needs a wrong_streak/help_request trigger and no unresolved-stone violation. |
| D-S2-07 | CLOSED | `AMT_HOST=0.0.0.0 python -m amt` prints "amt: refusing to start: AMT_HOST must be a loopback address in the demo build", rc 2, no traceback. |
| D-S2-08 | CLOSED | P07 turn 2: `worked_example_shown` (seq 2) is in the events of the turn that shows example 2. |
| D-S2-10 | CLOSED | Started bare `uvicorn --factory amt.main:create_app`, one POST: the log has only the 4 startup lines, no request line. |
| D-S2-11 | CLOSED | English render of all 9 personas: no parenthetical glossary notes, no raw `cm^2` outside math. |
| D-S2-09 | OPEN (carried) | Tutor still replays the script and never reads student text. By design for the mock demo; the main risk for the live-provider slice. |

## Other requested checks

- G6 prefixed forms: pass for the deny-list and glossary terms (see D-S2-12 for the residual class). `mock_scenarios_check.py` now matches prefixed forms.
- D4 events: order `preference_stated`, `mode_switch`, `worked_example_shown`, follow-up results with counters 0,0 (P07) and 1,2 (P08), `mode_return` only on the second consecutive fail; no D4 events for other personas.
- Privacy: content-free events and logs re-verified by the canary tests (in the 138); `closed_problems` in state stores only outcome and role; uvicorn access log off even without the launcher; no secrets.
- Loopback: refusal on 0.0.0.0 (rc 2), single-worker lock and the LAN-403 real-socket test pass.

## Judgement of the developer's workarounds

1. Check-role kept in session state only (not in events): acceptable for privacy and the allow-list, but it is a real problem for the teacher view and mastery. The event log shows `problem_closed solved_guided` for P08 with no role, so any consumer that reads events (teacher view, a later planner) will count the follow-up as a main problem, which the ladder-config rule `counts_problem_roles: [main]` forbids. `TutorAgent.mastery_closed` has no caller yet (verified: P08 gives 0 counted, P05 1, P02 1, but only inside state). See D-S2-13. Fix by adding a coded `role` field to `problem_closed` in the next ladder-config version, or by having the teacher view read the role from state.
2. New trigger ids not listed in ladder-config: not acceptable as is. `unaided_correct_step`, `full_solution_shown` (agent constants) and `followup_fail` (script) are outside `ladder-config signals` (wrong_streak, long_pause_s, negative_reply, help_request). The load-time validator accepts any string: mutation with `bogus` or `made_up_signal` as a trigger loads fine, and the E4 eval compares only escalations against the config. A typo or a leaked free-text value would pass the schema (tokens are not content-checked beyond the event allow-list). See D-S2-14.

## Gate items (re-run)

| # | Result | Notes |
| --- | --- | --- |
| G1 | PASS (local) / CI N/A | `make check` OK this run; CI not installed yet. |
| G3 | PASS with caveat | See D-S2-13 (reinforcement after rung 2 has one ruled exception) and D-S2-09. |
| G4 | PASS | Unchanged. |
| G5 | PASS | Terminology suite green. |
| G6 | PASS | Blocking item now passes for scripts; unverified term count still 170 (informational). D-S2-12 listed. |
| G7 | PASS for what exists | Unchanged. |
| G10 | PASS | See above. |
| G11 | PASS | Mock only, secret scan hook passed. |
| G2, G8, G9, G12-G14 | N/A | Later slices or release gate. |

## New or remaining defects

- D-S2-09 [major for live slice, not blocking mock] Tutor does not read student text, no engine for signals or checker (unchanged).
- D-S2-12 [minor] G6 relies on a deny-list. Hebrew operation verbs and math words typed inline remain that are not glossary terms: מחלקים/כשמחלקים (lines 256, 263, 284, 300), מכפילים, כופלים (line 374), מוציאים, מתהפך, עיקרון (line 277). Same class as מחסרים, which was ruled a defect. Repro: `grep -n "מחלקים\|מכפילים\|כופלים\|מתהפך" app/backend/data/mock_replies.yaml`. Fix: learning-designer decides whether operation verbs are exempt (then say so in the skill) or adds glossary entries (unverified), and a pattern/stem check instead of a deny-list. The doc section 9 itself admits this limit.
- D-S2-13 [minor] P08 follow-up role is not in the event stream (above); also the G3 wording "reinforcement after rungs 2 and 4" has an undocumented exception in the skill and in ladder-config (`failing_followup_completed_via` is silent). The ruling lives in the doc and in QA's `CLOSING_TURN_EXCEPT`. Ask the learning-designer to put the exception and the role in ladder-config v0.6.
- D-S2-14 [minor] Trigger ids are not validated against ladder-config signals at load; engine-made ids (`unaided_correct_step`, `full_solution_shown`, `followup_fail`) are undeclared; the 2 to 3 stepping-stone escalation logs empty triggers (P05) and the D-S2-06 test asserts only `Exception`. Fix: declare these ids in a `signals_engine`/`transition_reasons` list in ladder-config and validate trigger ids against it; QA will tighten the tests when it lands. Also note 3 to 1 on check answer is labelled `unaided_correct_step` while config says `one_rung_lower`; 3b is a pseudo-rung, align the docs.

## Recommendation

Advance. Slice 2 is done on the mock provider. Ride-alongs for the next config version: D-S2-12, 13, 14. D-S2-09 is the main risk for the live provider slice.
