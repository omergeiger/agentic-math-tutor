# Agentic Math Tutor - Architecture

Version: 0.7 (cycle 19, docs only: AI disclosure strip added to wireframes W2 and W3 with Q-AI-DISCLOSURE confirmed by the human, noted in ADR-0010 Amendment 1; W8 wording and Hebrew "שיחה" terminology; ADR-0005 Amendment 1 confirms the symmetric student-language rule; ADR-0004 Amendment 3 and docs repointed to `curriculum/v0.5/`) · Version 0.6 (Architecture approved by the human, 2026-12-04; Build next) · Date: 2026-12-04 · Phase: Architecture, cycles 11-16 (v0.6 records the 2026-12-04 human answers: ADRs 0002, 0005-0009 and 0011 Accepted, 0003 and 0010 Proposed, voice is Next, Q-E closed; v0.5 adds ADR-0010 and ADR-0011, aligns the 30-day provider retention wording in ADR-0002 and ADR-0008 and moves ADR-0001 and ADR-0004 to Accepted; v0.4 adds ADR-0008 hosting and deployment, the five template specs in `docs/artifacts/` and wireframes W12-W15 with the three template frames; v0.2 added ADR-0005 rendering, ADR-0006 voice and the ASR spike harness; v0.3 adds ADR-0007 artifact library, the ADR-0004 amendment (versioned ladder config) and the wireframes start `docs/ui/wireframes.md`)
Inputs: `docs/PRD.md` v0.5, `docs/architecture-outline.md` (non-binding, superseded by this file where they differ), `docs/feasibility-notes.md`, `curriculum/v0.3/*`, `curriculum/v0.3/ladder-config.yaml` v0.3 (path per ADR-0004 Amendment 1; the root copy v0.2 is historical), skills `minors-privacy`, `hebrew-math-rtl`, `adr-template`.
Binding decisions live in `docs/adr/` (index `docs/adr/README.md`). ADRs 0001, 0002, 0004 to 0009 and 0011 are Accepted (0001 and 0004 in cycle 16, the others by the human on 2026-12-04); 0003 (pending the OQ-06 legal review) stays Proposed (demo design accepted); 0010 is Accepted for demo scope only since 2026-12-05 (ADR-0010 Amendment 2; real classes blocked by Q-TEL-1, OQ-06) (reasons in `docs/adr/README.md`). Index: 0001 stack, 0002 agent topology and provider, 0003 student model and privacy, 0004 curriculum storage (Amendment 1: ladder config versioned per curriculum), 0005 RTL and math rendering, 0006 voice pipeline, 0007 artifact template library, 0008 hosting and deployment (local run, offline mock fallback, live model only for the free try), 0009 engineering toolset, 0010 LLM provider data handling (up to 30 days provider-side retention stated truthfully; gate before any real call), 0011 teacher view data source and guardrails.

Convention: "assumed, human may override" marks a recommendation adopted so work can continue. Anything that needs a paid service, real student data or a legal judgment is an Open Question for the human (D6), with a mock or local stand-in.

## 1. System overview

A local-first web app for a 20-30 minute teacher demo on a laptop or projector (1280x720). A React SPA talks to one Python process. The process holds only in-memory sessions, runs a deterministic pedagogy engine (ladder, signals, modes) and uses LLM-backed agents behind a provider interface whose default is a scripted mock (no paid API, OQ-01 cap unset). The curriculum is versioned YAML loaded and validated at startup. The teacher view reads only the session's content-free event record, which is deleted when the session ends.

Assumptions (assumed, human may override):
- S1 stack: Python 3.11+ FastAPI backend, TypeScript React/Vite SPA, KaTeX, in-memory sessions (PRD OQ-17, ADR-0001).
- Demo runs locally on the presenter's laptop; no hosting (OQ-02 placement a; paid hosting stays with the human; ADR-0008: loopback-only single process, `AMT_PROVIDER=mock` default, live model only for the free try and only after the human sets the OQ-01 cap).
- Mock provider is the default and the only implemented provider (ADR-0002; OQ-01).
- Three domains with statistics and probability as a strand; tracks `basic`, `standard`, `advanced` as loaded enumerations (P1, P2, OQ-12, OQ-18).
- Reload or tab close counts as "ended"; idle TTL 30 minutes; aggregate minimum group size k = 10 (ADR-0003; D-6, D-7).
- Persona sessions run live through the engine on the mock provider, not from recorded fixtures (ADR-0003).

