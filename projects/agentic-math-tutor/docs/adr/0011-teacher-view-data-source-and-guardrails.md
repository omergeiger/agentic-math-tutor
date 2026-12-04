# ADR-0011: Teacher view data source and guardrails (single-session, content-free events, aggregates only above k = 10)

Status: Accepted (accepted by human, 2026-12-04; the D-11 probe-event proposal (item 9) still awaits the learning-designer)
Date: 2026-12-02
Deciders: architect (proposal); learning-designer (row types, labels); human (real-class use, OQ-06, OQ-07)
Related: US-10, US-19, US-15, AC-10.4, AC-10.5, AC-13.1, AC-18.4, AC-19.1 to AC-19.6, NFR-5, D-11, D-6, D-7, D4 (worked-example mode), D9 (stepping stone and check), OQ-06, OQ-07, OQ-24; ADR-0003 (session model, aggregates), ADR-0004 (ladder config, `teacher_view_row_types`), ADR-0007 (artifact events); `docs/ui/wireframes.md` W7, W8, W13, W15; skills `minors-privacy`, `hebrew-math-rtl`

## Context
- ADR-0003 fixes that the teacher view is built from the session's in-memory event record. This ADR makes that rule precise and testable: which fields the view may read, which events it shows (including the D4 worked-example events and the D9 stepping-stone and check events), what it may never show, and what a cross-session view would have to satisfy before it could exist.
- The demo view reads synthetic persona sessions, plus a free try typed by an adult presenter (ADR-0008). Real-class use is out of scope (OQ-07 answered a); any design for real classes is an Open Question for the human (minors-privacy rule 4).
- The view must exist while a session is in progress or completed and must not exist after it ended (AC-19.6), with no per-session record kept after the end (PR-3).
- NFR-5 and D-11 ask for guardrails around what the product shows and handles about a minor's input. For the teacher view this means: nothing a student typed or said may reach a teacher screen, and nothing in the view may single out a person.
- The ladder config v0.5 already carries the event allow-list (`logging.events`), the row types (`teacher_view_row_types`) and the artifact `forbidden_fields`.

## Options considered
### Option A: View model built on request from the in-memory event record and the curriculum (chosen)
- Pros: nothing to store or secure; the view cannot show anything the allow-listed events do not carry; disappears with the session; row types are data.
- Cons: no history across sessions, no class overview; a restart loses the view with the session.
- Cost: free.

