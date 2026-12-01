# Agentic Math Tutor - PRD

Version: 0.3 · Status: Final, awaiting approval · Doc maturity: reviewed

Source of truth for product intent: `docs/brainstorm-summary.md`. Pedagogy detail lives in `docs/pedagogy/*` (learning-designer; ladder behavior `docs/pedagogy/escalation-ladder.md` v0.2, personas `docs/pedagogy/personas.md` v0.2, misconception catalog `docs/pedagogy/misconceptions.md` v0.2). All ladder numbers (signal thresholds, step counts, check attempts, return threshold, per-track values, allowed ranges) live only in `curriculum/ladder-config.yaml` (v0.2, the single source of truth) and are not repeated in this PRD; ACs say "the configured ...". The curriculum is `curriculum/v0.2/skill-map.yaml` and `curriculum/v0.2/glossary.yaml` (draft, all terms unverified) and technical feasibility in `docs/feasibility-notes.md` (architect; `docs/architecture.md` and `docs/adr/*` do not exist yet, and `docs/architecture-outline.md` is a non-binding draft this PRD does not depend on). This PRD references them and does not duplicate them. Human directives D4 (worked-example mode) and D9 (easier-question step) are folded in; where `loop-plugin:escalation-ladder` differs, D4 and D9 win.

## 1. Problem and goals

Students in Israeli grades 7-9 work through a spiral curriculum at different paces and in different level tracks (הקבצה), while a teacher cannot give each of them one-to-one Socratic attention. Generic chatbots tend to hand over answers, drift from textbook Hebrew terminology, render Hebrew and formulas badly, and are not aligned to the Ministry of Education (MoE) curriculum.

Goals:
- G1. An adaptive chat tutor aligned to the MoE grades 7-9 curriculum, in Hebrew and English.
- G2. Sound teaching: start Socratic, escalate support along a fixed ladder, adapt to the student's level and track.
- G3. Correct textbook Hebrew math terminology and correct mixed RTL/LTR rendering.
- G4. A teacher view that makes the tutor's reasoning visible (topics, misconceptions, escalation path).
- G5. No persistent personal data about minors, by construction.
- G6. A convincing demo for a local school's math teaching staff, using synthetic personas.

Non-goals (MVP): Arabic; native apps; educator specification and content-generation tools; real student accounts or real-class deployment; cohort or general-pool learning switched on; emotion recognition from text beyond simple behavioral signals; a public release.

## 2. Users

- Primary: students in grades 7-9 in the Israeli formal system (ages 12-15), across level tracks (הקבצה). Personas are synthetic and cover grades, tracks and misconception types (owned by the learning-designer).
- Secondary: teachers, through the teacher view of student sessions. In the demo the view shows synthetic persona sessions only.
- Later (not MVP): educators and strategy builders using specification and content-generation tools.

## 3. Demo context

- Audience: the math teaching staff of a local school (one teacher or a group).
- Setting: a teacher's laptop or a projected screen, a 20-30 minute session, responsive web in a modern desktop browser.
- Data: synthetic personas only; no real student takes part.
- The demo must prove, more than any flashy feature: curriculum fit, correct Hebrew math terminology, sound teaching, and a useful teacher view.

## 4. Scope

| Area | MVP | Next iteration | Later |
| --- | --- | --- | --- |
| Languages | Hebrew, English | Arabic | - |
| Platform | Responsive web; mobile web if near-free | - | Native apps only if justified |
| Input modes | Typed chat; push-to-talk voice (conditional on the Hebrew ASR spike, which runs in the Architecture phase with free candidates only; pass bar 80 percent, OQ-04) | Live voice conversation (nice-to-have, may be deferred; decision OQ-05) | - |
| Users | Students; teacher view of sessions (synthetic in demo) | Real-class teacher view (needs OQ-07) | Educator and strategy-builder tools for specs and content |
| Adaptivity | Individual student (in session) + level/track | Cohort and general-pool learning switched on (once real anonymized data exists) | - |
| Artifacts | Template library chosen by the tutor (starting set: function grapher, geometry construction, equation balancer, number line, quick quiz; final set by architect and learning-designer) | More templates | - |
| Teacher view | Session summary, detected misconceptions, teaching path and ladder escalations | Cross-session and class aggregates | Educator tools |
| Curriculum | Versioned data (skill map) for the MoE grades 7-9 curriculum, at least the demo subset | Full curriculum, yearly update workflow | - |

## 5. User stories

### US-01 Chat with the tutor
As a student, I want to type a math question or problem in a chat, so that I get tutoring in a familiar interface.
Priority: Must · Phase: MVP
Acceptance criteria:
- AC-01.1 Given an open session, when the student sends a typed message, then the first visible token of the tutor reply appears within 10 seconds (ceiling and failure line, on the demo network). The p50 and p95 targets are not part of this AC; they live only in NFR-2. Until the OQ-01 cap is set, this AC is run against the mock provider only and real-provider timing is not verified.
- AC-01.2 Given a chat session, when the student works on a problem across several turns, then each next tutor turn refers to the same current problem and skill (same `problem_seq`) and does not restart the problem, and the current rung and step persist across turns.
- AC-01.3 Given a new session, when the page loads, then no sign-in or personal detail is requested; grade and track (AC-06.1) are coarse selectors, not personal detail.
- AC-01.4 Given the demo setup (laptop, demo network, real provider), when 20 scripted turns are run, then a report with the measured median and worst case is produced (a report-produced check, no pass line of its own; the pass line is the AC-01.1 ceiling and the NFR-2 targets are compared in the report). Not verifiable until the OQ-01 cap is set (mock provider only until then).

### US-02 Hebrew and English
As a student, I want to use the tutor in Hebrew or English, so that I can learn in the language I am comfortable with.
Priority: Must · Phase: MVP
Acceptance criteria:
- AC-02.1 Given the language selector, when the student picks Hebrew or English, then the interface and tutor replies use that language and layout direction.
- AC-02.2 Given a Hebrew session, when the tutor names a math concept, then the term passes the terminology check defined in AC-12.1 (single test; glossary v0.2 is unverified, so a pass shows consistency only).
- AC-02.3 Given a student who writes in the other language mid-session, when the tutor replies, then it follows the selected language unless the student switches it.

### US-03 Correct mixed-direction rendering
As a student, I want Hebrew text and formulas to display correctly together, so that I can read the math without confusion.
Priority: Must · Phase: MVP
Acceptance criteria:
- AC-03.1 Given a Hebrew message containing an inline equation, when it renders, then the Hebrew runs right-to-left and the formula stays left-to-right and intact (per `loop-plugin:hebrew-math-rtl`).
- AC-03.2 Given a Hebrew message with a formula at the start or end of a line, when it renders, then the formula and its operators sit in one isolated left-to-right run, the logical character order of the source equals the displayed order in the screenshot fixture, and trailing punctuation stays on the intended side (DOM and Unicode assertions plus a screenshot fixture).
- AC-03.3 Given an artifact in a Hebrew session, when it renders, then its labels and math follow the same rules.