## 2. Component diagram

```
                         Presenter laptop (one machine, 127.0.0.1, no external calls in demo build)
 +--------------------------- Browser (React SPA, KaTeX, bundled fonts) ----------------------------+
 |  UI-1 PersonaPicker | UI-2 Chat (MathText, ArtifactHost, Voice*) | UI-5 TeacherView | i18n he/en  |
 +------------------------------------------+------------------------------------------------------+
                                            | JSON over HTTP; tutor tokens as text/event-stream
 +------------------------------------------v------------------------------------------------------+
 | FastAPI process (single worker, access log off)                                                  |
 |                                                                                                  |
 |  API layer: sessions, turns (stream), artifact answers, events (QA, coded), end, teacher-view, personas, health       |
 |        |                                                                                         |
 |        v                                                                                         |
 |  SessionStore (in-memory dict + TTL sweeper) -- Session{id, grade, track, lang, student model,   |
 |        |                                              event record, transcript buffer, problem}  |
 |        v                                                                                         |
 |  Orchestrator (code, no LLM)  <--reads-- LadderConfig (curriculum/vX.Y/ladder-config.yaml)            |
 |   signals | ladder state machine | worked-example mode | check question | mastery | Clock       |
 |   |  emits content-free Events (allow-list schema, seq order)                                    |
 |   |                                                                                              |
 |   +--> Planner  (pure selection: grade, deprecated filter, demo subset, prerequisites, mastery)  |
 |   +--> Tutor agent (TurnPlan -> prompt template -> stream) --> Leak guard (answer key) --> reply |
 |   +--> Diagnostic agent (after first token; checker + MC maps first, LLM structured fallback)    |
 |   +--> Answer checker (sympy canonical compare)                                                  |
 |   +--> ArtifactGateway (validate tool call against template schema; ladder gating)               |
 |        |                                                                                         |
 |        v                                                                                         |
 |  LLMProvider interface:  MockProvider (default, scripted) | ClaudeProvider (stub, off, OQ-01)   |
 |                                                                                                  |
 |  Curriculum (read-only):  loader + JSON Schema + cross-file validator  <-- curriculum/vX.Y/      |
 |  TeacherViewModel (reads event record + curriculum only)   Aggregator (interface only, OFF)      |
 |  Logging: allow-list formatter (types and IDs only)                                              |
 +--------------------------------------------------------------------------------------------------+
 * Voice: push-to-talk in UI-2, in-memory audio buffer to ASR; present only if the spike passes (ADR-0006, `voice.enabled`, default false).
```

## 3. Data flow

Student turn (typed):
1. SPA POSTs the message to `/api/sessions/{id}/turns`; the response is an event stream.
2. Orchestrator updates signal counters (wrong answer via the answer checker, pause via the injectable clock, negative reply by form match, help request), applies `transitions`, emits `signal` and `rung_transition` events with trigger ids.
3. Planner supplies the problem and skill if a new one is needed; the Orchestrator builds a TurnPlan (rung, mode, preference flags, curriculum slice, glossary terms, language).
4. Tutor agent renders the template and streams tokens through the provider; the leak guard blocks answer values before rung 4; the SPA shows a thinking indicator within 200 ms, then tokens.
5. After the first token the Diagnostic agent classifies the student's answer (MC ID per the detection rule) and emits `misconception_detected`; mastery is updated from `problem_closed` and `check_question` results.
6. Artifact tool calls are validated against the template schema; failure falls back to a text description (AC-20.4). Artifact interactions return as events (`answer_submitted`, `step_completed`, ...) that reset the long-pause counter.
7. Nothing is written to disk. The transcript buffer exists only to build the next prompt.

