# ADR-0007: Artifact template library (pre-built SVG/React templates, parameters-only insertion, content-free events)

Status: Accepted (accepted by human, 2026-12-04; Amendment 2 closes Q-E; Amendment 3 rules on stored versus displayed artifact events)
Date: 2026-12-01 (Amendment 1: 2026-12-02; Amendment 2: 2026-12-04; Amendment 3: 2026-12-05)
Deciders: architect (proposal), learning-designer (skill-to-template mapping, Selection hints), product-manager (scope)
Related: PRD US-08 (AC-08.1 to AC-08.5), AC-03.3, AC-05.1, AC-06.5, AC-11.8, AC-16.2, AC-20.4, AC-21.3, AC-23.x, D-9, OQ-08; skill `loop-plugin:artifact-template-spec`; ADR-0001, ADR-0002, ADR-0003, ADR-0004, ADR-0005

## Context
- The tutor must show interactive graphs, number lines, geometry figures, an equation balancer and quizzes inside the chat (US-08). The artifact spec skill fixes the rules: templates are pre-built code; the tutor fills typed parameters only; invalid parameters fall back to text; solution-revealing modes only at rung 4; events are the diagnostic input and appear in the teacher view.
- Data already exists: every skill in `curriculum/v0.3/skill-map.yaml` lists `artifact_templates`; every problem in `curriculum/v0.3/problems/*.yaml` carries `artifact: {template, params}` (params marked DRAFT until the specs exist). The demo subset uses all five templates; the demo must run at least three (AC-08.4, OQ-08 answered: at least 3, all five targeted).
- Privacy: minors; no student content in events (ADR-0003 allow-list; `logging.events` in the ladder config). A coordinate or number a student enters is content-adjacent and must not be stored.
- Rendering: axes, number lines and coordinate systems are never mirrored; captions follow the language (ADR-0005, AC-03.3, AC-17.3).
- Demo constraints: projector at 1280x720 (AC-21.3), keyboard operation (NFR-3), free tooling, small team, mock provider with scripted scenarios.

## Options considered
### Option A: Hand-written SVG + React components, one per template, with a shared kit (axes, ticks, labels, drag handle, i18n)
- Pros: full control of RTL/LTR (a single `dir="ltr"` drawing group), text stays real DOM text (testable, selectable, KaTeX-compatible labels), keyboard handling designed in, no third-party runtime or license issue, small bundle, deterministic output for screenshot and DOM tests; the five templates are small (2D, linear objects).
- Cons: we write the drawing code (grapher, geometry constructions) ourselves; about 1 to 3 developer days per template; geometry construction is the largest.
- Cost: free.
### Option B: JSXGraph (LGPL/MIT dual) as the engine for grapher and geometry
- Pros: ready-made drag, intersections, constructions.
- Cons: opinionated DOM and canvas/SVG text handling that is hard to bring under our RTL and isolate rules; weak keyboard accessibility; large dependency; still needs wrappers for number line, balancer and quiz, so no single approach; styling to our font and contrast thresholds (D-10) is fiddly.
- Cost: free.
### Option C: GeoGebra embed
- Pros: powerful.
- Cons: external scripts or iframes break the no-third-party-network rule (AC-13.3) and offline use (NFR-4); license limits for non-commercial use; large.
- Cost: free for non-commercial use; rejected on privacy and offline grounds.
### Option D: Model-generated HTML/JS per artifact
- Pros: unlimited variety.
- Cons: violates the spec rule (templates are pre-built code, the tutor never sends HTML or code), unsafe for minors' sessions, cannot be tested or leak-guarded, impossible on the mock provider.
- Cost: free but rejected.

## Decision
Option A. A template library of five SVG/React templates, registered by ID, parameter-validated, parameters-only insertion, content-free events. Details:

### 1. Template contract and registry
- One spec per template at `docs/artifacts/<template-id>.md` in the format of `loop-plugin:artifact-template-spec` (purpose, skills, grades/tracks, selection hint, input schema, student interactions, tutor feedback hooks, i18n/RTL, accessibility, privacy, tests). Specs are written by the architect with the learning-designer (Selection hints, skills); the Build phase implements exactly the spec.
- Machine-readable core, single source of truth shared by both sides: `app/shared/artifact-schemas/<template-id>.schema.json` (JSON Schema for `params`, every field typed and bounded, `additionalProperties: false`, `schema_version`) plus a manifest entry in `app/shared/artifact-schemas/manifest.yaml`:
  ```yaml
  function-grapher:
    schema_version: "0.1"
    modes:
      - {id: explore,        student_acts: true,  reveals_method: false, reveals_solution: false}
      - {id: build_line,     student_acts: true,  reveals_method: false, reveals_solution: false}
      - {id: fit_line,       student_acts: true,  reveals_method: false, reveals_solution: false}
      - {id: show_solution,  student_acts: false, reveals_method: true,  reveals_solution: true}    # rung 4 or worked-example mode only
    events: [interaction, answer_submitted, step_completed, reset]   # client event kinds (Amendment 1); the stored events are in section 5
  ```
  The Python backend registry (`amt.artifacts.registry`) loads the manifest and schemas and is the validation gate. The frontend registry (`artifacts/registry.ts`) maps `template_id` to a React component and re-validates with the same schema (defense in depth, not a second source). A manifest entry without a component, or the reverse, fails a build-time test.
- Template IDs (fixed): `function-grapher`, `geometry-construction`, `equation-balancer`, `number-line`, `quick-quiz`. Adding a template is: schema, manifest entry, component, spec file, tests; no change to the tutor code (new template IDs reach the tutor prompt through the registry listing, as data).
- Templates read terms from the glossary through i18n keys that name glossary term IDs (for example `term.number-line`), never literal Hebrew in component code; curriculum content (problem text, answers) is never embedded in a template.

### 2. Which templates are MVP
All five are in the MVP scope because the grade 8 demo subset maps to all five (`demo-subset.yaml`, AC-08.4); build order sets the floor for the AC-08.4 minimum of three:

| Tier | Template | Demo-subset skills served | Problem items using it (v0.3) | Reason |
| --- | --- | --- | --- | --- |
| 1 (floor, build first) | `quick-quiz` | all (universal for multiple-choice and short answer); `num-8-percent-applications` | 27 | cheapest; carries the distractor-to-MC mapping (AC-08.5) and check questions |
| 1 | `number-line` | `alg-8-inequality-1var`, `num-8-roots`, grade 7 integers | 11 | P05 sign-flip is the clearest ladder demo; exercises the "not mirrored" rule |
| 1 | `function-grapher` | `alg-8-linear-function`, `alg-8-line-equation`, `alg-8-system-linear-eq` | 9 | the most visible artifact; three skills |
| 2 (target, build next) | `geometry-construction` | `geo-8-pythagoras` (P03), `geo-8-triangle-congruence` | 10 | largest to build; needed by persona P03 |
| 2 | `equation-balancer` | `alg-8-system-linear-eq` (elimination, substitution), grade 7 one-variable equations | 3 | smallest use in the demo subset; Tier 2 even though it is a starter-set item |

Fallback if a Tier 2 template slips: the skill is marked "text only" in the demo subset data for that build (AC-11.8 allows an explicit text-only mark), the problem items keep their `artifact` field and the gateway falls back to the text description (AC-20.4). Three Tier 1 templates already satisfy AC-08.4 and DS-6. Out of scope: a chart template for statistics and probability, a 3D template (cylinder); both stay outside the demo subset (PRD section 4).