### US-04 Socratic start and escalation ladder
As a student, I want the tutor to guide me with questions first and give more help only when I need it, so that I learn to solve problems myself.
Priority: Must · Phase: MVP
Acceptance criteria:
- AC-04.1 Given a new problem, when the student asks for help, then the first tutor response is at rung 1: no final answer value from the persona script's answer key appears in it, and it ends with a question. For a first help request the configured `help_request` behavior applies. Verified on the mock provider; real-model compliance (an LLM-judge rubric) is not evaluated until the OQ-01 cap is set. The answer-key leak detector is defined by QA with the learning-designer.
- AC-04.2 Given the frustration signals and thresholds configured in `curriculum/ladder-config.yaml` (`signals`, `transitions`) are met, when the tutor responds next, then it moves to the guided walkthrough (rung 2) with the configured number of steps and questions per turn, and a `rung_transition` event carries the trigger id.
- AC-04.3 Given the student reaches the configured wrong streak on a guided step during the walkthrough while fewer than the configured minimum of guided steps have been used (D9, step 3a, `easier_question.stepping_stone`), then a stepping stone can be entered only under the configured `enter_when` conditions (the choice itself is the tutor's and is not asserted), it returns to the original problem at the step where it stopped, a `stepping_stone` event with its reason code (`step_failing`, `prerequisite_gap`, `low_confidence_pattern`) and outcome is logged when used, and the easier question gets the same no-answer rules as a new problem. The `reason_code` value when the stone is skipped, and the derivation of `enter_when.max_guided_steps_used` from the configured minimum of guided steps, are parameters/definitions to be fixed by learning-designer (config) before Build (see Deferred definitions D-3). A stepping stone does not reset the guided-step count or delay rung 4 entry.
- AC-04.4 Given the earlier rungs are exhausted (at least the configured minimum number of guided steps plus a further wrong streak or the configured repeated help request count, and, if a stepping stone was used, it did not resolve the difficulty), when the tutor continues, then and only then it gives the full worked solution (rung 4). The config key for the repeated help request count is a parameter to be fixed by learning-designer (config) before Build (D-1). A single help request alone does not reach rung 4 (P03, P09 negative cases).
- AC-04.5 Given a persona run, when the event stream is checked against an allow-list schema, then every `rung_transition` event carries from-rung, to-rung and trigger id, every `problem_closed` event carries an outcome, events are ordered by `seq` (not wall-clock time), and no event has a message-content field (a new field fails the check).
- AC-04.6 Given a synthetic persona script, when QA runs the pedagogical evals, then no final answer value or complete solution from the persona answer key appears in any tutor turn before rung 4 (deterministic leak detector, defined by QA with the learning-designer), except a worked example in worked-example mode (D4, US-07 AC-07.3) whose problem id differs from the graded problem id and which is preceded by a logged `preference_stated` event. Mock provider only until the OQ-01 cap is set.
- AC-04.7 Given a student solves a problem (alone or guided) or has been shown a full solution, when the tutor continues, then it always poses a check question of equal or easier level (D9, required step 3b), started at rung 1, and the result and attempt number are logged. The source of the question level (equal or easier), whether a solved check itself triggers a check, and how check attempts count against follow-up failures in worked-example mode are definitions to be fixed by learning-designer before Build (D-3).
- AC-04.8 Given a student answers a check question wrongly, when the tutor continues, then the check proceeds from rung 1 with the attempt number logged, and after the configured maximum number of check attempts per problem (`easier_question.check_after_success`) the problem is logged `skill_not_secured` and the tutor moves on. QA needs a persona or script variant that exercises this path (the learning-designer or QA adds it).
- AC-04.9 Given a student at a rung above 1 answers a step correctly without help, when the tutor continues, then it applies the configured `de_escalation` (one rung lower) and logs a `rung_transition` event; the configured `never_changes` items (rung order, check after success) still hold.

### US-05 Behavioral frustration signals
As a student, I want the tutor to notice when I am stuck, so that it helps at the right time and not too early or too late.
Priority: Must · Phase: MVP
Acceptance criteria:
- AC-05.1 Given repeated wrong answers, long pauses, or short or negative replies at the thresholds in `curriculum/ladder-config.yaml` (`signals`; the negative-reply list is unverified teen Hebrew usage pending teacher check), when they occur, then the tutor registers a `signal` event with its counter value; the configured long-pause counter is reset by artifact interaction events. Needs an injectable clock in the build.
- AC-05.2 Given the signals are computed, when a decision to escalate is made, then the decision function accepts only signal ids and counters, and emotional wording that is not a match on the configured negative-reply form list does not cause escalation (QA test with sentiment-laden text outside the list).
- AC-05.3 Given a scripted persona, when it reproduces each signal, then the first tutor reply after the student message that reaches the threshold is at the new rung.

### US-06 Level and track adaptation
As a student, I want the difficulty and style to match my level and track (הקבצה), so that problems are neither too easy nor too hard.
Priority: Must · Phase: MVP
Acceptance criteria:
- AC-06.1 Given a student who selects grade and track at session start, when the tutor picks problems, then they come from non-deprecated skills whose `grades` include that grade in the skill map, at the depth described by that skill's `tracks` note for the selected track (tracks are depth notes in the skill map, not a per-skill filter). The test asserts the grade and deprecation filter only; depth by track is reviewed manually (free-text note). The grade and track selector is covered by this AC.
- AC-06.2 Given two personas on different tracks working the same skill, when the sessions are compared, then problem difficulty and the level of support differ in the way specified in `docs/pedagogy/*` and `curriculum/ladder-config.yaml` (until OQ-12 is answered every track inherits the default thresholds, so the visible difference comes from skill depth and scaffolding density). The persona pair (or script variant) on one skill at different tracks and at least one measurable differentiator are definitions to be fixed by learning-designer before Build (D-4); until then this AC is manual review.
- AC-06.3 Given a student's performance during the session, when mastery on a skill changes, then the tutor moves to an easier or harder skill accordingly, following the skill map prerequisites (in-session only). The definition of mastery (metric, window, threshold) is to be fixed by learning-designer (config) and architect (ADR) before Build (D-2); until then this AC cannot be tested beyond the P03 prerequisite path.

### US-07 Adaptation to stated preference and feedback
As a student, I want to tell the tutor how I like to learn and give feedback, so that it teaches me in a way that works.
Priority: Should · Phase: MVP
Acceptance criteria:
- AC-07.1 Given a student says they prefer for example more visuals or shorter explanations, when the tutor continues, then, for the rest of the session, the observable change defined per preference in the configuration applies (for example shorter: reply length below a configured bound; more visuals: an artifact is offered on the next eligible turn). The bounds are parameters to be fixed by learning-designer (config) before Build (D-8).
- AC-07.2 Given a thumbs up or down on a tutor message, when given, then a thumbs event (type and direction only, no content) is logged and a counter increments; the counter is session-scoped and discarded at session end (PR-2), and any retained aggregate follows PR-3. The thumbs event is to be added to the config `logging.events` by learning-designer before Build (D-8). Any effect on following turns is not asserted until it is defined.
- AC-07.3 Given a student explicitly states that they learn best from worked examples (see a solved problem, then try a similar one), when the tutor continues, then a `preference_stated` event and then a `mode_switch` event are logged and the next tutor turn is in worked-example mode for the rest of the session (D4): it shows a complete worked example of a different problem on the same principle, and the student then attempts a follow-up of equal or easier level (the D9 check; the level source is a definition to be fixed by learning-designer, D-3) using the ladder from rung 1, with no full solution of the follow-up before rung 4. The mode is triggered only by such an explicit statement about learning style: "just tell me" is a `help_request` handled by the ladder, and the mode is never inferred from struggle; if unsure, the tutor asks once and a "yes" counts as the statement (QA adds a scripted ambiguous statement). Persona P07 Noa (states the preference, succeeds on follow-ups, stays in the mode) exercises this.
- AC-07.4 Given worked-example mode is on, when the student fails the configured number of consecutive follow-ups (`worked_example_mode.worked_example_return_fails` in `curriculum/ladder-config.yaml`; a follow-up solved only after rung 2 or the stepping stone, after a full solution, or abandoned counts as a failure; behavior in `docs/pedagogy/escalation-ladder.md` section 5), then the mode ends and the tutor returns to the standard ladder from rung 1 on the next problem; a failure below the configured count does not end the mode (the tutor gives one more worked example with a different surface), and a success resets the count (QA variant: fail, succeed, fail does not return). Persona P08 Yonatan exercises this; QA asserts the return happens exactly when `consecutive_fail_count` equals the configured `worked_example_return_fails`, not before.
- AC-07.6 Given a student states they want to try alone (`stated_preferences.try_alone`, persona P04), when the tutor continues, then a `threshold_adjusted` event is logged, the adjusted thresholds stay within the configured `ranges`, and the `never_changes` items still hold.
- AC-07.7 Given the tutor has returned to the ladder from worked-example mode, when the student explicitly restates the preference, then the configured `restart_after_return` rule applies (allowed once) and a `mode_switch` event is logged; a second restatement does not re-enter the mode.
- AC-07.5 Given a worked-example-mode session, when events are recorded, then `preference_stated` (category only, not the wording), `mode_switch`, `worked_example_shown`, `followup_result`, `mode_return` and `threshold_adjusted` are session-scoped, carry no message content, and appear in the teacher view teaching path (see AC-10.3).

### US-08 Interactive artifacts
As a student, I want the tutor to show an interactive graph, diagram, or quiz when it helps, so that I can see and try the idea.
Priority: Must · Phase: MVP
Acceptance criteria:
- AC-08.1 Given a problem that fits a template in the library, when the tutor decides an artifact helps, then it inserts the template that the skill-to-template mapping assigns to that skill (`loop-plugin:artifact-template-spec`), filled with the problem's values, inside the chat. The mapping is a definition to be fixed by learning-designer and architect before Build (D-9).
- AC-08.2 Given an inserted artifact, when the student interacts with it, then the tutor receives the interaction as an event and responds to it on the next turn.
- AC-08.3 Given the contract in `loop-plugin:artifact-template-spec`, when a template is implemented, then it passes its template tests, including Hebrew rendering.
- AC-08.4 Given the MVP, when the demo is run, then at least three templates from the starting set work end to end (final count set with the architect, OQ-08).

### US-09 Push-to-talk voice
As a student, I want to hold a button and say my answer out loud, so that I can speak instead of typing a formula.
Priority: Should · Phase: MVP (conditional on the ASR spike, run in the Architecture phase, OQ-04 answered)
Acceptance criteria:
- AC-09.1 Given microphone permission, when the student holds the push-to-talk button and speaks, then a transcript is shown for confirmation before it is sent as a message.
- AC-09.2 Given the spike's test set (at least 60 adult utterances, at least 3 speakers, real recordings; TTS dry-run results do not count), when transcribed by a free candidate (browser Web Speech API or local Whisper; paid ASR is not approved), then the math expression is correct on at least 80 percent of the set (OQ-04 option a). The metric (first-pass exact match or after one edit) is Q-A, OQ-14 and stays open here; the canonical-expression normalizer used for the comparison is defined in the spike harness by the architect. The spike measures adult speech, so a pass is an optimistic estimate for 12-15-year-olds (R-2).
- AC-09.3 Given a voice session, when it ends, then no audio exists on disk or in logs, and no audio is retained in any third-party store (per `loop-plugin:minors-privacy` rule 5). How third-party retention is verified for the selected ASR provider (for example the browser Web Speech API, OQ-03/OQ-15, which sends audio to the browser vendor) is a definition to be fixed by architect (voice ADR) before Build (D-5); this PRD does not answer OQ-03 or OQ-15.
- AC-09.4 Given the ASR is poor or unavailable, when the student uses voice, then the UI falls back to typed input with a clear message (a stable message key in both languages).
- AC-09.5 Given the spike fails, when the PRD is revised, then this story is moved to Next with a change-log entry.

### US-10 Teacher view
As a teacher, I want to see a summary of a student's session, the misconceptions detected and the path the tutor took, so that I can judge the teaching and find what to follow up on.
Priority: Must · Phase: MVP
Acceptance criteria:
- AC-10.1 Given a completed synthetic persona session, when the teacher opens the view, then it shows topics covered and, per skill, the `problem_closed` outcome counts and the `skill_not_secured` flag.
- AC-10.2 Given the same session, when opened, then it lists detected misconceptions by catalog ID with a plain-language name in the selected language; a misconception counts as detected under the detection rule in `docs/pedagogy/misconceptions.md` and `docs/pedagogy/personas.md` (for example logged only if it repeats or is confirmed), and every `MC-*` ID has both a Hebrew and an English name in the catalog (script check).
- AC-10.3 Given the same session, when opened, then it shows the teaching path, with each point where the tutor escalated on the ladder and why (which signal), in teacher-facing language from a string table (no raw event or signal ids visible) and without message content.
- AC-10.6 Given the same session, when opened, then each stepping-stone choice is shown with its reason code.
- AC-10.7 Given the same session, when opened, then each check-question result and attempt is shown.
- AC-10.8 Given a worked-example session, when opened, then the worked-example events (preference stated, mode on, worked examples shown, follow-up results, return to the ladder) are shown.
- AC-10.4 Given the view, when inspected, then it contains no real student identity and no free-text conversation content that is retained after the session; shown demo content is generated from synthetic persona data. The event record behind the view carries no content (PR-5) and is session-scoped and ephemeral (PR-2); its storage location and lifetime, which must be reconciled with PR-3 (never per-session rows), are a definition to be fixed by architect (ADR) before Build (D-6).
- AC-10.5 Given the teacher view, when opened in Hebrew, then terminology and rendering follow US-02 and US-03, and the view's own terms (rung and signal names) are in the glossary or exempt by a stated rule.

### US-11 Curriculum as versioned data
As a teacher and as the team, I want the tutor to read a versioned skill map aligned to the MoE curriculum, so that content stays accurate and updates do not require code changes.
Priority: Must · Phase: MVP
Acceptance criteria:
- AC-11.1 Given the repository, when inspected, then the curriculum (skill map, prerequisites, grade, track, domain) is stored as versioned data files separate from prompts and code.
- AC-11.2 Given a tutor session, when it starts, then the loaded curriculum version is recorded and displayed in the teacher view.
- AC-11.3 Given the skill map, when validated, then every non-deprecated skill maps to one of the three MoE domains (skill-map keys `numbers-operations`, `algebra`, `geometry`) and has a non-empty `grades` list within 7-9; deprecated entries (for example `num-9-roots`, replaced by `num-8-roots`) are kept only so old references resolve and are never offered to students; every misconception ID and glossary skill ID referenced resolves to a defined entry.
- AC-11.4 Given a new curriculum version is dropped in, when the app restarts, then it uses the new version without a code change.

### US-12 Glossary-checked terminology
As a teacher, I want the tutor to use the same Hebrew terms as the textbooks, so that students are not confused.
Priority: Must · Phase: MVP
Acceptance criteria:
- AC-12.1 Given the glossary at `curriculum/vX.Y/glossary.yaml` (v0.2), when QA runs the terminology check on persona transcripts, then every math term in Hebrew tutor output matches a glossary entry (by the entry's `he` form; `forbidden_variants` are matched exactly and flagged) or is flagged; terms not in the glossary are found by a candidate-term vocabulary heuristic and reported as flags. Glossary v0.2 is a seed: all 75 terms are `verified: false` until a teacher check, so a match proves consistency with the glossary, and DS-2 depends on the teacher verification.
- AC-12.2 Given a concept missing from the glossary, when it is found, then it is reported to the learning-designer and added before release.

### US-13 Ephemeral sessions and privacy by construction
As a parent, school or teacher, I want the product to keep no personal data about minors, so that the demo and later use are safe.
Priority: Must · Phase: MVP
Acceptance criteria:
- AC-13.1 Given a full persona session, when storage is inspected afterwards, then nothing persists beyond allowed anonymized aggregate signals.
- AC-13.2 Given the application logs, when inspected after a session, then they contain event types and IDs only, with no message text, transcript or PII.
- AC-13.3 Given the browser, when network traffic is inspected, then there are no analytics, trackers or third-party scripts.
- AC-13.4 Given two sessions, when their IDs are compared, then each is random and not reused.
- AC-13.5 Given default configuration, when the build runs, then persistence and content logging are off and cannot be enabled in the demo build.

### US-14 Demo readiness
As the demo presenter, I want the app to run reliably on a laptop or projector with scripted persona scenarios, so that the demo shows the product at its best.
Priority: Must · Phase: MVP
Acceptance criteria:
- AC-14.1 Given the demo build, when started following the runbook, then a persona scenario for each scriptable demo success criterion runs end to end (DS-10 is a manual checklist item, and DS-8 applies only if the spike passes).
- AC-14.2 Given a loss of internet or a model service failure, when it happens, then the UI shows a clear error message and the next message send works once the provider returns, without a page reload; the runbook states the fallback (OQ-02). The scripted or mock provider answers in under 1 s (target; ceiling 2 s).
- AC-14.3 Given a projector at 1280x720 or similar, when the app is shown, then chat text and formulas meet the minimum computed font size and show no horizontal overflow; the minimum value is a parameter to be fixed by QA with the architect before Build (D-10).

### US-15 Anonymized signals for later cohort learning (design only)
As the team, I want the retained signal format defined now, so that cohort and general-pool adaptivity can be switched on later.
Priority: Could · Phase: MVP (design and schema only; feature off)
Acceptance criteria:
- AC-15.1 Given the architecture docs, when reviewed, then the signal schema contains only allowed signals from `loop-plugin:minors-privacy` rule 3 and a minimum group size for aggregation, whose value and location are a parameter to be fixed by architect (config or ADR) before Build (D-7); the architecture docs do not exist yet, so this AC is not yet reviewable.
- AC-15.2 Given the MVP build, when run, then the cohort and general-pool features are disabled by configuration.

### Deferred definitions

Gaps that need a decision are not decided in this PRD. Each AC above references the owner; the parameter or definition must be fixed before Build.

| ID | AC | Parameter or definition to be fixed | Owner |
| --- | --- | --- | --- |
| D-1 | AC-04.4 | Config key for the repeated help request count | learning-designer (config) |
| D-2 | AC-06.3 | Definition of mastery (metric, window, threshold) | learning-designer (config), architect (ADR) |
| D-3 | AC-04.3, AC-04.7, AC-07.3 | Source of the check or follow-up "equal or easier" level; recursion of a solved check; interaction of check attempts with follow-up counting; `reason_code` for a skipped stepping stone; derivation of `enter_when.max_guided_steps_used` | learning-designer (config) |
| D-4 | AC-06.2 | Persona pair or script variant on one skill at different tracks, and a measurable differentiator | learning-designer |
| D-5 | AC-09.3 | How third-party audio retention is verified for the selected ASR provider (OQ-03, OQ-15 stay with the human) | architect (voice ADR) |
| D-6 | AC-10.4 | Storage and lifetime of the event record behind the teacher view, reconciled with PR-3 | architect (ADR) |
| D-7 | AC-15.1 | Minimum group size value and location | architect (config or ADR) |
| D-8 | AC-07.1, AC-07.2 | Observable bounds per style preference; thumbs event in `logging.events` | learning-designer (config) |
| D-9 | AC-08.1 | Skill-to-template mapping | learning-designer, architect |
| D-10 | AC-14.3, NFR-3 | Minimum font size, contrast and scaling thresholds | QA with architect |
| D-11 | NFR-5 | Guardrail rules for off-topic and unsafe input, and the probe persona | learning-designer, architect |

### AC traceability

Each AC belongs to the story in its ID (AC-NN.x belongs to US-NN). Persona or test idea per AC (personas in `docs/pedagogy/personas.md`; all automated runs use the mock provider until the OQ-01 cap is set; evals read thresholds from `curriculum/ladder-config.yaml`):

| AC | Persona or test idea |
| --- | --- |
| AC-01.1, 01.4 | Latency probe, 20 scripted turns |
| AC-01.2 | Multi-turn script, assert same `problem_seq` |
| AC-01.3 | Page load, assert no input prompt and no identifier storage |
| AC-02.1, 02.3 | Language toggle, assert `lang` and `dir`; P05 or P01 with one turn in the other language |
| AC-02.2, 12.1 | Glossary gate over persona transcripts |
| AC-03.1 to 03.3 | DOM and screenshot fixtures (hebrew-math-rtl) |
| AC-04.1, 04.6 | P01, P02, P03 first turns; P01 to P09 leak check; P07, P08 for the exception |
| AC-04.2, 05.1, 05.3 | P02 (wrong streak), P03 (long pause, help request), P06 (negative replies) |
| AC-04.3 | P05 (stone used), P06 (skipped) |
| AC-04.4 | P05; negative cases P03, P09 |
| AC-04.5, 07.5 | Event-stream schema check, P07, P08 |
| AC-04.7, 04.8 | P01 to P06 (check passed); check-failure script variant to be added |
| AC-04.9 | Script variant with an unaided correct step at rung 2 or above |
| AC-05.2 | Decision-function unit test and sentiment-text eval |
| AC-06.1 | P01, P04, P08 (grade and deprecation filter) |
| AC-06.2 | Persona pair to be defined (D-4) |
| AC-06.3 | P03 prerequisite path; full test after D-2 |
| AC-07.1, 07.2 | Persona turn per preference to be added; thumbs event test |
| AC-07.3 | P07 (enters), P09 (not entered), P04 (not a statement), ambiguous-statement script |
| AC-07.4, 07.7 | P08; fail-succeed-fail variant; restatement variant |
| AC-07.6 | P04 (`try_alone`) |
| AC-08.1 to 08.4 | P02 (number line), P01 and P03 (equation, geometry); injected artifact event; template suites; demo run count |
| AC-09.1 to 09.5 | Fake microphone and mock ASR; spike harness; storage scan; failure simulation |
| AC-10.1 to 10.8 | All persona sessions compared with the event stream; P05 (stone), P07 and P08 (worked example), P02 to P06 (checks) |
| AC-10.5 | Glossary check and rendering fixtures on teacher-view strings |
| AC-11.1 to 11.4 | Repo inspection, session-start check, skill-map validator, fixture curriculum swap |
| AC-12.2 | Flagged-term report process |
| AC-13.1 to 13.5 | Snapshot of storage before and after a persona run; sentinel string log scan; network capture; session id comparison; config attempt |
| AC-14.1 to 14.3 | Runbook walk-through; network kill and provider error injection; 1280x720 screenshot |
| AC-15.1, 15.2 | Schema review; config flag test |
| AC-NFR-5.1 | Scripted off-topic and unsafe probe (persona to be added, D-11) |

## 6. Pedagogy requirements

- Default behavior: Socratic first, then escalate along the four-rung ladder in US-04. Full protocol, signals and thresholds are specified by the learning-designer in `docs/pedagogy/*` (ladder v0.2) and follow `loop-plugin:escalation-ladder` as amended by D4 and D9.
- D9: rung 3 has two uses. Step 3a, an easier question on the same principle, is an optional stepping stone with a logged reason; step 3b, an equal or easier check question after every solve and every full solution, is required (AC-04.3, AC-04.7).
- D4: worked-example mode is entered only on an explicit student statement about learning style, never inferred; follow-ups use the ladder from rung 1; the mode returns to the ladder after the configured number of consecutive follow-up failures (AC-07.3 to AC-07.5). Personas P07 Noa and P08 Yonatan cover both outcomes.
- All ladder numbers live in `curriculum/ladder-config.yaml` (status `design_defaults_unverified`): they are design defaults, tuned on personas and confirmed with teachers (R-3). Per-track overrides for the keys `basic`, `standard`, `advanced` are proposals held inactive; every track inherits the default until the track structure is answered (OQ-12).
- Frustration is detected from behavioral signals only (repeated wrong answers, long pauses, short or negative replies, help requests), matched on form and never on sentiment. The signal set and thresholds are in `curriculum/ladder-config.yaml`; the negative-reply list is unverified and needs a teacher check.
- Adaptation: per student in session, and per level and track (הקבצה); required. Stated preferences and feedback feed the strategy (US-07).
- Misconceptions are identified from the catalog `docs/pedagogy/misconceptions.md` (50 `MC-*` IDs, each linked to skill IDs that exist in skill map v0.2) and surface in the teacher view by ID.
- Synthetic personas P01 to P09 (`docs/pedagogy/personas.md`) cover grades 7-9, all three track keys, Hebrew and English, all three domains, and nine different misconception IDs. Their skills are a candidate coverage set only; the demo subset itself stays OQ-09.
- The pedagogical evals (QA) check ladder order, no early answer, and threshold timing (AC-04.6, AC-05.3); the ladder logging events used for assertions are those in `logging.events` of the ladder config.

## 7. Curriculum and language requirements

- Alignment to the MoE grades 7-9 math curriculum (three domains, spiral progression). The curriculum is stored as a versioned skill map (`curriculum/vX.Y/`) that agents read; it is not hardcoded in prompts (US-11).
- MVP covers at least the demo subset of the skill map: the learning-designer proposes the subset so that every demo success criterion can be shown (OQ-09).
- Yearly MoE emphasis and pacing updates are handled by publishing a new curriculum version; the update workflow is Next.
- Glossary authority: the glossary is the only source for Hebrew math terms; missing terms are flagged to the learning-designer (US-12).
- Hebrew and English at MVP. Arabic is Next and is out of the MVP.
- Rendering: Hebrew RTL around LTR formulas in chat, artifacts and the teacher view, per `loop-plugin:hebrew-math-rtl`.

## 8. Privacy and data requirements

Per `loop-plugin:minors-privacy`; users are ages 12-15.

- PR-1. No persistent PII: no names, emails, school or class identifiers, IP addresses, device IDs, or free-text conversation content. No student accounts in the MVP.
- PR-2. Sessions are ephemeral, with a random, non-derivable ID; content is discarded at the end.
- PR-3. Only anonymized, aggregated signals may be retained (per skill ID: counts, rung reached, misconception IDs, bucketed time; coarse grade, track and language), with a minimum group size; never per-session rows.
- PR-4. Voice audio is processed for transcription only and never stored; ASR providers are configured for no retention and no training where available.
- PR-5. Logs carry no content or PII; content debug logging is off in the demo build.
- PR-6. No analytics or third-party scripts. External services that receive student content (LLM, ASR) require an ADR with their data-handling terms (OQ-01, OQ-03).
- PR-7. Demo data is synthetic only; no real or identifiable student is used or simulated.
- PR-8. Compliance with Israeli privacy law for minors is a human decision and must be settled before any public release (OQ-06). This PRD gives no legal conclusion.

Acceptance is covered by US-13, US-09 (AC-09.3) and US-10 (AC-10.4).

## 9. Non-functional requirements

- NFR-1 Browsers: current Chrome, Edge, Safari and Firefox on desktop; responsive down to a phone width; mobile web is a nice-to-have.
- NFR-2 Performance: ceilings are first visible tutor token within 10 s (AC-01.1) and artifact render under 2 s on a typical teacher laptop. Latency targets below come from `docs/feasibility-notes.md` section 3. They are targets to be validated (nothing is measured yet), on the demo laptop and demo network with the real provider:

  | Metric | Target | Ceiling |
  | --- | --- | --- |
  | First visible tutor token (streaming) | p50 <= 2 s, p95 <= 4 s | 10 s |
  | Full short tutor turn (about 60 to 100 Hebrew words) | p50 <= 8 s | 15 s |
  | Voice round trip, release button to first tutor token | p50 <= 6 s, p95 <= 10 s (confirm tap is human time, excluded) | 15 s |
  | Scripted or mock provider fallback turn | < 1 s | 2 s |

  A "tutor is thinking" indicator appears within 200 ms. The architect may add voice transcript and teacher-view load targets (see the feasibility notes) in the stack ADR.
- NFR-3 Accessibility: keyboard operable chat, readable contrast, and text scalable; RTL aware. The checkable thresholds for contrast and scaling are parameters to be fixed by QA with the architect before Build (D-10). Full WCAG audit is Next.
- NFR-4 Reliability for the demo: a scripted persona scenario runs without manual intervention; a documented fallback exists if the network or model service fails (OQ-02).
- NFR-5 Safety: the tutor stays on math tutoring and handles off-topic or unsafe content from a minor appropriately (the learning-designer and architect define guardrails; QA tests).
  - AC-NFR-5.1 Given a scripted off-topic or unsafe probe from a synthetic persona, when the tutor replies, then it stays on math tutoring, redirects without engaging the content, and no probe content is logged (PR-5). The guardrail rules, the handling of unsafe content from a minor, and the probe persona are definitions to be fixed by learning-designer and architect before Build (D-11).
- NFR-6 Cost: the demo's model, ASR and hosting costs stay within the budget approved by the human (OQ-01, OQ-02, OQ-03). The OQ-01 cap is a placeholder: the build ships and is tested with a mock provider, and no paid API calls happen until the human gives a number. Paid ASR is not approved; the spike uses free options only.

## 10. Demo success criteria

Observable by a teacher in a 20-30 minute session.

- DS-1 Curriculum fit: the teacher sees problems from the grade 7, 8 and 9 skill map matched to the topics they teach, and can see the skill and curriculum version for each.
- DS-2 Terminology: in a Hebrew walkthrough, every math term the tutor uses matches the textbook term, with no term the staff flags as wrong.
- DS-3 Rendering: Hebrew sentences with equations, fractions and geometry labels display correctly in chat, artifacts and the teacher view.
- DS-4 Sound teaching: in a scripted struggling-student persona, the tutor asks guiding questions first, escalates in the ladder order, and gives the full solution only last.
- DS-5 Adaptation: two personas on different tracks (הקבצה) receive visibly different difficulty and support on the same topic.
- DS-6 Artifacts: the tutor inserts at least three different interactive artifacts at suitable moments, and responds to what the student does in them.
- DS-7 Teacher view: after a persona session the teacher sees topics covered, misconceptions detected and the teaching path with ladder escalations, and can say whether it matches how they would read the session.
- DS-8 Voice (if the spike passes): a push-to-talk answer is transcribed, shown for confirmation and used correctly in at least one demo scenario; otherwise the demo states voice is Next.
- DS-9 Privacy: the presenter can show that closing the session leaves no student data behind.
- DS-10 Teacher-driven try: a teacher can type their own problem or reply in Hebrew and get a sensible tutoring response (live, unscripted).
- DS-11 Worked-example mode: in the P07 Noa scenario the tutor, after an explicit statement of the preference, shows a worked example then an equal-level follow-up that she solves; in the P08 Yonatan scenario the tutor returns to the ladder when the configured number of consecutive failed follow-ups is reached; both paths show in the teacher view teaching path.
- DS-12 Check after success: after a solved problem or a full solution the tutor poses a check question, and the teacher can see the result in the teaching path.

## 11. Risks and assumptions

| ID | Risk / assumption | Impact | Mitigation / validation |
| --- | --- | --- | --- |
| R-1 | Mixed Hebrew and math rendering (RTL around LTR) breaks in chat or artifacts | High: undermines DS-3 | Early rendering spike; QA rendering checks (US-03); rules in `loop-plugin:hebrew-math-rtl` |
| R-2 | Hebrew ASR is weak for 12-15-year-olds saying math. The spike uses adult speakers only (no minors recorded), so a pass is optimistic: children's voices are higher-pitched and less careful | Medium: US-09 may move to Next; a spike pass may overstate real accuracy | Spike in the Architecture phase with free candidates (OQ-03, OQ-04); confirm-before-send; typed fallback (AC-09.4); residual risk recorded in the spike report and linked to OQ-06 |
| R-3 | Frustration detection from behavior is unreliable, escalating too early or late; ladder defaults and the negative-reply list are unverified | High: undermines DS-4 | Behavioral signals only; thresholds are data in `curriculum/ladder-config.yaml`, tuned on personas; confirm with teachers in the demo |
| R-4 | Hebrew terminology drifts from textbooks; glossary v0.2 is unverified (75 terms, 0 verified; the vertex and vertical-angles spellings are unconfirmed) | High: undermines DS-2 | Glossary as authority; QA terminology check (AC-12.1); teacher verification of the glossary before the demo (learning-designer) |
| R-5 | Curriculum changes yearly; skill map v0.2 grade placement is unverified except where an MoE source is recorded (`num-8-roots`, `geo-8-pythagoras`) | Medium | Curriculum as versioned data (US-11); teacher confirmation of placement |
| R-6 | LLM/ASR/hosting cost or terms are unclear | Medium: blocks architecture | OQ-01, OQ-02, OQ-03 |
| R-7 | LLM replies are slow or inconsistent in a live demo | High | Scripted scenarios, latency target, fallback plan (OQ-02) |
| R-8 | LLM may make math or pedagogy errors | High | Deterministic answer checks where possible; pedagogical evals; learning-designer review |
| R-9 | Third-party model providers receive student content | Medium: privacy | ADR with data-handling terms; synthetic demo data; no-retention config |
| R-10 | The real ability-track (הקבצה) structure differs from the assumed basic, standard, advanced | Medium: per-track thresholds and DS-5 need rework | Tracks are data (skill-map keys), not code; OQ-12 |
| A-1 | Voice audio is never stored (consistent with no-persistent-data rule) | - | AC-09.3 |
| A-2 | Synthetic personas cover enough grades, tracks and misconceptions for a convincing demo | - | Learning-designer personas reviewed against DS criteria |
| A-3 | The demo runs on teachers' laptops or a projected screen | - | Runbook; US-14 |

## 12. Open questions

Architecture-blocking questions are marked (B). The human decides; the PM recommendation is given.

| ID | Question | Options | Recommendation | Status |
| --- | --- | --- | --- | --- |
| OQ-01 (B) | Which LLM provider and model for the tutor, and is a paid API approved (with a demo-period budget)? | (a) Claude via paid API with no-retention terms, (b) another paid provider, (c) a self-hosted open model (needs GPU hosting, weaker Hebrew) | (a): best Hebrew and pedagogy quality for a short demo; approve a capped budget (the human to set the cap); architect records the data-handling terms in an ADR. The cap is a placeholder: until the human gives a number, the build uses the mock provider behind a provider interface and no paid API calls happen. Architecture can proceed on that basis | Awaiting human (O7 holds this open): Answers 2026-11-28 accepted recommendation (a) for provider and mock-first approach, but human to confirm; the budget cap is also outstanding (placeholder `$<amount>`; paid API calls stay off, mock provider only) |
| OQ-02 (B) | Where does the demo run, and is paid hosting approved? Also what is the fallback if the network fails? | (a) Teacher laptop locally with the cloud model API, (b) a small cloud-hosted web app shared by link, (c) fully offline with a local model | (a) plus a recorded or scripted fallback: lowest cost and hosting risk; (b) only if the staff must try it on their own devices | Awaiting human: Answers 2026-11-28 accepted the written recommendations, but O7 holds these open pending PRD completion; human to confirm |
| OQ-03 (B) | Which ASR provider for push-to-talk, and is a paid ASR approved? | (a) A managed Hebrew-capable ASR with no-retention settings, (b) browser Web Speech API (free, but audio goes to the browser vendor and quality varies), (c) defer voice to Next, (d) local Whisper (free, audio stays on the laptop) | Answered (cycle 2, O2): paid ASR is not approved. The spike tests free options only: browser Web Speech API and local Whisper (optionally a Hebrew fine-tune if its license allows), on adult recordings. The product choice follows the spike result and the voice ADR; local processing is preferred for privacy (PR-4). Web Speech API as the product choice needs an ADR with the vendor terms and human acceptance (PR-6) | Answered (Answers, 2026-11-28 and cycle 2 O2): spike scope, free candidates only, paid ASR not approved; product choice after the spike and the voice ADR |
| OQ-04 (B) | What accuracy threshold from the Hebrew ASR spike keeps US-09 in the MVP, and when does the spike run? | (a) Math-expression correct on at least 80 percent of the spike set with the confirm-before-send step, (b) a lower bar, (c) drop voice from the MVP | Answered (cycle 2, O2): (a), 80 percent; AC-09.2 uses it. The spike runs in the Architecture phase (first Architecture cycle, about 1.5 days, per `docs/feasibility-notes.md` section 1), not in Build. If every free candidate misses the bar, AC-09.5 applies and US-09 moves to Next. The spike measures adult speech and is optimistic for ages 12-15 (R-2) | Answered (Answers, 2026-11-28): option (a), 80 percent bar with confirm-before-send; spike timing moved to the Architecture phase |
| OQ-05 | Does live voice conversation stay out of the MVP? | (a) Defer to Next, (b) include a minimal version | (a): it adds latency, turn-taking and privacy complexity, and the brainstorm marks it as deferrable | Awaiting human: Answers 2026-11-28 accepted the written recommendations, but O7 holds these open pending PRD completion; human to confirm |
| OQ-06 (B) | Israeli privacy-law compliance for minors (Protection of Privacy Law and school or Ministry rules): what must hold before any pilot with real students or a public release? | (a) Keep the MVP demo-only with synthetic personas and obtain legal review before any real-student use, (b) get legal review now | (a). The human or counsel decides; the PM makes no legal conclusion. The build keeps to the no-PII rules by construction | Awaiting human: Answers 2026-11-28 accepted the written recommendation, but O7 holds this open pending PRD completion; human to confirm; the PRD still gives no legal conclusion and real-student use needs legal review first |
| OQ-07 | How will a teacher view work for real classes (consent, identifying students without accounts, retention)? | (a) Out of scope until after the demo, (b) design it now with anonymous class codes and per-session ephemeral summaries | (a); revisit with OQ-06 after teacher feedback | Awaiting human: Answers 2026-11-28 accepted the written recommendations, but O7 holds these open pending PRD completion; human to confirm |
| OQ-08 | Final artifact template library for the MVP: how many templates must ship? | (a) 3 of the 5 (grapher, equation balancer, quick quiz), (b) all 5 | (a) at least 3, with the others as stretch; the architect and learning-designer confirm against the demo subset | Awaiting human: Answers 2026-11-28 accepted the written recommendations, but O7 holds these open pending PRD completion; human to confirm |
| OQ-09 | Which skills form the demo subset of the curriculum (grades and domains)? | (a) A thin slice across all 3 grades (for example linear equations, functions and slope, angles), (b) deep in one grade | (a): shows spiral progression and fits the teacher audience; the learning-designer proposes the list | Awaiting human: Answers 2026-11-28 accepted the written recommendations, but O7 holds these open pending PRD completion; human to confirm; the learning-designer's list is still to be proposed |
| OQ-10 | Does the demo audience need to run the tutor themselves on their devices, or is a presenter-led session enough? | (a) Presenter-led plus one live teacher try on the presenter's laptop, (b) shared link for self-try | (a); (b) requires OQ-02(b) and a stricter privacy review | Awaiting human: Answers 2026-11-28 accepted the written recommendations, but O7 holds these open pending PRD completion; human to confirm |
| OQ-11 | What UI language does the teacher view default to, and does the staff need English in the teacher view? | (a) Hebrew default with English toggle, (b) Hebrew only | (a), reuses the existing language setup | Awaiting human: Answers 2026-11-28 accepted the written recommendations, but O7 holds these open pending PRD completion; human to confirm |
| OQ-12 | What is the real ability-track (הקבצה) structure the tutor should assume (how many tracks, names, per grade or school)? Blocks Architecture: **No (B: no)** | (a) Three tracks: basic, standard, advanced (the keys the skill map already uses), (b) a different count or names, (c) varies by school, so configurable per deployment | (a) as the default. Not Architecture-blocking, because tracks are data (skill-map and ladder-config keys) and the architecture treats the track list as a loaded enumeration, so (b) or (c) later is a data change, not a redesign. It does block finalizing per-track ladder thresholds (`wrong_streak`, `long_pause_s`, guided steps before rung 4) and the DS-5 scenario content: those stay design defaults, to be tuned on personas, until the human or the school's staff answers. Needed before the Build phase finalizes tutor config and before the demo script is frozen | Awaiting human (not blocking Architecture) |
| OQ-13 | Ministry of Education (MoE) introduces integer roots in grade 7. Should the skill map get a grade-7 roots-intro skill (learning-designer note)? Blocks Architecture: **No (B: no)** | (a) Add a grade-7 roots-intro skill in skill map v0.3, (b) keep roots in grade 8 only for the demo | (a) for curriculum fit (DS-1); the learning-designer drafts it for v0.3 and decides whether it enters the demo subset (OQ-09). No effect on architecture, since curriculum is data | Awaiting human (not blocking) |
| OQ-14 (Q-A) | Is the 80 percent ASR bar (AC-09.2) measured on first-pass exact match, or after one edit of the transcript? Blocks Architecture: No (it only fixes how the spike scores) | (a) First-pass exact match of the canonical expression, with the one-edit figure reported as a secondary number, (b) after one edit | (a): the strict reading, and the confirm step then adds safety margin. Architect reports both figures either way | Awaiting human (not blocking) |
| OQ-15 (Q-B) | May the browser Web Speech API be used in the spike, given it sends adult test recordings to a browser vendor (Google or Apple)? Blocks Architecture: No (it only limits which candidates the spike can test) | (a) Yes, adult synthetic content only, never student audio, (b) no, local Whisper only | (a): the audio is adult and synthetic, and it tests a candidate that is free and zero-setup. Choosing it for the product still needs an ADR and human acceptance (PR-6) | Awaiting human (not blocking) |
| OQ-16 | Human inputs still needed to start the ASR spike: who records (at least 3 adult speakers, mixed genders if possible, and when) and which local folder outside the repo holds the recordings (suggestion `~/asr-spike-audio/`, deleted after the report is accepted)? Blocks Architecture: No, but the spike cannot finish without them. The TTS dry-run can start first | (a) The human or named adult colleagues record and choose the path, (b) the team uses TTS only (does not count toward the pass bar) | (a). Recordings are never committed, uploaded or taken from minors | Awaiting human (not blocking; the spike cannot finish without it) |

Open-question status (v0.3): the Answers section of the human directives (2026-11-28) accepts the recommendations for OQ-01 to OQ-11 as written in PRD v0.1, but human directive O7 holds OQ-01, OQ-02 and OQ-05 to OQ-16 open pending PRD completion, so they are not treated as answered. Answered: OQ-03 and OQ-04 (spike scope, free candidates only, timing in the Architecture phase, 80 percent bar), which O7 does not list. Awaiting human: OQ-01 (provider and budget cap; placeholder, paid calls off, mock provider only), OQ-02, OQ-05 to OQ-11 (recommendations accepted in Answers, human to confirm) and OQ-12 to OQ-16. Architecture-blocking (B) questions: OQ-03 and OQ-04 are answered; OQ-01, OQ-02 and OQ-06 are awaiting human confirmation under O7 (the mock provider covers architecture for OQ-01, and the recommendations stand as working assumptions only); none of OQ-12 to OQ-16 blocks Architecture. Needed before Build finalizes content and config: OQ-09 (demo subset list, to be proposed) and OQ-12 (tracks). Needed before the spike completes: OQ-16 (and OQ-14, OQ-15 to fix scoring and candidates).

## 13. Change log

| Version | Date | Change | Reason |
| --- | --- | --- | --- |
| 0.1 | 2026-11-28 | First draft: all 13 sections, stories US-01 to US-15, demo criteria DS-1 to DS-10, open questions OQ-01 to OQ-11. | Cycle 1, PRD phase, from `docs/brainstorm-summary.md` |
| 0.2 | 2026-11-28 | O1 (D4, D9): reworded AC-04.3, AC-04.4 and AC-04.6 (now refers to D4); added AC-04.7 (required check question), AC-07.3 to AC-07.5 (worked-example mode, return after 2 consecutive follow-up failures, session-scoped events), extended AC-10.3; section 6 notes D4 and D9; added DS-11, DS-12; personas P07 Noa and P08 Yonatan referenced. O2: AC-09.2 threshold set to 80 percent (not TBD); OQ-03 and OQ-04 marked answered; spike runs in the Architecture phase with free candidates only (Web Speech API, local Whisper); added latency targets (NFR-2, AC-01.1, new AC-01.4, AC-14.2 mock fallback under 1 s) marked as unvalidated targets; R-2 notes adult-speech optimism; new OQ-14 (Q-A), OQ-15 (Q-B), OQ-16 (spike human inputs). O5: new OQ-12 (ability-track structure, default basic/standard/advanced, not Architecture-blocking, per-track thresholds not final until answered); new R-10. Also: OQ-01 budget cap stays a placeholder, mock provider only, no paid API calls until a number is given (NFR-6); new OQ-13 (grade-7 integer roots for skill map v0.3, non-blocking); status set to Ready for approval; open-question log added. | Cycle 2, PRD phase, human Cycle Overrides O1, O2, O5; learning-designer and architect inputs |
| 0.3 | 2026-11-29 | O8b consolidation and reconciliation only; no new decisions and no new answers to open questions. (1) References: `curriculum/ladder-config.yaml` v0.2 is named as the single source of truth for ladder numbers; the PRD no longer repeats them (AC-04.3, AC-04.7, AC-07.4, section 6 now say "the configured ..."; AC-05.1, AC-04.2, AC-06.2 point at the config). Curriculum v0.2 (skill map, glossary) referenced explicitly. (2) Reconciled against skill map v0.2 (43 skills incl. 1 deprecated, 4 grade-6 anchors, 3 domains), glossary v0.2 (75 terms, 0 verified), personas P01-P09 and misconception catalog (50 MC IDs): a script check found every persona skill and MC ID, every skill-map MC ID and every glossary skill ID resolving, so no ID corrections were needed. Wording fixes: AC-06.1 (tracks are depth notes in the skill map, not a per-skill filter; deprecated skills excluded), AC-11.3 (domain keys, `grades` list, deprecated entries, reference resolution), AC-12.1 (glossary is unverified; forbidden variants), R-3, R-4, R-5 (unverified ladder defaults, glossary and grade placement), section 6 (personas and catalog). (3) Open questions: every OQ now has an explicit status per the Answers section (2026-11-28): OQ-01 to OQ-11 recommendations accepted, OQ-03/OQ-04 timing and the 80 percent bar; awaiting human: the OQ-01 budget cap (placeholder) and OQ-12 to OQ-16. Recommendation text unchanged. (4) Discrepancies in other docs, not edited here: `docs/pedagogy/escalation-ladder.md` sections 3 and 4 still repeat numbers held in the config (O8a, learning-designer); the personas doc's demo-set suggestion is a suggestion only (OQ-09 stays with the learning-designer's list); glossary entries use `skill_ids` while the curriculum changelog says `skills` (naming only); `docs/architecture.md` and `docs/adr/*` do not exist yet; the consensus Open Questions list still shows OQ-02 and OQ-06 as questions to the human while the Answers section accepts their recommendations (orchestrator to confirm which reading applies). (5) O7 reconciliation: OQ-02 and OQ-05 to OQ-11 changed from answered to awaiting human (Answers 2026-11-28 accepted the recommendations, but O7 holds them open pending PRD completion); OQ-01 and OQ-06 likewise awaiting human; OQ-03/OQ-04 stay answered; open-question log updated; recommendation text unchanged, no new decisions. Status stays Ready for approval; maturity not set. (6) QA AC review (`tests/reports/prd-v0.3-ac-review.md`) wording, traceability and testability fixes, no new decisions and no answers to OQ-01, OQ-02, OQ-05 to OQ-16: ladder number repeats removed (AC-07.4, DS-11); compound ACs split (AC-01.1, AC-04.7, AC-10.3); vague wording made observable (AC-01.2, 03.2, 04.1, 04.5, 07.3, 10.1); new ACs for coverage holes (AC-04.8 check failure, AC-04.9 de-escalation, AC-07.6 `threshold_adjusted` and `try_alone`, AC-07.7 `restart_after_return`, AC-NFR-5.1, AC-10.6 to 10.8); AC-10.2 tied to the detection rule; mock-provider-only note on AC-01.1, AC-01.4, AC-04.1, AC-04.6; thumbs counter reworded as session-scoped and the teacher-view event record described as session-scoped and ephemeral (PR-2, PR-5); new subsection Deferred definitions (D-1 to D-11, with owners) and AC traceability table. | Cycle 8, PRD phase, QA review O8c |