Teacher view: `GET /api/sessions/{id}/teacher-view` builds a view model from the event record and curriculum, in the selected language, from string tables (no raw event ids). HTTP 410 after the session is ended (AC-19.6). Implemented in slice 11 (`amt/teacher/view_model.py`): a pure function of the ordered event list, the curriculum catalog and coded session attributes (persona code, grade, track, language, completed flag), returning language-neutral messages (string-table keys, catalog names, LTR-isolated ids and numbers) that the SPA renders in a side panel beside the chat. Other real endpoints: `POST /api/sessions/{id}/artifacts/{artifact_id}/answer` (the artifact answer; the server returns only `correct` or `incorrect`) and `GET /api/sessions/{id}/events` (coded events and the artifact rows, kept for QA; the SPA no longer reads it).

End of session: `POST .../end` (or `pagehide` beacon, or TTL) deletes the session object; subsequent calls fail with a string-table key.

Persona flow: UI-1 lists personas from the persona data file (AC-18.1); choosing one creates a session with that grade, track and language and a scenario id for the mock provider; the scripted student turns are fed by the scenario runner through the same API as a human.

## 4. Agent topology (ADR-0002)

| Role | Kind | Responsibility | Off critical path |
| --- | --- | --- | --- |
| Orchestrator | code | ladder, signals, modes, checks, preferences within `ranges`, events | no (fast, no LLM) |
| Planner | code, LLM only to vary wording | next skill and problem by grade, track, mastery, prerequisites, demo subset | yes when prefetching |
| Tutor | LLM via provider | write the turn inside the rung and mode; choose an artifact | no |
| Diagnostic | code first, LLM fallback | misconception ID and mastery inputs | yes (after first token) |
| Answer checker | code (sympy) | correctness of student answers and leak guard | no |

Rule: every number comes from config (`ladder-config.yaml`, curriculum). No threshold appears in code or prompts. Prompts are templates taking curriculum slices and glossary terms as data.

## 5. Module layout (proposed; developer may adjust, ADR-0001)

```
projects/agentic-math-tutor/
  app/
    backend/
      pyproject.toml
      src/amt/
        main.py config.py                 # app factory; demo-build locks (persistence, content logging, workers)
        api/        sessions.py turns.py artifact_events.py teacher_view.py personas.py
        session/    store.py model.py ids.py ttl.py
        engine/     orchestrator.py ladder.py signals.py clock.py checks.py modes.py mastery.py
        events/     schema.py             # pydantic allow-list models, extra=forbid
        agents/     tutor.py diagnostic.py planner.py leak_guard.py prompts/*.j2
        llm/        base.py mock.py claude_stub.py scenarios.py
        math/       checker.py
        curriculum/ loader.py validate.py selectors.py glossary.py
        teacher/    view_model.py strings/{he,en}.yaml
        privacy/    logging_filter.py aggregator.py startup_checks.py
        artifacts/  registry.py gateway.py    # ADR-0007; schemas+manifest in app/shared/artifact-schemas/
        voice/                              # ADR-0006; built only after the spike gate passes
      tests/
    shared/artifact-schemas/            # <template-id>.schema.json + manifest.yaml (ADR-0007)
    frontend/
      src/
        screens/    PersonaPicker TutorChat TeacherView
        components/ MessageBubble MathText ArtifactHost EndSession ScriptedBadge
        rendering/  segmenter.ts            # text/math segments, isolation   (ADR-0005)
        artifacts/  registry.ts <template-id>/   # ADR-0007
        i18n/       he.json en.json
  curriculum/  schema/  vX.Y/ (incl. ladder-config.yaml)  CHANGELOG.md
  docs/        architecture.md adr/ ui/wireframes.md artifacts/ (specs, next)
  tests/       scripts/ reports/ evals/
```

## 6. Curriculum as data (ADR-0004)

Versioned YAML under `curriculum/vX.Y/`, JSON Schema in `curriculum/schema/`, cross-file validation at startup (references, cycles, `source` forms, deprecated handling), version chosen by `CURRICULUM_VERSION` (default highest), session records curriculum version and ladder config version. Read-only slices go to agents; glossary is injected as data and feeds the terminology gate. The learning-designer has delivered `demo-subset.yaml`, `personas.yaml`, `problems/` and `vX.Y/ladder-config.yaml` (v0.3 files). The ladder config is versioned with the curriculum (ADR-0004 Amendment 1): selected version directory, `bound_curriculum_version` must match, no root fallback.