### Option B: Pre-recorded synthetic session fixtures (JSON) rendered by the view
- Pros: simple, deterministic.
- Cons: not what the product does (it would not show the live engine's events); rejected for the same reason as in ADR-0003 Option C.
- Cost: free.

### Option C: Persist per-session summaries to a store for a class overview
- Pros: a class-level teacher view.
- Cons: per-session rows of minors' data; violates minors-privacy rules 1 to 3 and PR-3; needs identification, consent and retention design (OQ-06, OQ-07).
- Cost: free in money, rejected on privacy.

### Option D: Cross-session overview from anonymized aggregates only
- Pros: the only privacy-compatible route to a multi-session view.
- Cons: needs the aggregator sink, which is switched off; useful only with groups of at least k sessions.
- Cost: free. Designed in (guardrail 6), not built.

## Decision
Option A for the MVP. Option D is a designed-in, switched-off extension that must follow guardrail 6. Options B and C are rejected.

**Data source.** `TeacherViewModel` is a pure function `(event_record, curriculum, ladder_config, string_tables, lang) -> view`. Its inputs are the session's ordered event list (`seq` order), the loaded curriculum (skill, misconception and template display names, `source` labels, version) and the string tables. It receives no transcript, no problem text, no answer key, no student model object other than the derived per-skill state, and has no handle on the session store beyond the event list. A unit test constructs the view with an object that raises on any other attribute access.

**Guardrails (each is a test or a startup check):**
1. **Aggregates and codes only.** The view shows counts, codes resolved to names, outcomes and the ordered teaching path. No free text. Fields come only from `logging.events`; a new field needs the allow-list schema change that AC-04.5 already tests.
2. **No message content.** No student message, tutor message, transcript, typed or transient artifact answer, problem statement, coordinate, option text or option id. `artifact_events.forbidden_fields` is enforced twice: the validator rejects a config where it appears in `logging.events` (ADR-0004 check 6), and a view-model test asserts that no row carries any of those fields (AC-10.5).
3. **Session-scoped, non-identifying.** The view is addressed by the random session ID, which is not shown. It shows the persona code and the "synthetic data" notice for persona sessions, and for a free try only the grade, track and language the presenter chose. No names, no school or class, no clock times (the `seq` order and the duration buckets are the only timing), no IP, no device data.
4. **Lifecycle.** In progress: the view shows the events so far (W8a before the first problem closes, W8b after). Completed: the full view (W7). Ended, by the end control, `pagehide` or the 30-minute idle TTL: HTTP 410 with a string-table key, no region, no counts (W8c). Nothing from the view is cached in the browser or the server beyond the request.
5. **Events the view may read.** All allow-listed events, mapped to rows through `teacher_view_row_types`. Specifically for D4: `preference_stated` (category only), `mode_switch`, `worked_example_shown` (skill ID and `seq`, no example text), `followup_result` (result and consecutive failure count) and `mode_return` (the logged failure count); they form the `worked_example` rows and the teacher-only header badge (W15). For D9: `stepping_stone` (`used`, `reason_code`, `outcome`) and `check_question` (result, attempt number, level easier or equal). **Stepping-stone logging rule:** a stone that was not used is logged with `used=false` and `reason_code=not_used` (`skipped_reason_code` in the config) so the engine's decision is testable, but it produces no row in the view (W7: a skipped stepping stone is not a row). A used stone is one row with its reason code and outcome. `signal` and `artifact_shown` are not rows (they are explained inside the escalation row and the first artifact row).
6. **Aggregates beyond one session (switched off).** A view across sessions may only read `AggregateAccumulator` cells, per skill and per coarse cohort key (grade, track, language), with `privacy.aggregate_min_group_size = 10` (ADR-0003, D-7, confirmed by the human). A cell with fewer than 10 sessions is neither written nor shown, and the check is made at write time and again at read time. No per-session rows, no timestamps beyond a coarse period, no free text, no persona or free-try label. Totals and complements that would let a small cell be derived by subtraction are suppressed too (complementary suppression). `privacy.cohort_learning=false` and the cross-session view are unavailable in the demo build; a startup check aborts if either is switched on.
7. **Real classes.** No class roster, no per-student view, no login for teachers. Any such design needs a new ADR that supersedes this one, the human's answer to OQ-07 and the legal review in OQ-06.
8. **Language and rendering.** Hebrew by default with an English toggle, from string tables (no event name, rung number or signal ID shown). Catalog IDs in `<bdi dir="ltr">`; no formulas appear in the view by design (ADR-0005).
9. **Probe handling (NFR-5, D-11 interface only).** When the tutor redirects an off-topic or unsafe input, nothing of that input appears in the view or in any event. A coded event (for example `guardrail_redirect` with a category code from a closed list, no content) is a proposal for the learning-designer and the PRD (D-11); until it is in `logging.events` the view shows nothing for it. Rules for what counts as unsafe, and how a real minor's disclosure would be handled, are the learning-designer's and the human's (OQ-06), not decided here.

## Consequences
- Positive: AC-10.4, AC-13.1, AC-18.4, AC-19.1 to AC-19.6 are testable by snapshot and schema tests; privacy does not depend on UI discipline; row types are data owned by the learning-designer.
- Negative / trade-offs: no class overview and no history in the MVP; a teacher who wants to compare sessions cannot, until aggregates exist and the groups reach 10; a reload during the demo loses the view (accepted, ADR-0003).
- Follow-ups: developer implements the view model, the strict-input test and the 410 path; QA adds the view-model forbidden-field test and the storage snapshot after end; learning-designer decides the guardrail event (item 9) and the PRD gets an AC for the used and unused stepping-stone logging if it lacks one; the human answers OQ-07 and OQ-06 before any real-class use.

## Privacy impact
Touches only the content-free, session-scoped event record, in memory, and static curriculum data. No persistent minor PII, no free text, no audio, no IP or device data, no timestamps tied to a person. Aggregates stay off, thresholded at k = 10 if ever enabled, never per-session. A free try is typed by an adult presenter; the view still shows no typed content. Legal sufficiency for real students is not concluded (OQ-06).

## Cost impact
None. No paid service.

## Note 2026-12-05 (clarification, not a change to the Decision)
Guardrail 5 lists the events the view may read. For artifact events: the view reads `artifact_event` and `artifact_failed` only through the `artifact_interaction` row, which shows the template display name and one result label (correct, wrong, partial, reset, failed to render), per ADR-0007 Amendment 3 and Amendment 4. `artifact_event` with `kind = interaction` or `kind = step_completed` (`result = none`) produces no row. `artifact_shown` produces no row. Privacy: unchanged, session-scoped in-memory events only (minors-privacy rules 1, 3, 6).
