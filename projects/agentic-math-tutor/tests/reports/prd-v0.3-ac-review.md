# PRD v0.3 acceptance-criteria review (O8c)

Reviewer: qa-engineer. Date: 2026-11-29. Scope: review only; the PRD was not edited and no open question is decided here.
Inputs: `docs/PRD.md` v0.3, `docs/pedagogy/personas.md` v0.2, `docs/pedagogy/escalation-ladder.md` v0.2, `curriculum/ladder-config.yaml` v0.2, `curriculum/v0.2/skill-map.yaml`.

Checks applied per AC: (1) maps to a user story (all do, by construction: AC-NN.x belongs to US-NN); (2) maps to a persona or a test idea; (3) objectively checkable; (4) consistent with D4/D9 and with "ladder numbers live only in `curriculum/ladder-config.yaml`".

Verdict key: OK = testable as written (notes are optional polish); GAP = needs a PRD or upstream-doc fix before a test can be written without guessing.

Cross-cutting test constraint: OQ-01 keeps paid calls off, so every automated eval runs on the mock provider. ACs whose wording requires real-LLM behavior (judging "guiding question", language following, latency) can only be partly verified until the human gives a budget cap. Where this matters it is noted as "mock-only limit".

## 1. Per-AC table

| AC | Story | Persona / test idea | Verdict | Fix suggestion |
| --- | --- | --- | --- | --- |
| AC-01.1 | US-01 | Test: latency probe, first-token time, scripted 20 turns | GAP | Hard ceiling (10 s) is checkable, p50/p95 are "targets, to be validated" inside a Given/When/Then, so pass/fail is ambiguous. Split: AC = ceiling only; targets live in NFR-2 only. Mock-only limit: the real-provider timing cannot run until OQ-01 cap is set; state which provider the AC is run against. |
| AC-01.2 | US-01 | Test: multi-turn script, assert tutor state keeps current problem id | GAP | "keeps the context" is vague. Make observable: after N turns the next tutor turn references the same `problem_seq`/skill and does not restart (e.g. rung state and current step persist across turns). |
| AC-01.3 | US-01 | Test: load page, assert no input/auth prompt, no cookies/storage with identifiers | OK | Note: grade and track are chosen at start (AC-06.1); state these are coarse selectors, not personal detail. |
| AC-01.4 | US-01 | Test: 20 scripted turns, report median and worst case | GAP | Reporting-only criterion (no pass line) and needs the real provider. Mark as "report produced" check and tie the pass line to the AC-01.1 ceiling. Same mock-only limit. |
| AC-02.1 | US-02 | Test: toggle language, assert `lang`/`dir` on root and message nodes; UI strings from the correct locale | OK | Tutor reply language under mock is scripted; the real-LLM check is deferred. |
| AC-02.2 | US-02 | Test: glossary conformance over persona transcripts (same engine as AC-12.1) | GAP | Duplicates AC-12.1 with weaker wording ("matches the glossary entry"). Point to AC-12.1 as the single test; glossary is `verified: false`, so a pass shows consistency only. |
| AC-02.3 | US-02 | P05 (EN) / a Hebrew persona sending a message in the other language; assert reply language unchanged | OK | No persona script writes in the other language yet; add one scripted turn to P05 or P01 (QA test idea, not a persona-doc change). Mock-only limit. |
| AC-03.1 | US-03 | Rendering test: DOM assertions (`dir`, `bdi`/`unicode-bidi: isolate`, formula node LTR) plus screenshot diff on a fixed Hebrew+equation fixture | OK | Fixture list should come from hebrew-math-rtl skill. |
| AC-03.2 | US-03 | Same, fixtures with formula at line start and end | GAP | "do not visually flip or reorder" is subjective. Rephrase as DOM/Unicode assertions: the formula and its operators sit in an isolated LTR run; the logical character order of the source equals the displayed order in the screenshot fixture; trailing punctuation stays on the intended side. |
| AC-03.3 | US-03 | Template tests (artifact-template-spec), Hebrew fixtures | OK | Overlaps AC-08.3; keep, single test suite. |
| AC-04.1 | US-04 | P01, P02, P03 first turns; deterministic leak check against the scripted known answer | GAP | "guiding question and not the answer" needs an operational rule: no final answer value from the persona script's answer key appears in the first reply, and the reply ends with a question. Also state the first-help-request case from the config (`help_request.at_rung1_before_socratic_exchange: answer_at_rung_1_smaller_question`), P03/P09. Mock-only limit: real-LLM compliance needs an LLM-judge rubric once approved. |
| AC-04.2 | US-04 | P02 (`wrong_streak`), P03 (`long_pause` + `help_request`), P06 (`negative_reply` x2); assert `rung_transition` 1 to 2 with the trigger id | OK | Fully config-driven. Note config also has a fourth route (help request after at least one Socratic exchange); the AC covers it implicitly. "one small step and question at a time" maps to `nudges_per_turn`/`steps_per_turn` in config: cite them. |
| AC-04.3 | US-04 | P05 (stepping stone used, `step_failing`), P06 (skipped); assert `stepping_stone` event and resumption at stopped step | GAP | (a) "when the tutor decides it helps" is non-deterministic: test only the invariants (only enterable under the config `enter_when`; return at stopped step; logged either way; same no-answer rule). Say so in the AC. (b) A skipped stone has no stated reason code: clarify whether `reason_code` is null or required when `used: false`. (c) "never a way to avoid escalating" needs an assertion: a stone does not reset guided-step count or delay rung 4 entry. (d) Config issue: `enter_when.max_guided_steps_used: 2` is a literal copy of "min_guided_steps (3) minus 1"; it will drift if `min_guided_steps` is adjusted (allowed range [3,4]). Ask the learning-designer to derive it. |
| AC-04.4 | US-04 | P05 (reaches rung 4 on conditions), P03 and P09 as negative cases (help request does not reach rung 4) | GAP | "repeated help request" has no number in `ladder-config.yaml` (`help_request.threshold: 1` is the first request only). Rung-4 entry via repeated help request cannot be tested objectively. Add the repeat count to the config (learning-designer). Everything else is OK and config-driven. |
| AC-04.5 | US-04 | Test: schema check over event stream per persona run (`rung_transition`, `problem_closed`, `signal`) | GAP | "any tutor turn, when it is logged as a signal, the rung reached is recorded" is circular. Re-state: every `rung_transition` event carries from/to and trigger ids, and every `problem_closed` carries outcome; no content fields (schema allow-list). Add that events use `seq` ordering, not wall-clock times, per config logging. |
| AC-04.6 | US-04 | All personas P01-P09; leak check against answer key; P07/P08 for the worked-example exception | GAP | (a) Needs a persona answer key and a deterministic detector (final-value match plus step-complete check); define it. (b) Exception wording is consistent with D4 but add the assertion that the worked-example problem id differs from the graded problem id and a `preference_stated` event precedes it. (c) Mock-only limit. |
| AC-04.7 | US-04 | P01-P06 check passed (all list "check passed"); no persona covers failure | GAP | (a) "equal or easier level" has no defined difficulty ordering: where does a check problem's level come from (skill map has no per-problem difficulty)? Needs a defined level source for the `level` field (easier/equal) before it can be asserted. (b) Not specified whether a check that is solved itself triggers a further check (recursion), and how check attempts interact with the follow-up counting in worked-example mode (AC-07.3/07.4). Raise to learning-designer; do not decide here. (c) No persona exercises the exhausted path (`skill_not_secured`, move on): add a scripted persona or script variant (QA test idea) and name it. |
| AC-05.1 | US-05 | P02, P03, P06; injectable clock for `long_pause`; assert `signal` events with counter_value | OK | Add the config detail "long pause is reset by artifact interaction events" to the AC (currently only in config). Needs a fake clock hook in the build. |
| AC-05.2 | US-05 | Unit test: decision function accepts only signal ids/counters (no text input beyond form match); eval with sentiment-laden text not in the list does not escalate | OK | Good test idea; add the second case (emotional wording without a list match) to the plan. The list is unverified teen usage. |
| AC-05.3 | US-05 | P02, P03, P06 timing assertions | OK | Define "within one turn" in the test as: the first tutor reply after the student message that reaches the threshold is at the new rung. |
| AC-06.1 | US-06 | P01 vs P04 vs P08 (different grades/tracks); assert `problem_started` skill_id has the persona grade in `grades` and is not deprecated | OK | Depth-by-track is not machine-checkable (it is a free-text note), so test only the grade/deprecation filter and review the depth manually. State that. No AC covers the grade/track selector UI itself; fold into this AC. |
| AC-06.2 | US-06 | Roster has no two personas on the same skill and different tracks (P01 alg-7 standard vs P06 geo-7 basic; the demo-set suggestion pairs them for DS-5) | GAP (major) | (a) The AC says "same skill" but no persona pair exists. Add a persona pair (or a script variant of one persona run under another track) on one skill. (b) "differ in the way specified in docs/pedagogy" is a reference, not a check; and per OQ-12 every track inherits defaults, so the only difference is "skill depth and scaffolding density" with no metric. Define at least one measurable differentiator (e.g. scaffolding step count or number of hints offered per problem, from the events) or mark the AC as manual-review. |
| AC-06.3 | US-06 | P03 prerequisite path (roots before Pythagoras) is the only related persona check | GAP (major) | "mastery on a skill" is not defined anywhere (no metric, window or threshold in the config or PRD). Cannot be tested. Needs a mastery definition and an assertion like "after mastery state X, next `problem_started` skill is a prerequisite/successor per the skill map". Raise to learning-designer and architect. |
| AC-07.1 | US-07 | P04 (`try_alone`) covers thresholds, not style; no persona for "more visuals / shorter" | GAP | "style changes" is not observable. Name the observable per example preference (e.g. "shorter": reply word count drops below a stated bound; "visuals": an artifact is offered on the next eligible turn). Bound values belong in config. Add a persona turn. |
| AC-07.2 | US-07 | Test: thumbs event, assert counter increments and no per-session row | GAP | (a) "the tutor adjusts the following turns" is not observable, same as AC-07.1. (b) The thumbs control and its event are not in the logging events list of the config. (c) "only an anonymous counter is retained" must be reconciled with PR-3 (aggregates only, minimum group size): a counter in a single demo session is a per-session row. Reword to "session-scoped, discarded at session end" or name the aggregation. Note: Should priority. |
| AC-07.3 | US-07 | P07 (enters, stays), P09 (not entered), P04 (not a worked-example statement) | GAP | "may teach in worked-example mode" is permissive: not falsifiable. Rephrase to "then `preference_stated` then `mode_switch` are logged and the next tutor turn shows a worked example". The "if unsure, the tutor asks once and a yes counts" branch has no persona or test: add a scripted ambiguous statement. "different problem" and "equal or easier" depend on the same missing level source as AC-04.7. D4 consistency: OK. |
| AC-07.4 | US-07 | P08 (return on the second failure; first failure gives one more example) | GAP (minor) | Number leak: the parenthetical "(in the P08 script, on the second failure)" repeats the config value. Say "when `consecutive_fail_count` equals the configured `worked_example_return_fails`" and keep "second" only in the persona doc. Also add a test for "a success resets the count" (needs a persona variant: fail, succeed, fail does not return) and for `restart_after_return` (allowed once on explicit restatement), which has no AC. |
| AC-07.5 | US-07 | Schema test of events against `logging.events`; P07 and P08 transcripts | OK | Event names and fields match the config (`preference_stated`, `mode_switch`, `worked_example_shown`, `followup_result`, `mode_return`). Add `threshold_adjusted` to the verified list (see section 3). |
| AC-08.1 | US-08 | P02 (number line offered), P01/P03 equation/geometry templates | GAP | "fits a template", "decides an artifact helps" are subjective. Needs a skill-to-template mapping (artifact-template-spec: learning-designer links templates to skills) so the test is: for skill X the tutor offers template Y with the problem values. Reference that mapping in the AC. |
| AC-08.2 | US-08 | Test: inject artifact interaction event; assert next tutor turn references it | OK | Tighten "can respond" to "responds on the next turn" in the test. |
| AC-08.3 | US-08 | Template test suites per the spec | OK | Traceable to `loop-plugin:artifact-template-spec`. |
| AC-08.4 | US-08 | E2E demo run; count distinct templates in artifact events | OK | Consistent with OQ-08 and DS-6. |
| AC-09.1 | US-09 | Test with a fake microphone and mock ASR; assert transcript shown before send | OK | Conditional on the spike. |
| AC-09.2 | US-09 | Spike harness with recordings, scoring script | GAP | The scoring metric is open (OQ-14); the AC cannot be scored until it is answered. The "math expression is correct" comparison needs a canonical-expression normalizer defined. Needs OQ-14/OQ-16 inputs; not decided here. |
| AC-09.3 | US-09 | Test: scan disk, logs, temp dirs after a voice session | GAP (major) | "no ... third-party store" cannot be verified by QA for the browser Web Speech API, which sends audio to the browser vendor (OQ-03/OQ-15). Reconcile the wording with that candidate: either the AC applies only to the selected provider (verified from its documented terms plus a network capture), or the local-only path is the only testable one. Not decided here; flag to PM/architect. |
| AC-09.4 | US-09 | Test: simulate ASR failure/denied permission; assert typed fallback and message | OK | "clear message" can be checked via a stable message key in both languages. |
| AC-09.5 | US-09 | Document check of the change log if the spike fails | OK | Process criterion; check by reading the PRD after the spike report. |
| AC-10.1 | US-10 | All persona sessions; compare teacher view to the event stream | GAP | "how the student did per skill" is vague. Define the fields (e.g. `problem_closed.outcome` counts per skill and `skill_not_secured` flag). |
| AC-10.2 | US-10 | Primary MC per persona (P01-P09 roster); assert `misconception_detected` rendered by ID and a he/en name | GAP | The rule for when a misconception counts as "detected" is not in any AC (P01 asserts "logged only if it repeats or is confirmed"). Add the detection criteria reference, and check that every MC ID has both a Hebrew and English plain-language name in the catalog (test-able by script). |
| AC-10.3 | US-10 | All personas; P05 (3a), P07/P08 (worked-example events), P02-P06 (checks) | GAP (minor) | Compound AC with five separate assertions; split into path, stepping-stone, check, worked-example sub-criteria so failures are traceable. "teacher-facing language" is subjective: tie it to a string table with no raw event or signal ids visible. |
| AC-10.4 | US-10 | Test: scan rendered view and storage for names, ids, free text | OK | See section 3 on the lifetime tension with AC-13.1. |
| AC-10.5 | US-10 | Glossary check plus rendering fixtures on teacher-view strings | OK | Add that the teacher view's own term list (rung names, signal names) is in the glossary or exempt by rule. |
| AC-11.1 | US-11 | Repo inspection script | OK | |
| AC-11.2 | US-11 | Test: start session, read recorded version in the teacher view | OK | The ladder-config version is not covered; ask whether it is recorded too (the config says it is not a versioned curriculum directory). |
| AC-11.3 | US-11 | Skill-map validator script | OK | Verified against skill map v0.2: grade-6 anchors sit under `assumed_prior_knowledge`, not in the skill list, so the 7-9 rule is satisfiable. |
| AC-11.4 | US-11 | Test: copy a fixture curriculum dir, restart, assert version loaded | OK | State how the version is chosen (config key or newest dir). |
| AC-12.1 | US-12 | Glossary gate over persona transcripts | GAP (minor) | "every math term ... matches an entry or is flagged" needs a stated term-detection method; unlisted terms cannot be found by matching against the glossary alone. Define: glossary `he` forms and `forbidden_variants` matched exactly; for unlisted terms, a candidate-term heuristic (math vocabulary list) reported as flags. All 75 terms are `verified: false`, so a pass proves consistency only (stated in the AC). |
| AC-12.2 | US-12 | Process: flagged-term report to learning-designer, re-run gate | OK | Release-gate item, not an automated test. |
| AC-13.1 | US-13 | Privacy test: snapshot filesystem, localStorage, IndexedDB, cookies, logs before and after a persona run | OK | Include browser storage explicitly. See section 3 on the teacher-view data lifetime. |
| AC-13.2 | US-13 | Log scan with a planted sentinel string in persona text | OK | Sentinel technique makes it objective. |
| AC-13.3 | US-13 | Network capture: allow-list of origins | OK | Allowed LLM origin is an ADR item. |
| AC-13.4 | US-13 | Test: N sessions, ids differ, no derivation from time/IP | OK | Add "not derivable" (PR-2) by checking entropy source. |
| AC-13.5 | US-13 | Test: attempt to enable persistence/content logging via env/config in demo build | OK | |
| AC-14.1 | US-14 | Runbook walk-through; list of DS to scenario mapping | GAP (minor) | "each demo success criterion" includes DS-10 (live, unscripted) and DS-8 (conditional), which cannot be a persona scenario. Restrict to scriptable criteria and add DS-10 as a manual checklist item. |
| AC-14.2 | US-14 | Test: kill network or inject provider error, assert error UI and recovery; mock latency under 1 s | GAP (minor) | "recovers without a page reload where feasible" is not falsifiable. Name the minimum: error banner within X, next send works after provider returns. |
| AC-14.3 | US-14 | Screenshot at 1280x720; check min computed font size | GAP (minor) | "legible", "similar" are vague. State a minimum computed font size for chat and formulas and that no horizontal overflow occurs. |
| AC-15.1 | US-15 | Doc review of the signal schema against minors-privacy rule 3 | GAP (minor) | "a minimum group size" has no value or location. Put it in config and cite; architecture docs do not exist yet, so this is not yet reviewable. |
| AC-15.2 | US-15 | Test: config flags for cohort and general pool are off and cannot be enabled | OK | |

