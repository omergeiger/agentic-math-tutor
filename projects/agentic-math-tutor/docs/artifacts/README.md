# Artifact template specs - shared definitions

Version: 0.2 (cycle 15: reveals_method, reason codes, event names, Q-E) · Date: 2026-12-02 · Owner: architect (specs), learning-designer (Skills and Selection hints, to confirm) · Decision: `docs/adr/0007-artifact-template-library.md` · Contract: skill `loop-plugin:artifact-template-spec` · Rendering: `docs/adr/0005-rtl-and-math-rendering.md` · Privacy: `docs/adr/0003-student-model-and-privacy.md`.

One spec per template, each in the format of the contract skill. Everything every template shares is defined once here, and each spec refers to it as "shared".

| Template ID | Spec | Tier (ADR-0007) |
| --- | --- | --- |
| `quick-quiz` | `quick-quiz.md` | 1 |
| `number-line` | `number-line.md` | 1 |
| `function-grapher` | `function-grapher.md` | 1 |
| `geometry-construction` | `geometry-construction.md` | 2 |
| `equation-balancer` | `equation-balancer.md` | 2 |

Status: Proposed with ADR-0007. The Selection hints are the architect's proposal from the skill map and problem bank (v0.3); the learning-designer confirms them (D-9 closes when the specs, the skill map `artifact_templates` and the curriculum validator agree).

## S1. Schema and manifest conventions

- Each spec's "Input schema" is the content of `app/shared/artifact-schemas/<template-id>.schema.json` (JSON Schema draft 2020-12). Every schema has `"additionalProperties": false`, `schema_version`, bounded numbers, bounded array lengths and `maxLength` on every string. Strings that name a math object use a restricted pattern (stated per field), never free text.
- `params` is a superset of what the client receives. Each spec has a table "Server-only fields per mode": fields that contain the answer (for example `solution`, `correspondence`, `mark`) stay in the server-side artifact record and are never sent to the browser. The client receives a `render` object built by the gateway from `params` (see S4).
- Every mode has `student_acts`, `reveals_method` and `reveals_solution` in `manifest.yaml`, and optionally `min_rung` (ADR-0007 Amendment 1). Solution-revealing modes are allowed only at rung 4 or in worked-example mode; method-revealing modes not at rung 1; `reveals_solution` implies `reveals_method`. The spec tables below show `student_acts` and `reveals_solution`; the `reveals_method` and `min_rung` values for every mode are the table in S1a. Every template has exactly one revealing mode, named `show_solution` (quick-quiz: `reveal_answer`).
- `schema_version` starts at "0.1". Any change to a field's meaning bumps it; the curriculum validator checks problem-bank `artifact.params` against the schema of the version in the manifest.

### S1a. `reveals_method` and `min_rung` per mode (proposal; the learning-designer confirms)

| Template | Mode | `reveals_method` | `min_rung` | Note |
| --- | --- | --- | --- | --- |
| number-line | `mark_solution`, `locate_value`, `compare_points` | false | 1 | the student places the solution; the method (sign flip) is not shown |
| number-line | `show_solution` | true | 4 | also `reveals_solution` |
| function-grapher | `explore`, `build_line`, `fit_line`, `read_slope_intercept`, `find_intersection`, `model_situation`, `investigate` | false | 1 | line-reading modes show geometry only |
| function-grapher | `show_solution` | true | 4 | also `reveals_solution` |
| geometry-construction | all student-acting modes | false | 1 | |
| geometry-construction | `show_solution` | true | 4 | also `reveals_solution` |
| equation-balancer | `apply_steps` | true | 2 | choosing the operation is the method; scaffold from rung 2, not rung 1 |
| equation-balancer | `show_solution` | true | 4 | also `reveals_solution`; the only auto-solving mode |
| quick-quiz | `multiple_choice` | false | 1 if the item `format` is `multiple_choice`, else 2 | options on a free-response item show candidate answers (recognition instead of recall) |
| quick-quiz | `short_answer` | false | 2 | at rung 1 it duplicates the chat box |
| quick-quiz | `reveal_answer` | true | 4 | also `reveals_solution` |

Feedback in any template at rungs 1 to 3 says only correct or incorrect, never the reason or the corrected value.

### S1b. Q-E, inequalities (closed: human answer OQ-31, 2026-12-04)

Inequalities in one variable use `number-line` (`mark_solution`). `equation-balancer` v0.1 does not support inequalities and is not extended. The `equation-balancer` entry for `alg-8-inequality-1var` in the skill map and demo subset is therefore not served; the learning-designer removes it in the next curriculum revision (Q-E answered). Extending `equation-balancer` with an inequality mode and an explicit sign-flip step (`reveals_method: true`, `min_rung: 2`) is a Next item.

## S2. Event envelope (all templates)

The client sends committed interactions only (pointer up, Enter, option picked, step applied), never per-pixel updates, to `POST /api/sessions/{id}/artifact-events`:

```json
{ "artifact_id": "a_7f3k2q", "kind": "interaction | answer_submitted | step_completed | reset",
  "step_index": 0, "answer": { }, "option_id": "c2" }
```