## 7. Student model (ADR-0003) and mastery definition

Session-scoped in memory; random 128-bit ID; no accounts; events content-free and ordered by `seq`; teacher view derived from them; deleted on end, reload, or 30-minute idle. Aggregator interface exists, no sink, `cohort_learning=false`, minimum group size k = 10 (assumed, human may override).

Mastery (D-2, proposal for the learning-designer to set as config values): per skill, the mean over the last N = 3 closed problems of a score (`solved_alone` 1.0, `solved_guided` 0.5, `shown_solution` 0.0, `skill_not_secured` caps the skill at "not secured"). Mastered at mean at least 0.75 with at least 2 problems; struggling at mean at most 0.34. The planner moves to a prerequisite when struggling and to the next skill when mastered. The function is pure over events; metric, window and thresholds are config keys (`mastery.window`, `mastery.mastered_at`, `mastery.struggling_at`) so the learning-designer owns the numbers.

## 8. Voice pipeline (ADR-0006; spike harness built, real-speaker run pending)

Push-to-talk: hold button (shown only when `voice.enabled`), audio held in browser memory, one blob sent to `POST /api/voice/transcribe` on localhost, decoded through an ffmpeg pipe, transcribed by the local adapter, normalized to a canonical expression, returned as `{text, canonical, ms}`, buffers released. The student confirms or edits the transcript with a KaTeX preview (ADR-0005 preview component) before it is sent; typed fallback with stable message keys (AC-09.4, AC-20.3). Audio never touches disk, logs or third-party stores (minors-privacy rule 5); AC-09.3 verification is defined per provider in ADR-0006 (disk snapshot diff, loopback-only network guard, log scan, session-store check for the local provider; documentary plus human acceptance for the browser Web Speech API, OQ-21).

Candidates (free only): local faster-whisper (C2, recommended if it passes), browser Web Speech API (C1, audio goes to the browser vendor; adult synthetic phrases only in the spike, OQ-15), Hebrew fine-tune (C3, only if licensed). Gate: first-pass exact match of the canonical expression at least 80 percent on at least 60 real adult utterances from at least 3 speakers (OQ-04 a, OQ-14 a); one-edit figure reported. If no free, privacy-acceptable candidate passes, or the spike cannot run, AC-09.5 applies and voice is Next (OQ-22). Live voice stays out of the MVP (OQ-05 a).

Spike harness: `tests/spike/asr/` (71 expressions from the demo subset, normalizer, scorer, adapters, TTS generator, Web Speech probe page, tests). Dry run on macOS TTS only: pipeline works; numbers are not decisive and not counted toward the bar. The real-speaker run needs recorders (OQ-16). Details and numbers in ADR-0006 and `tests/spike/asr/README.md`.

## 9. RTL/LTR rendering (ADR-0005)

Direction: `dir` and `lang` on the root; per-bubble `dir` from the message language. All math in isolated LTR units (KaTeX output inside `dir="ltr"` isolates), expressions left to right, minus sign attached, sentence punctuation outside the isolate, no line break inside an expression, student input preview rendered as KaTeX, malformed math falls back to `<code dir="ltr">`. Artifacts: axes, number lines and coordinate systems never mirrored; captions follow language. Teacher view applies the same rules; catalog IDs in `<bdi dir="ltr">`. Hebrew math terms only from the glossary. Fonts and KaTeX bundled. A fixture-based rendering spike (about 30 fixtures, DOM and geometry assertions, advisory screenshots) precedes the chat UI (R-1). Decisions in ADR-0005: custom segmenter plus KaTeX (not remark-math, MathJax or plain Unicode), `<span class="math" dir="ltr">` isolates, incremental-safe streaming (open tail shown as `<code dir="ltr">`), CSS logical properties only, Hebrew never inside math, typed ASCII math input converted by `asciiToTex` for the live preview (same grammar as the spike normalizer), bundled Heebo and KaTeX fonts.

## 10. Artifact template library (ADR-0007)