## 2. Prioritized gap list

Priority reflects risk to the demo claims (DS-4, DS-5, DS-9, minors) and to being able to write a test at all.

### Blocking for test authoring (resolve before the build slice is tested)

1. AC-04.4 / config: "repeated help request" has no number in `ladder-config.yaml`. Rung 4 via help request is untestable. Owner: learning-designer.
2. AC-04.7 and AC-07.3: no defined source for question "level" (easier / equal). Needed for the `check_question.level` assertion and the worked-example follow-up. Also unspecified: does a solved check question itself get a check, and how check attempts count against follow-up fails. Owner: learning-designer (QA raises, does not decide).
3. AC-06.3: "mastery" undefined. Untestable. Owner: learning-designer and architect.
4. AC-06.2 (and DS-5): no persona pair on the same skill at different tracks, and no measurable difference given every track inherits defaults (OQ-12). Owner: learning-designer / PM.
5. AC-09.3 versus OQ-03/OQ-15: "no third-party store" is unverifiable for the browser Web Speech API. Owner: PM and architect (privacy wording).
6. Privacy tension (AC-10 teacher view versus AC-13.1 and PR-3): the teacher view reads a per-session event record, while AC-13.1 says nothing persists beyond anonymized aggregates and PR-3 says never per-session rows. The lifetime and storage location of the event stream behind the teacher view is unstated. Owner: PM and architect.