### 3. How the tutor inserts a template
1. Eligibility is decided in code, not by the model. The Orchestrator computes `artifact_options` for the TurnPlan: templates listed in the current skill's `artifact_templates` (plus `quick-quiz` as universal), the current problem's own `artifact` entry when present, filtered by the allowed modes for the current rung (see 4). The tutor prompt receives this list as data.
2. The tutor emits one tool call `show_artifact{template_id, source, overrides?}`. `source` is `problem` (use the problem item's `artifact.params`, the default and the only choice on the mock provider) or `inline` (the model supplies `params`, used in free try with the live provider). The tutor never sends HTML, code, styles or URLs; the tool schema has no field for them.
3. The ArtifactGateway (backend) resolves params, validates them against the template schema, checks the template is in `artifact_options`, checks the mode against the rung, and checks quiz data against the distractor rule (AC-08.5) when the item comes from the curriculum (also checked statically by the curriculum validator). On success it emits an `artifact_shown` event and an SSE `artifact` message part `{artifact_id, template_id, params, schema_version}` positioned in the tutor message; on any failure it emits `artifact_failed{reason_code}`, sends the text description of the task instead (generated from the problem's statement, AC-20.4) and the turn continues. No stack trace, provider name or params reach the UI (AC-20.5).
4. The SPA renders the artifact inline in the message list at the message's position, within the chat column (AC-16.2, AC-21.3), keeps scroll and input, and never as a modal.
5. Guards: at most one live artifact per tutor turn; the preference "more visuals" (US-07) only makes the Orchestrator offer an artifact on the next eligible turn, still through the same eligibility rule.

### 4. Ladder and solution-revealing modes
- Each manifest mode has `reveals_solution` and, since Amendment 1, `reveals_method` (rung gating in Amendment 1). The Orchestrator allows `reveals_solution: true` modes only at rung 4 (full worked solution) or in worked-example mode (D4, `worked_example_shown` event). The gateway rejects a revealing mode at any other rung (`reason_code: mode_not_allowed_at_rung`), and the leak guard also scans artifact params for answer values from the answer key before rung 4 (for example `solution: 'x > 3'` in a number-line mode that pre-draws the answer). Student-acting modes (the student marks, builds, fits, chooses) are always allowed; their `params.solution` fields stay server-side and are not sent to the client (the client receives only what it needs to draw; correctness is checked on the server by the answer checker). This keeps the correct answer out of the DOM, so a student cannot read it from the page.
- A check question and a stepping stone are new problems: they get their own artifact options and start at rung 1.

### 5. Interaction events, state and privacy
- Artifact UI state (a dragged point, a typed value, a selected option, the balancer's step list) lives only in the React component. Nothing is written to `localStorage`, `sessionStorage`, cookies or IndexedDB. Closing or reloading the page discards it (AC-13.6).
- The client reports interactions to `POST /api/sessions/{id}/artifact-events` with `{artifact_id, kind, step_index?, answer?, option_id?}`. The server evaluates correctness with the answer checker (sympy) or, for quiz distractors, by the option's MC mapping, then keeps only a content-free event. The transient `answer` is used for the check, may enter the in-memory transcript buffer for the next prompt (like a typed message, ADR-0003), and is never put in an event, a log line or the teacher view.
- Proposed allow-list additions to `logging.events` in `curriculum/vX.Y/ladder-config.yaml` (learning-designer owns the file; this is the architect's request, version 0.4 of the file):
  - `artifact_shown: [template_id, skill_id, problem_seq, source]` (source: problem or inline)
  - `artifact_event: [template_id, kind, result, attempt_n, step_index, mc_id]` (kind: interaction, answer_submitted, step_completed, reset; result: correct, incorrect, partial, none; `mc_id` only when a quiz distractor maps to a misconception)
  - `artifact_failed: [template_id, reason_code]` (reason codes from a fixed list, see Amendment 1; the three events are now in `curriculum/v0.5/ladder-config.yaml`)
  Pydantic models with `extra=forbid` enforce this (AC-04.5). No answer, coordinate, option text or free text is a field.
- Events are throttled: the client sends only committed interactions (pointer up, Enter, option picked, step applied), never per-pixel drag updates. Each event resets the `long_pause` counter (AC-05.1). A wrong `answer_submitted` counts toward `wrong_streak` exactly as a typed wrong answer. A `quick-quiz` distractor with an `mc_id` feeds the Diagnostic agent under the detection rule in `docs/pedagogy/misconceptions.md`.
- Teacher view: artifact events are teaching-path rows (proposal: a row type "artifact interaction" showing template name from a string table and the result; no values). AC-19.2 does not list this row type yet (PRD impact below).
- Session end deletes the artifact registry of that session (artifact IDs are session-scoped random IDs); there is nothing else to delete.

### 6. RTL/LTR handling
- Each artifact root is `<figure>` with the language `dir` for captions, controls and feedback text, and an inner `<svg dir="ltr" class="artifact-canvas">` for everything geometric. Axes, tick numbers, coordinate labels, number-line ticks and negative signs are inside the LTR canvas and are never mirrored in either language (hebrew-math-rtl rule 7, AC-17.3, AC-22.3). Controls (reset, check, step buttons) sit outside the canvas and follow the page direction.
- Math in labels (for example `y = 2x + 1`, `3x + 2 > 11`) uses the same segmenter and KaTeX isolate component as chat (ADR-0005) rendered into SVG `foreignObject`-free HTML overlays positioned over the SVG, or as plain SVG `<text>` for digits and Latin letters only when no fractions or roots are needed. Point labels are Latin capital letters (AC-06.5 scope limits).
- Hebrew captions and feedback come from `i18n/{he,en}.json` keyed by glossary term IDs; no concatenation of a sentence from pieces (word order differs between languages). Layout uses CSS logical properties only. Mixed text inside SVG `<text>` is avoided: Hebrew text sits in HTML captions around the canvas, because SVG bidi handling differs between browsers.
- Template tests include the Hebrew fixtures from the rendering spike (ADR-0005): DOM order, `dir` attributes, and no mirrored canvas (assert the transform and the x-coordinate order of ticks).

### 7. Accessibility and size
- Every interactive element is keyboard operable (arrow keys move a point by one grid step, Enter commits, Escape cancels), has an accessible name from i18n, uses shape or text in addition to color, and meets the contrast and size thresholds fixed under D-10. A text description (`aria-describedby`) of the current state is always present and doubles as the AC-20.4 fallback text.
- Each template fits the chat column at 1280x720 without internal clipping or horizontal page scroll (AC-21.3) and works at mobile width.

### 8. Tests per template (minimum, from the spec skill)
Schema validation (valid, boundary and invalid params, with the v0.3 problem-bank params as fixtures; the curriculum validator runs the same check so DRAFT params become validated), rendering in he and en, interaction events and their allow-list shape, ladder gating of revealing modes, invalid-parameter fallback to text, keyboard path, 1280x720 fit, and no storage writes (storage snapshot empty).

## Consequences
- Positive: one registry and one validation gate; the mock provider and live provider use the same insertion path; the answer never reaches the DOM before rung 4; events are content-free by schema; the curriculum validator can check every `artifact` field in the problem bank before a demo.
- Negative / trade-offs: five hand-built templates is the largest front-end work item in Build; the geometry template needs a clear spec cut (construct and measure only, no proofs, no trigonometry, per AC-06.5 scope limits); the equation balancer is also used for systems of equations (elimination, substitution) so its spec must cover two-equation mode, which the starter-set name does not suggest.
- Follow-ups: (1) architect writes the five spec files in `docs/artifacts/` (next cycle), the params schemas replace the DRAFT note in `curriculum/v0.3/problems/FORMAT.md`; (2) learning-designer confirms Selection hints and the skill-to-template mapping (D-9 closes when the specs and the validator check agree) and adds the three `logging.events` entries in ladder config v0.4; (3) product-manager adds the artifact row type to AC-19.2; (4) developer builds Tier 1 first; (5) revisit if a template needs 3D or charts (new ADR).

## Privacy impact
Touches student interactions with artifacts. No persistent data: component state is in memory, events are content-free by an allow-list schema (no answer values, coordinates, option text or free text), session-scoped IDs only, nothing in browser storage, no external scripts or fonts (AC-13.3). Voice is not involved. Demo data is synthetic (persona scripts drive the mock provider). No minor PII is stored.

## Cost impact
None. All libraries are free and bundled. The only paid-service question remains the model provider (OQ-01), which this ADR does not depend on.

## Amendment 1 (2026-12-02, cycle 15): event names, reason codes and the `reveals_method` flag
Status of this ADR is still Proposed, so the manifest example above was edited in place to match; this section records why. Once Accepted, further changes need a superseding ADR.

1. **Event names follow the logging allow-list, not the manifest.** There are two layers and they are named differently on purpose:
   - Client event kinds, listed in the manifest `events` and sent to `POST /api/sessions/{id}/artifact-events`: `interaction`, `answer_submitted`, `step_completed`, `reset`. These are the `kind` values of `curriculum/v0.5/ladder-config.yaml` `artifact_events.kind_values`.
   - Stored, content-free events, the only names that exist in the session record, the logs and the teacher view: `artifact_shown`, `artifact_event`, `artifact_failed`, with the fields of `logging.events` in the selected ladder config (v0.4). There is no `opened` event anywhere. The earlier manifest `opened` is removed; `artifact_shown` (server side, at insertion) takes its role, and AC-05.1 treats only `artifact_event` (a committed interaction) as activity: `artifact_shown` does not reset `long_pause` (`artifact_events.signal_effects`).
   - The Pydantic models and the manifest loader read the enumerations (`template_id_values`, `source_values`, `kind_values`, `result_values`, `reason_code_values`, `forbidden_fields`) from the selected ladder config; the validator fails if the manifest's template IDs or event kinds differ from them.
2. **Reason codes.** The architect confirms the six values in `artifact_events.reason_code_values` of the v0.4 config as the fixed list for `artifact_failed.reason_code`: `render_error`, `params_invalid`, `template_not_allowed`, `mode_not_allowed_at_rung`, `answer_leak_guard`, `load_timeout`. The eight internal failure names written in `docs/artifacts/README.md` S3 on 2026-12-02 are folded onto them (the stored field has one code; finer detail stays in the in-process exception and is never logged or shown):

   | Gateway or client failure | Stored `reason_code` |
   | --- | --- |
   | unknown template id; template not in `artifact_options` | `template_not_allowed` |
   | schema invalid; params unresolved; quiz distractor rule broken | `params_invalid` |
   | revealing mode (solution or method) at a rung where it is refused; mode below `min_rung` | `mode_not_allowed_at_rung` |
   | params contain an answer-key value before rung 4 | `answer_leak_guard` |
   | client error boundary caught a render failure | `render_error` |
   | client component did not report ready within the load timeout (config value) | `load_timeout` |

   A new code is a data change in the config plus a schema edit, reviewed together; no code is ever free text.
3. **`reveals_method` flag (the learning-designer's review item C-11).** Each manifest mode gets a second boolean next to `reveals_solution`, plus an optional integer `min_rung` (default 1):
   - `reveals_method: true` means that using the mode shows the student how to solve (for example choosing the next operation on an equation), even though it does not state the answer. Allowed at rungs 2 and 3 and at rung 4 and in worked-example mode; refused at rung 1 (`mode_not_allowed_at_rung`). The rung 1 start of a check question or stepping stone (they start at rung 1) counts as rung 1.
   - `reveals_solution: true` stays rung 4 and worked-example mode only. Invariant checked by the manifest test: `reveals_solution` implies `reveals_method`.
   - `student_acts: true` with both flags false is allowed at rungs 1 to 3.
   - Initial values (proposal; the learning-designer confirms): `reveals_method: true` for `equation-balancer.apply_steps` (the operation palette is the method; usable from rung 2 as the scaffold for systems) and every `show_solution` or `reveal_answer`; `false` for all other modes. `quick-quiz.multiple_choice` is `min_rung: 2` when the item is free-response (options turn recall into recognition) and `min_rung: 1` when the item's `format` is `multiple_choice`; the gateway evaluates this from the item; `quick-quiz.short_answer` has `min_rung: 2` (at rung 1 it duplicates the chat box, so percent main items show no rung 1 artifact).
   - The gateway rule: refuse when `mode.reveals_solution` and rung is not 4 and not worked-example mode; refuse when `mode.reveals_method` and rung is 1; refuse when rung is below the effective `min_rung`. All refusals store `mode_not_allowed_at_rung`.
   - Feedback inside an artifact at rungs 1 to 3 says only correct or incorrect, never the reason or the corrected value (Selection and feedback hooks in each spec; no change of the event shape).
   - Data owner request: add `rung_policy.reveals_method_min_rung: 2` to the ladder config (v0.5) so the threshold is data, not code; until it exists the gateway constant is 2 and the validator warns.
4. **Q-E (equation-balancer listed for `alg-8-inequality-1var`): closed, human answer OQ-31 (2026-12-04), option (a).** `alg-8-inequality-1var` uses the `number-line` template (mode `mark_solution`). `equation-balancer` is removed from that skill's mapping: the learning-designer deletes the entry from `curriculum/v0.5/skill-map.yaml` (`artifact_templates`) and `demo-subset.yaml` (`artifact_template_coverage`) in the next curriculum revision; until then the validator warning (skill lists a template whose spec does not list the skill) stands and is expected. Extending `equation-balancer` to inequalities with an explicit sign-flip step (`reveals_method: true`, `min_rung: 2`, new `schema_version`) is recorded as a Next item, not MVP scope.

## Amendment 2 (2026-12-04)
Accepted by the human. Q-E closed as above (OQ-31: number line for inequalities; equation-balancer inequality mode with a sign-flip step is a Next item). No change to the template contract, event names or schemas.

## Amendment 3 (2026-12-05, cycle 28): session event versus teacher row, `min_rung_free_response`, D4 exception
Resolves QA defect D-S10-04 and D-S10-06 (`tests/reports/slice10-quick-quiz-gate.md`). Applies `loop-plugin:minors-privacy` rules 1, 2, 3 and 6. No change to the Decision above; this fixes an ambiguity between OQ-30 (Q-C) and section 5.

1. **Two layers, two shapes.** Q-C (OQ-30 (a)) limits what the teacher view SHOWS. It does not narrow the in-memory session event, which section 5 and `logging.events.artifact_event` already define.
   - Session event (in memory, session-scoped, discarded at session end, never written to disk or a log beyond its allow-list; IDs, enums and counts only): `artifact_event: {template_id, kind, result, attempt_n, step_index, mc_id}`. `kind` in `interaction|answer_submitted|step_completed|reset`; `result` in `correct|incorrect|partial|none` (`partial` when the answer matches a `common_errors` entry; `none` for `interaction`, `step_completed`, `reset`); `attempt_n` int >= 1 per artifact; `step_index` int or null; `mc_id` a misconception ID (for example `MC-xx`) only when a quiz distractor maps to one, else null. `mc_id` is a catalog ID, not an option id, option text or value, so `forbidden_fields` still holds. Consumers: Orchestrator (`wrong_streak`, `long_pause` reset), Diagnostic agent (distractor-to-misconception signal under the detection rule), teacher-view projection. No field may carry the answer, the chosen option, its letter or index, or any text.
   - Teacher row (display projection, not storage): row type `artifact_interaction` shows template display name (string table) and ONE result label derived from `(kind, result)`: correct, wrong, partial, reset, failed to render (from `artifact_failed`). `kind`, `attempt_n`, `step_index` and `mc_id` are not rendered in this row. A detected misconception appears only through the existing `misconception` row (from `misconception_detected`), never inside the artifact row. Aggregation beyond the single session stays off (ADR-0011).
   - Persistence: none. The "stored" event is the in-memory session record that the teacher view reads for synthetic persona sessions; nothing survives the session. Any future retained signal is an aggregate of misconception IDs per skill with minimum group size (minors-privacy rule 3), never this per-session row.
2. **Allow-list note.** The allow-list in `curriculum/vX.Y/ladder-config.yaml` stays as is. Request to the learning-designer (file owner, next revision): in `teacher_view_row_types`, change the `artifact_interaction` `detail` from `[template_id, kind, result, attempt_n]` to `[template_id, result_label]` where `result_label` is derived as above, so the config matches Q-C and AC-19.2. Until then the teacher-view code follows this amendment, not the config `detail` list.
3. **Manifest field `min_rung_free_response` confirmed.** It is the data form of the Amendment 1 rule "`multiple_choice` is `min_rung: 2` for a free-response item and 1 for a multiple_choice item". Optional int, 1 to 4, must be >= `min_rung`; effective floor = `min_rung_free_response` when the item is free-response and the field is present, else `min_rung`. Only `quick-quiz.multiple_choice` uses it (value 2). It never relaxes `reveals_method` or `reveals_solution` gating. The manifest test and the validator must accept it and reject it elsewhere without a reason; `docs/artifacts/` quick-quiz spec gets the field listed.
4. **D4 worked-example exception (decision for the developer; closes D-S10-06).** `check_mode_for_rung` and `build()` take a keyword-only `worked_example: bool = False`. Semantics: permission only. When true, a mode with `reveals_solution` or `reveals_method` is allowed at any rung (including 1) and the `min_rung` floors are not applied to it; when false, behaviour is unchanged (`reveals_solution` only at rung 4). The flag is set by the Orchestrator from server-side session state (worked-example mode active, ADR-0011 `mode_switch`), never from a client payload, tutor/model output or curriculum data. Refusals keep `reason_code: mode_not_allowed_at_rung`. Worked-example mode is entered only by the D4 triggers, so rung 4 entry conditions are not bypassed for ordinary tutoring. Tests: flag true allows `reveal_answer` at rung 1 and 2; flag false refuses at rungs 1 to 3; no HTTP or model path can set the flag; the answer-leak guard still applies.

## Amendment 4 (2026-12-05): `interaction` and `step_completed` produce no teacher-view row
Clarification only; no change to the Decision, event shapes or Amendment 3. Applies `loop-plugin:minors-privacy` rules 1, 3 and 6. Aligns the PRD AC-19.2 wording with ADR-0007 Amendment 3 and `curriculum/v0.8/ladder-config.yaml` (`teacher_view_row_types`, `result_label_map`).

1. **Rows are derived only from labelled outcomes.** The `artifact_interaction` teacher row exists only for: an `artifact_event` with `kind = answer_submitted` and `result` in `correct|incorrect|partial` (labels correct, wrong, partial), an `artifact_event` with `kind = reset` (label reset), and an `artifact_failed` event (label failed to render).
2. **No row, by construction, for `kind = interaction` or `kind = step_completed`.** Both carry `result = none`, which has no entry in `result_label_map`, so the projection emits nothing for them. They still exist as in-memory session events: they reset `long_pause`, and nothing else reads them for display. `artifact_shown` also yields no row on its own (`not_rows`).
3. **Row content.** Template display name (string table) plus ONE result label. Never `kind`, `attempt_n`, `step_index`, `mc_id`, values, option text or option id. A misconception appears only in the `misconception` row.
4. **Tests (developer, QA).** View-model test: a session with `interaction` and `step_completed` events only yields zero `artifact_interaction` rows; mixed sessions yield rows only for the labelled outcomes above; no row carries a forbidden field. The 8-row per-problem cap applies to labelled rows only.
5. **Stale text superseded by this note.** The wording "template name, kind, result, attempt" in `docs/ui/wireframes.md` (P region, review items) and the "kind, result, attempt_n" detail in section 5 above are display-superseded by Amendment 3 and this amendment.