Hand-written SVG/React templates (not JSXGraph, GeoGebra or model-generated HTML), registered by ID. Shared source of truth: `app/shared/artifact-schemas/<id>.schema.json` plus `manifest.yaml` (modes with `reveals_solution`, event kinds); the backend registry validates, the frontend registry maps ID to component. Specs per `loop-plugin:artifact-template-spec` are written: `docs/artifacts/<id>.md` for all five templates plus shared definitions in `docs/artifacts/README.md` (event envelope, failure reason codes, client payload rule, common tests). Each spec lists the server-only fields per mode, so the answer never reaches the DOM before rung 4.

MVP set: all five, in tiers. Tier 1 (floor, satisfies AC-08.4): `quick-quiz`, `number-line`, `function-grapher`. Tier 2 (target): `geometry-construction`, `equation-balancer`; if one slips, its skills are marked "text only" in the demo subset data and the gateway falls back to the task text (AC-20.4, AC-11.8).

Insertion: the Orchestrator computes `artifact_options` (skill's `artifact_templates`, the problem's own `artifact` entry, `quick-quiz` universal, rung-filtered); the tutor emits `show_artifact{template_id, source, overrides?}` with parameters only (`source: problem` is the default and the only choice on the mock provider); the ArtifactGateway validates schema, eligibility, mode versus rung and the quiz distractor rule, then streams an `artifact` part inline in the message, or sends the text description. Revealing modes (`reveals_solution`) only at rung 4 or in worked-example mode; correct answers stay server-side, never in the DOM before then.

State and events: UI state only in component memory, nothing in browser storage. Committed interactions go to `POST /api/sessions/{id}/artifact-events`; the server checks correctness and stores a content-free event (`artifact_shown`, `artifact_event`, `artifact_failed`; fields in ADR-0007, to be added to the ladder config allow-list), which resets `long_pause`, can add to `wrong_streak`, feeds the Diagnostic agent through quiz distractor `mc_id`, and appears in the teaching path. RTL: the drawing canvas is `dir="ltr"` and never mirrored; captions and controls follow the language; Hebrew only in HTML captions around the canvas. Quiz data obeys the distractor rule (AC-06.5, AC-08.5). The skill-to-template mapping is data (D-9): the skill map `artifact_templates` and each problem's `artifact` field, checked by the curriculum validator against the registry schemas.

## 11. Teacher view

Reads only the session's content-free event record, the curriculum (names, source labels, version) and string tables. Regions: summary, detected misconceptions (names from `misconceptions.yaml`), teaching path rows (escalation, de-escalation, stepping stone, check, worked-example) with text labels, in Hebrew by default with English toggle. Non-identifying by construction: no message text field exists in any event; persona codes (P01...) and synthetic labels only. Not reachable after end (410). Real-class design is out of scope (OQ-07, OQ-06).

Data source and guardrails (ADR-0011): the view is a pure function of the event record, the curriculum, ladder config and string tables, and receives no transcript, problem text or answer key. Rules: aggregates and codes only; no message content (`forbidden_fields` enforced in the validator and a view-model test); session-scoped and non-identifying (persona code and "synthetic" notice; a free try shows only grade, track, language); in progress shows events so far, completed the full view, ended gives 410 (W8c). D4 events (`preference_stated`, `mode_switch`, `worked_example_shown`, `followup_result`, `mode_return`) become worked-example rows and a teacher-only badge; D9 `stepping_stone` is logged also when not used (`used=false`, `not_used`) but shows a row only when used; `check_question` rows show result, attempt and level. Any cross-session view reads only aggregator cells with minimum group size 10 (with complementary suppression), is off in the demo build and aborts startup if enabled. Artifact events in the view (ADR-0007 Amendments 3 and 4, config v0.8): one `artifact_interaction` row shows the template display name and one result label only (correct, wrong, partial, reset, failed to render). `interaction` and `step_completed` session events (`result = none`) and `artifact_shown` produce NO teacher-view row; they remain in-memory events that reset `long_pause`. Kind, attempt, step index and misconception ID are never rendered in that row. Provider retention is described truthfully as up to 30 days (ADR-0010, `docs/privacy-design-summary.md`); no document claims "no retention" for the live path.

## 12. Deliverables status