### Major (test possible but ambiguous)

7. AC-04.1, AC-04.6: need an operational "answer leak" detector and persona answer keys; real-LLM compliance requires an LLM-judge rubric once budget is approved (OQ-01). Owner: QA with learning-designer.
8. AC-04.3: non-deterministic "when the tutor decides", skipped-stone reason code, no-avoidance assertion, and the config literal `max_guided_steps_used: 2` that can drift from `min_guided_steps`. Owner: PM and learning-designer.
9. AC-04.5: circular wording; restate against `rung_transition` and `problem_closed`.
10. NFR-5 (safety, off-topic or unsafe content from a minor): no AC, no persona, vague. Needs a concrete AC and at least one scripted probe. Owner: PM, learning-designer.
11. AC-07.1, AC-07.2: unobservable "style changes" and "adjusts"; thumbs event missing from the logging events; anonymous counter versus PR-3. Owner: PM.
12. AC-08.1: subjective template choice; needs the skill-to-template mapping. Owner: learning-designer and architect.
13. AC-10.2: detection criteria for a misconception not tied to an AC; names in both languages unchecked.
14. AC-01.1 / AC-01.4: ceiling versus targets mixed in the AC; real-provider timing cannot run under mock-only (OQ-01).

### Minor

15. AC-01.2, AC-03.2, AC-10.1, AC-10.3 (split), AC-12.1 (term detection), AC-14.1 (DS-10, DS-8), AC-14.2, AC-14.3, AC-15.1, AC-02.2 (duplicate of AC-12.1): vague or compound wording as listed in the table.
16. AC-09.2: scoring metric open (OQ-14) and needs a canonical-expression normalizer.
17. NFR-3 accessibility ("readable contrast", "text scalable") has no objective threshold; add a checkable bar.

