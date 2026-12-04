# Slice 2 gate - tutor agent and escalation ladder on the mock provider - 2026-12-04

Scope: slice-level application of `loop-plugin:qa-release-gate` (items the slice owns), plus `escalation-ladder`, `minors-privacy`, `hebrew-math-rtl`.
Build: working tree on branch `domain/agentic-math-tutor` (uncommitted), curriculum pinned v0.5, mock provider only.

Result: **FAIL** (one blocking item, G6). Slice 2 is otherwise sound; the fix is small data edits. Not a Slice 2 stopper for the ladder logic, but G6 is blocking at the release gate, so the orchestrator should schedule D-S2-01 before the gate.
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