| Item | Status |
| --- | --- |
| `docs/architecture.md` | This file (v0.3) |
| ADR-0001 stack | Accepted (cycle 16) |
| ADR-0002 agent topology and provider abstraction | Accepted (human, 2026-12-04; real provider gated by ADR-0010) |
| ADR-0003 student model and privacy | Proposed (demo design accepted 2026-12-04; pending OQ-06 legal review) |
| ADR-0004 curriculum storage | Accepted (cycle 16; Amendment 1, cycle 13: versioned ladder config; Amendment 2, cycle 15: v0.4 blocks, event names, reason codes, new validator checks; Amendment 3, cycle 19: v0.5 is the active reference) |
| ADR-0005 RTL/LTR and math rendering | Accepted (human, 2026-12-04); fixture spike R-1 runs in Build before any chat UI work |
| ADR-0006 voice pipeline, ASR spike gate, live voice scope | Accepted (human, 2026-12-04); Amendment 1: voice is Next for the MVP build; low-priority one-speaker spike script in `tests/spike/asr/RECORDING.md`; live voice out per OQ-05 |
| ADR-0007 artifact template library | Accepted (human, 2026-12-04; cycle 13); five specs and shared definitions in `docs/artifacts/` (cycle 14); Amendment 1 (cycle 15): event names follow the logging allow-list (no `opened`), six confirmed reason codes, `reveals_method` flag and `min_rung`, Q-E recommendation (b); Amendment 2 (2026-12-04): Q-E closed by OQ-31, number line for inequalities, equation-balancer inequality mode is Next |
| ADR-0008 hosting and deployment (local run, offline, fallback, live model for free try only) | Accepted (human, 2026-12-04; cycle 14); runbook and later `HOSTING_PLAN.md` are devops's |
| ADR-0009 engineering toolset (devops) | Accepted (human, 2026-12-04; paid or account-bound items still pending the human) |
| ADR-0010 LLM provider data handling (Anthropic API terms, gate before the first real call, $30 cap with $8 reserve) | Proposed (cycle 15); Accepted for demo scope only (2026-12-05, Amendment 2): T1-T5 verified, caps $5 per day and $22 cumulative of the $30 cap, local loopback, adult-typed or synthetic input; real classes blocked (Q-TEL-1, OQ-06); key from `ANTHROPIC_API_KEY` env else `a local key file outside the repo` (outside repo) |
| `docs/privacy-design-summary.md` | Written (cycle 15, for the OQ-06 legal reviewer; linked from ADR-0003) |
| ADR-0011 teacher view data source and guardrails | Accepted (human, 2026-12-04; cycle 16); the D-11 probe-event proposal (item 9) awaits the learning-designer |
| ADR status review (cycle 16) | 0001 and 0004 Accepted; others stay Proposed with the dependency listed in the ADR index |
| ADR status review (2026-12-04, human answers) | 0002, 0005, 0006, 0007, 0008, 0009 and 0011 Accepted; 0003 (OQ-06) and 0010 (Q-TERMS) stay Proposed; Q-E closed; voice Next; R-1 before chat UI |
| `docs/ui/wireframes.md` (US-22) | v0.3 plus cycle 16: W8 reread against ADR-0011 and fixed; QA recheck of W-B1 pending |
| ASR spike harness (`tests/spike/asr/`) | Built; TTS dry run done (not decisive); optional low-priority one-speaker recording per `RECORDING.md` (indicative only); decisive real-speaker report pending OQ-16 |

## 13. Requirement to component map