- `artifact_id` is a random id scoped to the session. `answer` is the transient student input (a number, a point, a list of steps); the server uses it for the check, may keep it in the in-memory transcript buffer, and never writes it to an event, a log line or the teacher view (ADR-0007 section 5). `answer`, `step_index` and `option_id` are optional per kind.
- The stored event follows the allow-list `artifact_event: [template_id, kind, result, attempt_n, step_index, mc_id]`. `result` is `correct`, `incorrect`, `partial` or `none`. `mc_id` appears only when the server maps a wrong answer to a misconception (quick-quiz distractors; template-specific rules in each spec). Pydantic `extra=forbid`.
- Effects on the pedagogy engine (all templates): every event resets `long_pause`; an `answer_submitted` with `incorrect` counts toward `wrong_streak` like a typed wrong answer; `step_completed` with `incorrect` counts only if the spec says so; `reset` and `interaction` carry `result: none` and never count toward the ladder. The template never changes the rung; the Orchestrator does.
- There is no `opened` event. Client kinds are `interaction`, `answer_submitted`, `step_completed`, `reset` (the manifest `events` list); the stored events are `artifact_shown` (server, at insertion; does not reset `long_pause`), `artifact_event` and `artifact_failed`, named as in `logging.events` of `curriculum/v0.5/ladder-config.yaml` (ADR-0007 Amendment 1, resolved).

## S3. Failure reason codes (fixed list for `artifact_failed.reason_code`)

The stored field takes one of six values, the list in `artifact_events.reason_code_values` of `curriculum/v0.5/ladder-config.yaml`: `render_error`, `params_invalid`, `template_not_allowed`, `mode_not_allowed_at_rung`, `answer_leak_guard`, `load_timeout`. Internal failures map onto them: unknown template or not eligible -> `template_not_allowed`; schema invalid, params unresolved or quiz distractor rule broken -> `params_invalid`; a revealing mode at a refused rung or below `min_rung` -> `mode_not_allowed_at_rung`; an answer-key value in params before rung 4 -> `answer_leak_guard`; client error boundary -> `render_error`; client not ready within the load timeout -> `load_timeout`. (The eight internal names of version 0.1 of this file are not stored.) On any of them the gateway sends the text description of the task and the turn continues (AC-20.4). The client reports `render_error` and `load_timeout` with no message text. Never shown in the UI (AC-20.5).

## S4. Client payload and the answer-out-of-the-DOM rule

- SSE `artifact` part: `{artifact_id, template_id, schema_version, mode, render}`. `render` carries only what is needed to draw and operate the student-acting mode. It contains no field named in a spec's "Server-only fields" table and no derived text that states the answer (the live description `aria-describedby` is generated from `render`, so it cannot leak either).
- Residual limit, accepted: where the object to be read is drawn (a line to read slope from, a triangle to measure), the geometry is in the DOM as path coordinates. The rule prevents the answer as a named value or a ready label, not geometric inference from the drawing, which a student can do visually anyway.
- Answers are checked on the server (sympy answer checker; quiz option mapping). The client never decides correctness.

## S5. Common rendering, accessibility and size rules

- Root: `<figure class="artifact" dir="{page dir}" lang="{he|en}">` with a `<figcaption>`; geometry inside `<svg dir="ltr" class="artifact-canvas">`, never mirrored in either language (hebrew-math-rtl rule 7; AC-17.3, AC-22.3). Controls (check, reset, step buttons) sit outside the canvas and follow the page direction. All strings from `i18n/{he,en}.json` keyed by glossary term IDs; no sentence assembled from pieces; math in labels uses the ADR-0005 isolate component (an HTML overlay positioned over the SVG, or plain SVG `<text>` for digits and Latin letters only). No Hebrew inside SVG `<text>`. Vertex and point labels are Latin capital letters.
- Keyboard: every control reachable by Tab; points and handles move one grid step per arrow key; Enter commits (emits the event), Escape cancels the move; focus is visible at 3:1 or more; no keyboard trap; the artifact never takes focus on insertion (the chat input keeps it).
- Accessible name for each control from i18n; state is never conveyed by color alone (shape, pattern or text as well); contrast and target size follow D-10 proposals (text 4.5:1, targets 40 px or more). Reduced motion: no animation required to understand a state.
- Size: fits the chat column at 1280x720 (drawing area about 800 x 300 px, proposal in W11) with no internal clipping or page-level horizontal scroll (AC-21.3); at 360 px width the canvas scales by `viewBox` and controls wrap.
- Text description: `aria-describedby` points at a visually available text line of the current state; it doubles as the AC-20.4 fallback text.

## S6. Common privacy rules (minors-privacy)

Component state exists only in memory; nothing in `localStorage`, `sessionStorage`, cookies or IndexedDB; no network calls except the artifact-event endpoint on the same origin; no external fonts, scripts or images (AC-13.3). Events carry the session-scoped artifact id and the fields in S2 only. Problem data used in tests is synthetic (the v0.3 problem bank).

## S7. Common tests (every template; each spec adds its own)

1. Schema: valid, boundary and invalid params; every v0.3 problem-bank `artifact` entry for the template validates (fixtures taken from `curriculum/v0.3/problems/*.yaml`).
2. Render in `he` and `en`: DOM order, `dir` attributes, canvas not mirrored (assert no mirroring transform and increasing x of ticks in DOM order), no Hebrew in SVG `<text>`, captions from i18n keys.
3. Events: each interaction produces exactly one event with the allow-list fields; no `answer`, coordinate or option text in the stored event, log output or teacher-view response.
4. Ladder: a revealing mode is rejected at rungs 1 to 3 (`mode_not_allowed_at_rung`) and accepted at rung 4 and in worked-example mode; the client payload contains no server-only field at any rung before 4.
5. Invalid params: gateway returns `artifact_failed` and the text fallback; the chat continues; the UI shows no template id, params or stack trace (AC-20.5).
6. Keyboard path completes the main student-acting mode with no pointer; Escape cancels a move.
7. 1280x720 fit and 360 px fit; no horizontal scroll.
8. Storage snapshot (`localStorage`, `sessionStorage`, cookies, IndexedDB) is empty after the full interaction.
9. Manifest and component registry agree (build-time test).