## 3. Cross-checks

### D4 / D9 consistency
- D9 3a (optional stepping stone, logged reason) and 3b (required check): AC-04.3, AC-04.7 and section 6 agree with `easier_question` in the config. Open points are the ones above (level source, recursion, skipped reason code).
- D4: AC-04.6 exception, AC-07.3 to AC-07.5 and DS-11 agree with `worked_example_mode` (explicit statement only, follow-up from rung 1, rung-4 entry conditions not required for the example, follow-up equals the D9 check). "May" wording in AC-07.3 is the only inconsistency of form. The AC-07.3 follow-up is the 3b check: an interaction test is needed where a failed follow-up is also the first failed check attempt.

### Ladder numbers outside the config
- PRD: AC-07.4 parenthetical "(in the P08 script, on the second failure)" and DS-11 "returns to the ladder on the second failed follow-up" repeat the `worked_example_return_fails` value. Section 6 and the rest of the ACs correctly say "the configured ...". The change-log line mentioning "2 consecutive" is history and acceptable.
- Personas doc repeats values (`wrong_streak` (2), "at least 3 guided steps", "second consecutive failure"). Evals must read the values from `ladder-config.yaml`, not from the persona doc, so a config change does not break tests; the learning-designer may want to remove the literals (same class of issue as the known ladder-doc sections 3-4).
- Config: `stepping_stone.enter_when.max_guided_steps_used: 2` duplicates a derived value (see item 8).