| PRD requirement | Component and where designed |
| --- | --- |
| US-01 chat, AC-01.1 to 01.4, NFR-2 | API turns stream, Tutor agent, MockProvider; latency report on mock only until OQ-01 |
| US-02 languages, AC-02.x, US-17 | i18n, per-bubble `dir`, tutor prompt language, glossary injection (sections 3, 9) |
| US-03 rendering | `MathText`, segmenter, KaTeX isolates (section 9, ADR-0005) |
| US-04 ladder, AC-04.1 to 04.9 | Orchestrator `ladder.py`, `checks.py`, `modes.py`, leak guard; ADR-0002 |
| US-05 signals, AC-05.1 to 05.3 | `signals.py`, `clock.py`, event `signal`; decision function takes ids and counters only |
| US-06 level and track, AC-06.1 to 06.6 | Planner over curriculum slices, `demo-subset.yaml`, scope-limit lint in validator; mastery (section 7) |
| US-07 preferences, AC-07.x | Orchestrator preference flags within `ranges`; events `preference_stated`, `mode_switch`, `threshold_adjusted` |
| US-08 artifacts, AC-08.x | ArtifactGateway, registry, manifest and schemas (ADR-0007); quiz distractor validation in curriculum validator |
| US-09 voice | Voice module (section 8, ADR-0006), spike harness `tests/spike/asr/`, gated by `voice.enabled` |
| US-10, US-19 teacher view | TeacherViewModel, `UI-5` (section 11, ADR-0011); W7 and W8 reread against it in cycle 16 |
| US-11 curriculum data, US-12 glossary | Curriculum loader and validator (ADR-0004); terminology gate (QA) |
| US-13 privacy, PR-1 to PR-8 | SessionStore, event schema, logging filter, startup checks (ADR-0003) |
| US-14 demo readiness, NFR-4, US-20 | Local single-process run; MockProvider fallback and scripted badge; error string table; ADR-0008 |
| US-15 cohort design only | `aggregator.py` interface, `privacy.cohort_learning=false`, k = 10 (ADR-0003) |
| US-16 to US-22 UI | SPA screens; `docs/ui/wireframes.md` (started) |
| NFR-1 browsers | React/Vite build, tested in Chrome and Safari at minimum |
| NFR-3 accessibility | Keyboard-operable components; thresholds D-10 with QA |
| NFR-5 safety, D-11 | Teacher-view guardrails in ADR-0011 (no content, no identity, k = 10); Orchestrator pre-filter rules for off-topic and unsafe input pending with the learning-designer (coded probe event proposed, ADR-0011 item 9) |
| NFR-6 cost | Free stack; mock provider default; no paid call |
| R-8 math correctness | Answer checker (sympy), deterministic leak guard |

## 14. Risks and open design issues

| ID | Risk | Mitigation |
| --- | --- | --- |
| A-R1 | Mock-only means real-model behavior (no-leak, Hebrew quality, latency) is unproven | Leak guard is deterministic; treat real-model evals as a gated item after OQ-01 |
| A-R2 | DS-10 (live unscripted teacher try) cannot be met with a scripted provider | Flag to human: needs OQ-01 cap, or the demo states DS-10 is not shown (see report) |
| A-R3 | No source of problems and answer keys for free try (curriculum has skills, not items) | Authored `problems/` bank (learning-designer); persona scripts carry their own keys |
| A-R4 | `ladder-config.yaml` drifting from a curriculum version | Resolved by design: file lives in `curriculum/vX.Y/`, bound by `bound_curriculum_version`, startup fails on mismatch (ADR-0004 Amendment 1) |
| A-R5 | Long-pause detection needs timing between messages; the SPA may idle with no event | Server evaluates elapsed time on the next student message or a client `idle` heartbeat event (assumed, human may override); injectable clock |
| A-R6 | Restart or reload loses sessions | Accepted for a presenter-led demo; runbook step |
| A-R7 | Single-process in-memory design does not scale or support real classes | Out of scope (OQ-07); any real-class design needs a new ADR and OQ-06 |
| A-R8 | Rendering of Hebrew around math is the most visible demo risk (R-1) | ADR-0005; fixture spike before chat UI |
| A-R10 | Real-speaker ASR spike cannot finish without adult recorders (OQ-16); TTS results are not decisive | Default to voice in Next if not run (OQ-22); harness ready |
| A-R9 | Teacher-confirmation gaps (all curriculum `verified: false`) | UI labels from `source`; OQ-20 |

## 15. Recommended next steps

1. Done in cycle 12: ADR-0005 (rendering) and ADR-0006 (voice) with the spike harness; the 30-fixture list is written in Build by qa-engineer and developer.
2. Real-speaker ASR spike when recorders exist (OQ-16).
3. Done in cycle 14: per-template specs in `docs/artifacts/` and ADR-0008.
4. Wireframes W1-W15 and template frames done (cycle 14); the learning-designer review note is pending.
5. Learning-designer review note on the wireframes (AC-22.5) and the Selection hint confirmation for the five specs (D-9), then the approval offer. Devops: runbook and config test per ADR-0008.