### Coverage holes (config behavior or persona assertion with no AC)
- `threshold_adjusted` / `stated_preferences.try_alone` (P04 asserts it): no AC; AC-07.1 covers style only. Also `ranges` clamping and `never_changes` (rung order, check-after-success) have no AC.
- `de_escalation` (one rung lower on an unaided correct step): no AC, no persona.
- `restart_after_return` (once, explicit restatement): no AC.
- Persona P03 prerequisite path and P09 are covered only indirectly (AC-06.3 undefined, AC-07.3).
- No persona for: check failure or `skill_not_secured`, language switch mid-session (AC-02.3), thumbs (AC-07.2), voice, offline recovery, off-topic/unsafe input (NFR-5).
- Misconception detection rule: only in P01 notes.

### Privacy
- AC-13.x and PR-1..PR-7 are objective and testable with the sentinel technique; the single unresolved item is the teacher-view data lifetime (item 6) and the Web Speech API wording (item 5).
- Event schema in the config has no message-content field; the QA schema test should use an allow-list so a new field fails the test.

## 4. Test-plan implications (for `tests/TEST_PLAN.md`, next)
- Eval harness reads thresholds from `curriculum/ladder-config.yaml` at run time.
- Persona answer keys and a leak detector are prerequisites for AC-04.1 and AC-04.6.
- Injectable clock (AC-05.1), fake microphone/mock ASR (AC-09), event-stream schema validator (AC-04.5, AC-07.5), glossary gate (AC-12.1), storage/network/log privacy scan with sentinels (AC-13).
- No paid API calls: all evals use the mock provider until the human sets the OQ-01 cap.
