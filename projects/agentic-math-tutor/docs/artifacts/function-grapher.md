# function-grapher

Purpose: A coordinate grid where the student builds, reads, fits or investigates linear functions (slope, intercepts, a line through points, the intersection of two lines).
Skills: `alg-8-linear-function`, `alg-8-line-equation`, `alg-8-system-linear-eq`, `alg-8-linear-function-analysis`, `alg-8-lines-relative-position`, `alg-8-linear-applications`, `alg-7-coordinate-plane`, `alg-7-number-patterns`, `alg-7-proportional-relation`. Not for `alg-9-quadratic-function` in the demo (quadratics are outside this template's v0.1 scope; adding them is a new `schema_version`). Demo subset: three grade 8 skills (`alg-8-linear-function`, `alg-8-line-equation`, `alg-8-system-linear-eq`), 9 problem items in the v0.9 bank (section "Slice 13 spec").
Grades / tracks: grades 7 to 8 (linear only); `basic` track keeps integer slopes and the standard grid, `advanced` may use fractional slopes (multiples of 0.25 in `lines`, any rational slope in `build_line` and `fit_line` because it is derived from points).
Selection hint: use when the skill needs the picture to connect two representations (points and equation, slope and steepness, intersection and the solution of a system). The most visible artifact in the demo. Use `build_line` for "find the equation from two points", `read_slope_intercept` for slope and intercept questions, `find_intersection` for systems. Planner data: the problem's `artifact.params`. Tier 1.

Status: v0.1 schema confirmed and completed by the learning-designer in cycle 35 (slice 13). Nothing was implemented before this cycle, so the corrections below do not bump `schema_version`; any later change to a field's meaning does (shared S1).

## Input schema

Content of `app/shared/artifact-schemas/function-grapher.schema.json` (JSON Schema draft 2020-12). The gateway validator is the small subset validator in `artifacts/registry.py` (type, enum, const, bounds, pattern, items, required, properties, additionalProperties, allOf, anyOf, not, if/then): this schema uses only those keywords. `uniqueItems` is NOT enforced by that validator, so uniqueness is in the constraints below.

```json
{
  "$id": "function-grapher", "type": "object", "additionalProperties": false,
  "required": ["schema_version", "mode"],
  "properties": {
    "schema_version": {"const": "0.1"},
    "mode": {"enum": ["explore", "build_line", "fit_line", "read_slope_intercept", "find_intersection", "model_situation", "investigate", "show_solution"]},
    "x_range": {"type": "array", "minItems": 2, "maxItems": 2, "items": {"type": "number", "minimum": -50, "maximum": 50}, "default": [-10, 10]},
    "y_range": {"type": "array", "minItems": 2, "maxItems": 2, "items": {"type": "number", "minimum": -50, "maximum": 50}},
    "grid_step": {"enum": [1, 2, 5, 10], "default": 1},
    "points": {"type": "array", "minItems": 1, "maxItems": 6, "items": {"type": "array", "minItems": 2, "maxItems": 2, "items": {"type": "number", "minimum": -50, "maximum": 50}}},
    "point_labels": {"type": "array", "maxItems": 6, "items": {"type": "string", "pattern": "^[A-Z]$"}},
    "fixed_slope": {"type": "number", "minimum": -20, "maximum": 20, "not": {"const": 0}},
    "lines": {"type": "array", "minItems": 1, "maxItems": 3,
              "items": {"type": "object", "additionalProperties": false, "required": ["m", "b"],
                        "properties": {"m": {"type": "number", "minimum": -20, "maximum": 20},
                                       "b": {"type": "number", "minimum": -50, "maximum": 50}}}},
    "show_axis_points": {"type": "boolean", "default": true},
    "axis_label_keys": {"type": "object", "additionalProperties": false,
                        "properties": {"x": {"enum": ["x", "time", "distance"]}, "y": {"enum": ["y", "price", "distance"]}}}
  },
  "allOf": [
    {"if": {"properties": {"mode": {"const": "build_line"}}}, "then": {"required": ["points"]}},
    {"if": {"properties": {"mode": {"const": "fit_line"}}}, "then": {"required": ["points"]}},
    {"if": {"properties": {"mode": {"enum": ["read_slope_intercept", "model_situation", "investigate", "find_intersection"]}}}, "then": {"required": ["lines"]}},
    {"if": {"properties": {"mode": {"const": "show_solution"}}}, "then": {"anyOf": [{"required": ["lines"]}, {"required": ["points"]}]}},
    {"if": {"properties": {"mode": {"const": "explore"}}}, "then": {"not": {"anyOf": [{"required": ["lines"]}, {"required": ["points"]}, {"required": ["fixed_slope"]}]}}}
  ]
}
```

Changes against the cycle 15 draft (all before any implementation): `points` `minItems` 1 (the one-point `build_line` of `prob-le-01` needs it); `uniqueItems` on `point_labels` moved to the constraints (validator subset); `fixed_slope` may not be 0; `axis_label_keys` trimmed to the keys the demo and planned situations need (`quantity`, `amount`, `cost`, `height` removed, `price` added to match the taxi item and the existing glossary term `price`); `find_intersection` listed with the other `lines` modes; `explore` takes no `lines`, `points` or `fixed_slope` (see "explore" below).

Constraints beyond the schema (Python, in the artifact builder; any failure is `params_invalid`):
1. `x_range[0] < x_range[1]`, same for `y_range`. Every `lines[].m` and `lines[].b` is a multiple of 0.25. `point_labels` has no repeated letter and at most as many entries as `points`; the labelled points are the first entries.
2. `build_line`: 1 to 3 points. One point requires `fixed_slope`; two or more forbid `fixed_slope` and must be collinear, with pairwise distinct x values and a non-zero slope (a vertical or horizontal target is out of scope).
3. `fit_line`: 3 to 6 points, exactly collinear (the line through them is the target), distinct x values, non-zero slope. Noisy data and least squares are a Next item (a new `schema_version`).
4. `find_intersection`: exactly two lines with different `m`, and the intersection point lies inside both ranges and on the 0.5 x `grid_step` lattice (so the student can place the marker exactly on it).
5. `read_slope_intercept` and `investigate`: one line; both axes visible (auto ranges always contain 0; an explicit range must contain 0 on both axes). `model_situation`: one line, `x_range[0] >= 0` when `axis_label_keys.x` is `time` or `distance`.
6. Grid: at most 40 drawn grid lines per axis. If the range needs more at the given `grid_step`, the renderer draws every k-th line (k the smallest of 2, 5, 10 that fits) and at most 12 labelled ticks per axis; the snap lattice is unchanged. This is thinning, not an error.
7. `show_axis_points` is honoured only in `explore` (see below). In `show_solution` axis points are always shown with their coordinates; in every other mode they are never shown (the server ignores the field). This closes an ambiguity in the draft: `prob-lf-01` omits the field, and the default `true` would have marked the intercept it asks for.
8. Coordinates in student answers are validated against the lattice and the resolved ranges (section "Answer check"); anything else is a 422, never a grade.

### Resolved ranges (server computes; deterministic, so QA can assert them)

- `x_range` default `[-10, 10]`. `y_range`, when absent: take all relevant y values (points; each line at both ends of `x_range`; the intersection point; with `fixed_slope`, the target line at `px - 2` and `px + 2` for the given point) together with 0, take the minimum `lo` and maximum `hi`, `margin = max(1, ceil(0.1 * (hi - lo)))`, widen outward by the margin, then round outward to a multiple of `grid_step`. If the y key is `price` or `distance` and `lo` is at least 0, the lower bound stays 0 (no margin below 0).
- Resolved fixtures (v0.9 bank): `prob-lf-01` y [-19, 29]; `prob-lf-02` y [-2, 15]; `prob-lf-03` x [0, 10], y [0, 47] (thinned grid, k = 2); `prob-lf-04` y [-18, 30]; `prob-le-01` y [-3, 13]; `prob-le-02` y [-2, 13]; `prob-le-03` y [-2, 6]; `prob-le-04` y [-5, 5]; `prob-sy-01` y [-12, 18]; all with x [-10, 10] except `prob-lf-03`.
- Start positions (in `render.handles` and `render.marker`; deterministic): with centre `(cx, cy)` = the range midpoints rounded to the `grid_step` lattice, two-handle modes start with H1 = `(cx - s, cy)` and H2 = `(cx + s, cy)` (a horizontal line, never correct because targets are non-horizontal), `s = grid_step`; if either handle sits on a given point, both shift up by `s` until neither does. The one-handle `build_line` (`fixed_slope`) starts at the given point plus `(s, 0)` (minus if that leaves the range). `find_intersection` starts at the centre, shifted by `+s` in x if that is the intersection. The line marker (`read_slope_intercept`, `model_situation`, `investigate`) starts at the leftmost lattice x of the visible line whose point is on neither axis (x is not 0 and y is not 0), snapped to `grid_step` (ruling D-S13-03, cycle 38: a start position must never display a value the student is asked to read; the start is the left end whenever that end is off both axes, which holds for every bank item except `prob-lf-03`, where x = 0 is the intercept, so its start is x = 1, point `(1, 15)` with `grid_step` 1).

### Server-only fields per mode

| Mode | `student_acts` | `reveals_method` | `reveals_solution` | `min_rung` | Server-only | Client `render` (always built by the gateway, never copied from `params`) |
| --- | --- | --- | --- | --- | --- | --- |
| `explore` | yes | no | no | 1 | none | grid, ranges, axis keys; two free handles; the live line through them; coordinate readout of each handle only (no slope or intercept readout); `show_axis_points` draws the crossings of the student's own line as unlabelled marks. Not built in slice 13 |
| `build_line` | yes | no | no | 1 | target line (`m`, `b`) derived from `points` and `fixed_slope` | grid, `points` with `point_labels`, `fixed_slope` as a stated given, handle start positions; no equation, no `m`, no `b` |
| `fit_line` | yes | no | no | 1 | target `m`, `b` | grid, `points` (data), handle start positions |
| `read_slope_intercept` | yes | no | no | 1 | `lines[].m`, `lines[].b` | `segments` (the line as drawn geometry: endpoints clipped to the plot), the marker with its start position; no equation text, no axis-point marks or labels |
| `find_intersection` | yes | no | no | 1 | the intersection point, `m`, `b` | `segments` for both lines with legend ids `l1`, `l2`; the free marker start |
| `model_situation` | yes | no | no | 1 | `lines[].m`, `lines[].b` | `segments`, the marker, axis keys |
| `investigate` | yes | no | no | 1 | `lines[].m`, `lines[].b`, intercepts | `segments`, the marker |
| `show_solution` | no | yes | yes | 4 | none | the labelled solution (below); rung 4 or worked-example mode only |

`reveals_method` is false for the student-acting modes (they show geometry only) and true for `show_solution`, per README S1a. The manifest block for the developer is in the checklist.

`render` shape (JSON; every number is finite and rounded to 6 decimals; no field named `m`, `b`, `slope`, `intercept`, `equation`, `solution`, `intersection` or `answer`):

```json
{"x_range": [-10, 10], "y_range": [-19, 29], "grid_step": 1,
 "axis": {"x": "x", "y": "y"},
 "points": [{"label": "A", "x": 2, "y": 5}],
 "fixed_slope": null,
 "handles": [{"id": "h1", "x": -1, "y": 5}, {"id": "h2", "x": 1, "y": 5}],
 "marker": null,
 "snap": 1,
 "segments": [{"id": "l1", "x1": -10, "y1": -15, "x2": 10, "y2": 25}]}
```

`snap` is the lattice of handles and the free marker: `grid_step` for `build_line`, `grid_step / 2` for `fit_line` and `find_intersection`. The line marker (`marker` with `on_segment: "l1"`) snaps in x to `grid_step`; its y is interpolated along the segment. `points` is present only in `build_line` and `fit_line` (given data); `handles` only in `build_line`, `fit_line`, `find_intersection` (as one marker) and `explore`; `segments` only in the line-reading modes and `find_intersection`; `fixed_slope` only in `build_line`. The leak guard (`answer_leak_guard`, before rung 4) searches the serialized render and the SSE part for the item's canonical `equation`, `ordered_pair` and `point_set` strings (for example `y = 3*x + 4`, `(2, 3)`) and for the keys listed above; it does not search for bare numbers (the slope `2` is also a grid value). Residual limit as in shared S4: the segment endpoints are geometry, an accepted exposure.

`show_solution` adds `solution` to `render` (built server-side only after the rung check):

```json
{"solution": {"lines": [{"id": "l1", "x1": -10, "y1": -15, "x2": 10, "y2": 25, "tex": "y = 2x + 5",
                         "axis_points": [{"axis": "y", "x": 0, "y": 5}, {"axis": "x", "x": -2.5, "y": 0}]}],
              "point": null}}
```

`lines` come from `params.lines`, or are derived from `points` (the line through them; with one point, `fixed_slope`). `point` is the intersection when two lines are given, else null. `tex` is produced by the formatter: slope 1 prints `x`, -1 prints `-x`, slope 0 is not used, intercept 0 is omitted, fractions print as `\frac{a}{b}x`, the minus sign is true minus in the isolate, no spaces added by the data. Axis points exist only for a non-horizontal line and only if inside the ranges. No solution steps and no method text (the tutor writes the explanation).

## Student interactions

All handles and the marker move by pointer drag, arrow keys (one `snap` per press; ArrowLeft and ArrowRight always mean smaller and larger x, in both languages, because the canvas is LTR) or the nudge pad (below). Positions are clamped to the resolved ranges and snapped to the lattice. A live readout shows the position of the focused or last moved handle as an isolated LTR unit, `{{ (2, 5) }}`. Only committed moves count (pointer up, Enter, a nudge-button press); a held arrow key commits on key release.

Nudge pad (dragging alternative, also the precision tool at 360 px where one grid step can be 15 px): one handle selector (radio group "Marker 1", "Marker 2") and four buttons that move the selected handle by one `snap`. Always rendered in the student-acting modes that have handles.

Event kinds sent by the client (shared S2; body model extension in the checklist):

| Mode | `interaction` (result `none`, no payload) | `answer_submitted` payload | `reset` |
| --- | --- | --- | --- |
| `build_line` | each committed move | `{handles: [[x, y], [x, y]]}`; one-handle variant `{handles: [[x, y]]}` | yes |
| `fit_line` | each committed move | `{handles: [[x, y], [x, y]]}` | yes |
| `find_intersection` | each committed move | `{point: [x, y]}` | yes |
| `read_slope_intercept`, `investigate`, `model_situation` | each committed marker move | none: no Check button; the answer is typed or chosen in the chat and graded by the answer checker | no |

- "Check" is enabled only when the two handles of `build_line` and `fit_line` are at different positions (and, for `fit_line`, at different x), or the one-handle `build_line` handle is not on the given point. A disabled Check is the only validation message (no error text).
- Read modes: one path to the answer, the chat, so the number never appears in an event. The marker readout is an instrument: it shows the marker position only (for `y = 2x + 5` the student sees `(0, 5)` when they put the marker at x = 0; that is reading the graph, the intended activity, and the template never states it).
- "Reset" returns handles to the start positions and emits `reset`.
- Client throttle: at most 1 `interaction` per second; the server accepts at most 60 events per artifact and ignores the rest with `{"result": "none"}` (no error).
- `explore` is specified for completeness and not built in slice 13 (`SUPPORTED_MODES` excludes it). Its readout is coordinates only: a slope-and-intercept readout would auto-solve any problem the student re-plots by hand, which only rung 4 may do (artifact-template-spec rule 3).

### Answer check (server only; exact arithmetic, never the client)

Coordinates are converted with `fractions.Fraction` (every lattice value is exactly representable: multiples of 0.5 times an integer step). The server rejects with 422 `params_invalid` a handle or marker outside the resolved ranges or off the lattice, a wrong number of handles, or a one-handle variant on a two-point item. Result labels follow D-S10-12: the label is decided by the correctness of the answer alone; `mc_id` is a separate field and never changes the label. `partial` exists only for multi-part answers with at least one correct component (D-S10-12 rule 1); a single-answer check yields only `correct` or `incorrect`.

| Mode | Components | `correct` | `partial` | `incorrect` |
| --- | --- | --- | --- | --- |
| `build_line`, two or more given points | one component per given point: the drawn line through the two handles passes through it (cross-product exactly 0) | all given points on the line | at least one but not all given points on the line | none on the line |
| `build_line`, one point with `fixed_slope` (single answer) | the line through the given point and the handle has slope equal to `fixed_slope` | yes | never | no (a handle at the given point cannot be submitted) |
| `fit_line` | slope of the drawn line equals the target slope; y-intercept equals the target intercept (the handles are on the 0.5 lattice, so both are exact rationals; a vertical drawn line cannot be submitted) | both | exactly one of the two | neither |
| `find_intersection` | x of the marker equals the intersection x; y equals the intersection y (exact on the lattice, no tolerance) | both | exactly one | neither |

Why `partial` in `build_line` is per given point: a line through exactly one of two points is the "right start, wrong slope" state and the ladder question is different from "nothing right". Note the consequence stated in the number-line spec (ladder doc 6b): `partial` does not count toward `wrong_streak`; a student who repeats the same partial still escalates through `long_pause`, `help_request` and `negative_reply`.

`mc_id` rule (data-driven, no hardcoded misconception in code): for each entry of the item's `common_errors`, collect every string value (the `wrong_answer` itself or the values of its dict) that parses as a linear equation `y = ...` (same linear parser as the answer checker; anything else is ignored) and, separately, every value that parses as an ordered pair. `build_line` and `fit_line`: `mc_id` is the entry whose line has exactly the slope and intercept of the drawn line. `find_intersection`: `mc_id` is the entry whose ordered pair equals the marker. No match gives `mc_id: null`. `mc_id` is set for `partial` and `incorrect` results, never for `correct`, and only when the MC is in the item's own `common_errors` (so it is linked to the skill). In the one-handle `build_line` the drawn line always passes through the given point, and the item's common-error line does not, so `mc_id` is always null there.

Distractors mapped to misconceptions (the "distractors" of this template are the common wrong constructions, matched from item data):

| Item | Student construction (handles or marker) | Result | `mc_id` |
| --- | --- | --- | --- |
| `prob-le-02` (A(2,5), B(4,11)) | (2,5), (5,6): slope 1/3 through A | `partial` | `MC-slope-is-run-over-rise` |
| `prob-le-02` | (2,1), (5,2): the line `y = x/3 + 1/3` (points entered as (y, x)) | `incorrect` | `MC-swap-x-y` |
| `prob-le-03` (C(-1,-1), D(2,5)) | (-1,-1), (1,0): slope 1/2 through C | `partial` | `MC-slope-is-run-over-rise` |
| `prob-le-04` (A(1,4), B(5,-4)) | (1,4), (5,2): slope -1/2 through A | `partial` | `MC-slope-is-run-over-rise` |
| `prob-le-04` | (2,2), (4,1): the line `y = -x/2 + 3` | `incorrect` | `MC-swap-x-y` |
| `prob-lf-02` (data on `y = 3x + 4`) | (0,0), (1,3): `y = 3x`, through the origin | `partial` (slope right) | `MC-linear-always-through-origin` |
| `prob-lf-02` | (0,3), (1,7): `y = 4x + 3`, slope and intercept swapped | `incorrect` | `MC-intercept-is-slope` |
| `prob-sy-01` (lines cross at (2,3)) | marker (3,2) | `incorrect` | `MC-ordered-pair-reversed` |
| `prob-sy-01` | marker (2,4) or (3,3) | `partial` | null (the catalog has no entry for a one-coordinate slip; the item's `x = 2` entry is a typed answer, not a marker) |
| `prob-le-01` (A(2,5), slope 3) | any wrong handle | `incorrect` | null |

The read items (`prob-lf-01`, `-03`, `-04`) have misconceptions in their typed answers (`MC-intercept-is-slope`, `MC-linear-always-through-origin`), detected by the chat answer checker and the diagnostic agent, not by the artifact. The stored event keeps `template_id`, `kind`, `result`, `attempt_n`, `step_index` (null), `mc_id`; handles, markers and coordinates are compared and dropped.

The artifact result never closes the problem: the problem's own answer (an equation, an ordered pair, a number) is typed or chosen in the chat and graded by the answer checker. An artifact `correct` counts as a correct step for the ladder (resets `wrong_streak`, may de-escalate one rung per the ladder rule); the Orchestrator then asks for the answer in writing (this also exposes `MC-ordered-pair-reversed` and equation-form errors in text, which a drawing cannot show).

## Tutor feedback hooks

- Neutral feedback only at rungs 1 to 3: the client shows exactly one of `gr.feedbackCorrect`, `gr.feedbackPartial`, `gr.feedbackIncorrect`, chosen from the result alone. No reason, no corrected value, no hint about which point or which axis (shared S1a last paragraph). Wording of what to ask next comes from the item's data and the ladder prompt, never from template text.
- `answer_submitted` + `incorrect` counts toward `wrong_streak`; `partial` and `none` do not; `correct` resets it (ladder doc 6b; the routes call `on_artifact_answer` for `correct` and `incorrect` only). Every submitted answer, `partial` included, calls `end_pause` (D-S12-01, fixed in cycle 35), so the next `long_pause` can register; `partial` does not touch `wrong_streak`.
- `interaction` and `reset` carry `result: none`, never feed the ladder signals and have no teacher row (no label); each `interaction` resets `long_pause` (config `long_pause_rules.reset_by: artifact_event`). The tutor opening the artifact does not reset it (`artifact_shown_resets_long_pause: false`). The 90 s (basic 120 s) thresholds are unchanged; a student who stops touching the grid for that long fires `long_pause` like any silent student. In-progress drag: the client sends no per-pixel events, so a drag or held key is not visible to the server; a single drag is seconds, far below the threshold, and no extra rule is added (the config's `artifact_interaction_in_progress` suspension is satisfied by the commit-on-release rule).
- Rung use (ladder doc, per problem, rung 1 at every new problem):

| Rung | Use of the template |
| --- | --- |
| 1 Socratic | The item's own student-acting mode is attached; the tutor asks about the picture ("where does the line cross the y axis?", "which two points define it?"). No solution-revealing mode. |
| 2 Guided walkthrough | Same instance and mode; one nudge per step in the chat ("move the first marker onto A"), the student acts, no second artifact mode. |
| 3 Reinforcement | The follow-up is a `check` or `stepping_stone` item; in the v0.9 bank all of them use `quick-quiz`, so function-grapher is not opened at rung 3. |
| 4 Full solution | The Orchestrator may switch the same instance to `show_solution` (rung 4 or worked-example mode; the template never switches itself; a request at rungs 1 to 3 is `mode_not_allowed_at_rung`), then returns to rung 3 with a quiz item. |

- Teacher view: one `artifact_interaction` row per `answer_submitted` or `reset` with the template name and `correct`, `wrong`, `partial` or `reset`; an `interaction` has no row; the misconception shows only in the `misconception` row (teacher-view spec 4.6, row cap 8).
- A stepping stone for `alg-8-line-equation` may re-use the template with the one-point `build_line` (as `prob-le-01`).

## i18n / RTL

- Axes, tick numbers (true minus U+2212 as SVG `<text>`, digits only), point labels (Latin capitals), the plotted lines, handles and the coordinate readout sit in the `dir="ltr"` canvas and are never mirrored in Hebrew: x grows to the right, y grows upward, the y axis is on the left in both languages (AC-17.3, hebrew-math-rtl rule 7).
- Axis names are HTML captions outside the canvas from the keys below, never SVG text. The readout and any equation (`tex` in `show_solution`) are isolated LTR units rendered by the KaTeX isolate; sentence punctuation stays outside the unit (hebrew-math-rtl rules 2 and 5).
- Hebrew letters never label points (Latin capitals only; AC-06.5). Legend ids are `l1`, `l2` (Latin).
- Nudge buttons and the direction words use "decrease" and "increase", never "left" and "right" in Hebrew text; the arrow glyph on the button is physical and never mirrored.

### Strings (all `verified: false`; design defaults for teacher and native-speaker review; math terms only via the glossary; `{term:id}` resolves from the glossary, `{v}` is an LTR isolate holding `x` or `y`, `{pt}` an isolate `(2, 5)`, `{label}` a Latin capital, `{id}` is `l1` or `l2`, `{m}` an isolate number, `{n}` a digit)

| Key | Hebrew | English | Glossary terms |
| --- | --- | --- | --- |
| `gr.title` | `{term:coordinate-plane}` | `{term:coordinate-plane}` (Coordinate plane) | `coordinate-plane` |
| `gr.axis.x` / `gr.axis.y` | `{term:axis} {v}` | `{v} {term:axis}` | `axis` |
| `gr.axis.time` | `{term:time}` | `{term:time}` | `time` (new, unverified) |
| `gr.axis.distance` | `{term:distance}` | `{term:distance}` | `distance` (new, unverified) |
| `gr.axis.price` | `{term:price}` | `{term:price}` | `price` |
| `gr.markerName` | סמן {n} | Marker {n} | none (UI wording, not a math term; native review) |
| `gr.readout` | {name} ב-{pt} | {name} at {pt} | none |
| `gr.legendLine` | `{term:line}` {id} | `{term:line}` {id} | `line` |
| `gr.describeLine` | ה`{term:line}` {id} משורטט על ה`{term:coordinate-plane}`. | The `{term:line}` {id} is drawn on the `{term:coordinate-plane}`. | `line`, `coordinate-plane` |
| `gr.describePoint` | `{term:point}` {label} ב-{pt} | `{term:point}` {label} at {pt} | `point` |
| `gr.fixedSlope` | ה`{term:slope}` של ה`{term:line}` הוא {m} | The `{term:slope}` of the `{term:line}` is {m} | `slope`, `line` |
| `gr.nudgeDec` | הקטנת {v} | Decrease {v} | none |
| `gr.nudgeInc` | הגדלת {v} | Increase {v} | none |
| `gr.check` | בדיקה | Check | none |
| `gr.reset` | איפוס | Reset | none |
| `gr.feedbackCorrect` | נכון | Correct | none |
| `gr.feedbackPartial` | יש כאן חלק נכון. נסו שוב. | Part of this is right. Try again. | none |
| `gr.feedbackIncorrect` | עדיין לא. נסו שוב. | Not yet. Try again. | none |
| `gr.solutionPoint` | `{term:intersection-point}`: {pt} | `{term:intersection-point}`: {pt} | `intersection-point` |
| `gr.solutionAxisPoint` | `{term:intersection-point}` עם `{term:axis}` {v}: {pt} | `{term:intersection-point}` with the {v} `{term:axis}`: {pt} | `intersection-point`, `axis` |
| `gr.failedToRender` | לא הצלחתי להציג את ה`{term:graph}`. נמשיך בלי `{term:graph}`. | I could not show the `{term:graph}`. Let's continue without it. | `graph` |
| teacher name (`teacher_strings.yaml`, key `function-grapher`) | מערכת צירים | Coordinate plane | `coordinate-plane` |

Rules: no sentence is assembled from fragments except by these keys; no string states `m`, `b`, the equation, an intercept or the intersection before rung 4 (the `gr.describe*` keys list positions the student chose and line ids only); feedback lines are short, no exclamation, no praise-by-ability words; plural Hebrew forms are not used in strings (the resolver has no plural form), which is why `gr.describeLine` is per line. Open items for a teacher: the word "גרף" versus "תרשים" for the function graph, the words "זמן" and "מרחק" as axis names, and whether "סמן" is the right everyday word for a draggable marker. New glossary terms in v0.9 for this template: `time` (זמן) and `distance` (מרחק), `verified: false`.

## Accessibility

Handles and the line marker are focusable controls, `role="slider"` with two-axis arrow-key operation for handles (and x-only arrows for the line marker) and `aria-valuetext` from `gr.readout` ("Marker 1 at (2, 5)"). Tab moves between handles, the nudge pad, Check and Reset; Enter commits; Escape reverts the last uncommitted move. The nudge pad is the non-drag alternative. Lines differ by dash pattern and thickness in addition to color when two are shown, each with a legend label `l1`, `l2` in a caption. Grid lines are low-contrast decoration (`aria-hidden`); data points, lines and handles meet 3:1 against the background. The live text description (`aria-describedby`, also the AC-20.4 fallback) lists, via the `gr.describe*` keys, the number of lines drawn, the given points with their labels and the current positions of the handles or marker; it never names `m`, `b`, an intercept or the intersection before rung 4. Target size 40 px or more; handle hit area 44 px; no color-only meaning (given points are filled with a label, student handles are rings with a number).

## Privacy

Shared S6. Handle and marker positions are transient content, compared on the server and discarded. Stored events: `template_id`, `kind`, `result`, `attempt_n`, `step_index` (null) and an optional `mc_id` only. No coordinates, no handles and no equation strings appear in any event, log line or the teacher view. `interaction` events carry no payload at all.

## Tests

Shared S7, plus (fixtures from `curriculum/v0.9/problems`):
1. Schema: all 9 function-grapher items of the v0.9 bank validate (and still validate with the `axis_label_keys` added to `prob-lf-03`); the schema rejects `build_line` without `points`, a two-line `read_slope_intercept` (constraint 5), a `find_intersection` with parallel lines or an intersection off the lattice, a `fixed_slope` of 0, a non-Latin or repeated point label, `explore` with `lines`, `m` = 0.3 (not a multiple of 0.25), a `build_line` with two points and `fixed_slope`, a one-point `build_line` without it, a vertical or horizontal target.
2. Resolved ranges: the render of each of the 9 items has the `y_range` listed above and the deterministic handle starts; `prob-lf-03` draws every second grid line (at most 40). The `prob-lf-03` line marker starts at `(1, 15)`, never at `(0, 12)` (D-S13-03); the pinned test `test_d_s13_03_prob_lf_03_marker_starts_at_x_0_where_the_intercept_is_read_out` is replaced by one asserting the start `(1, 15)`, and a general property test asserts that for every read-mode item the start point has x != 0 and y != 0.
3. Not mirrored: with `dir="rtl"` on the page the x tick labels increase left to right and the y axis is on the left (assert the DOM x-coordinates of the tick elements); no Hebrew inside any SVG `<text>`; minus signs are U+2212.
4. Leak: no `m`, `b`, equation string, intercept coordinate or intersection point appears in the SSE payload or DOM of any student-acting mode before rung 4 (search the serialized payload and `innerHTML` for the item's canonical equation, ordered-pair and point-set strings and for the forbidden key names); `show_axis_points: false` and the missing field render identically (no axis marks) in `read_slope_intercept` and `investigate`; `show_solution` is rejected at rungs 1 to 3 (`mode_not_allowed_at_rung`) and accepted at rung 4 and in worked-example mode, and its render contains the `tex` and axis points.
5. Grading table, exact values, per item listed in "Distractors mapped to misconceptions": `prob-le-02` (2,5)+(4,11) and the swapped handle order `correct`; (2,5)+(3,8) `correct` (same line); (2,5)+(5,6) `partial` + `MC-slope-is-run-over-rise`; (2,1)+(5,2) `incorrect` + `MC-swap-x-y`; (0,1)+(1,4) `incorrect` with `mc_id` null; (2,5)+(2,5) is 422. `prob-le-01`: (2,5)+handle (1,2) and (3,8) `correct`, (3,7) `incorrect`. `prob-lf-02`: (0,4)+(2,10) `correct`; (0,0)+(1,3) `partial` + `MC-linear-always-through-origin`; (0,3)+(1,7) `incorrect` + `MC-intercept-is-slope`; (0,4)+(1,5) `partial` with null; (0,5)+(1,8) `partial` with null. `prob-sy-01`: (2,3) `correct`; (3,2) `incorrect` + `MC-ordered-pair-reversed`; (2,4) and (3,3) `partial`; (1,1) `incorrect`; (2.5,3) accepted by the lattice and `partial`.
6. Properties: no stored event has `mc_id` on a `correct` result; no stored event or log line contains a coordinate, handle or equation; a `partial` result is never produced for the one-handle `build_line` or in any read mode; the same construction returns the same result and `mc_id` on repeat (determinism); out-of-range or off-lattice coordinates give 422 and no event.
7. Ladder: `partial` does not advance `wrong_streak`; `incorrect` does by 1; `correct` resets it; an `interaction` resets `long_pause` and the `artifact_shown` event does not; a scripted wrong answer then `show_solution` at rung 1 is refused and logs `artifact_failed` with `mode_not_allowed_at_rung`.
8. Keyboard: move both handles to the given points and check using the keyboard only; one event per committed move, none per arrow repeat during a held key until release (throttle test); Escape reverts; the nudge pad completes the same flow with no drag.
9. Read modes: no Check button; the marker readout shows only the position; the typed answer path (`prob-lf-01`, slope 2) is graded by the chat answer checker and the artifact emits `interaction` only.
10. Range edge cases: a handle drag outside the range clamps; a line leaving the plot is clipped to the canvas with no overflow outside the SVG; 1280x720 and 360 px fit.
11. Strings: every `gr.*` key exists in `he.json` and `en.json`, is `verified: false` in `strings.meta.json`, every `{term:id}` resolves in the glossary (v0.9 adds `time`, `distance`), and no `gr.*` string contains "left"/"right" words in Hebrew or the words "slope"/"שיפוע" in a context that names a value.

## Slice 13 spec (cycle 35; Tier 1) - which problems use it, and the implementation checklist

Owner: learning-designer. Applies `loop-plugin:artifact-template-spec`, `hebrew-math-rtl`, `escalation-ladder`, `minors-privacy`.

### Problems that use it (v0.9 bank; role main, all `verified: false`)

| Item | Skill | Diff | Mode and `params` | The student's artifact action | The problem answer (chat) | Artifact result feeds |
| --- | --- | --- | --- | --- | --- | --- |
| `prob-lf-01` | `alg-8-linear-function` | 1 | `read_slope_intercept`, `lines [{2,5}]` | move the marker along the line; read where it meets the axis and the rise per step | slope 2; y intercept (0, 5) | `interaction` only |
| `prob-lf-02` | same | 2 | `fit_line`, 4 points | place two handles on the data; Check | rate of change 3; `y = 3x + 4` | `answer_submitted` (partial or incorrect may carry an `mc_id`) |
| `prob-lf-03` | same | 2 | `model_situation`, `lines [{3,12}]`, `x_range [0,10]`, `axis_label_keys {x: distance, y: price}` (added in v0.9) | move the marker; read price at 5 km | `y = 3x + 12`; 27 | `interaction` only |
| `prob-lf-04` | same | 3 | `investigate`, `lines [{-2,6}]` | read slope and axis crossings from the picture | slope -2; points (0,6), (3,0); `x < 3` | `interaction` only |
| `prob-le-01` | `alg-8-line-equation` | 1 | `build_line`, `points [[2,5]]`, `fixed_slope 3` | place one handle on a second point of the line | `y = 3x - 1` | `answer_submitted` (correct or incorrect, never partial) |
| `prob-le-02` | same | 2 | `build_line`, A(2,5), B(4,11) | place two handles on A and B | `y = 3x - 1` | `answer_submitted` |
| `prob-le-03` | same | 2 | `build_line`, C(-1,-1), D(2,5) | same | `y = 2x + 1` | `answer_submitted` |
| `prob-le-04` | same | 3 | `build_line`, A(1,4), B(5,-4) | same | `y = -2x + 6`; (3, 0) | `answer_submitted` |
| `prob-sy-01` | `alg-8-system-linear-eq` | 1 | `find_intersection`, `lines [{1,1},{-1,5}]` | drag the marker to the crossing; Check | `(2, 3)` | `answer_submitted` |

Check, stepping-stone and main items not in the table (`prob-lf-c1/c2/s1`, `prob-le-c1/c2/s1`, `prob-sy-02` onward, the quiz items) use `quick-quiz` or no artifact; this template is never used at rung 3 in the v0.9 bank. Not used by any v0.9 item: `explore`.

### What changed this cycle in the data (curriculum v0.9, still a draft)

`prob-lf-03` params gain `axis_label_keys: {x: distance, y: price}` (the situation is a taxi fare; the axes were unlabelled `x`, `y`). Glossary gains `time` and `distance`.

### Implementation checklist for the developer (in order)

1. Schema file: write `app/shared/artifact-schemas/function-grapher.schema.json` from the "Input schema" block above (add `$schema` and `$id`). Run the registry validator on all 9 items first; it must pass with no new keyword.
2. Manifest: add to `app/shared/artifact-schemas/manifest.yaml`:
   ```yaml
   function-grapher:
     schema_version: "0.1"
     modes:
       - {id: explore,              student_acts: true,  reveals_method: false, reveals_solution: false, min_rung: 1}
       - {id: build_line,           student_acts: true,  reveals_method: false, reveals_solution: false, min_rung: 1}
       - {id: fit_line,             student_acts: true,  reveals_method: false, reveals_solution: false, min_rung: 1}
       - {id: read_slope_intercept, student_acts: true,  reveals_method: false, reveals_solution: false, min_rung: 1}
       - {id: find_intersection,    student_acts: true,  reveals_method: false, reveals_solution: false, min_rung: 1}
       - {id: model_situation,      student_acts: true,  reveals_method: false, reveals_solution: false, min_rung: 1}
       - {id: investigate,          student_acts: true,  reveals_method: false, reveals_solution: false, min_rung: 1}
       - {id: show_solution,        student_acts: false, reveals_method: true,  reveals_solution: true,  min_rung: 4}
     events: [interaction, answer_submitted, reset]
   ```
3. Backend `artifacts/function_grapher.py` (mirror `number_line.py`): `TEMPLATE_ID`, `SCHEMA_VERSION`, `SUPPORTED_MODES` = all modes except `explore`; `build(item, lang, rung, mode=None, worked_example=False)` calls `check_mode_for_rung` then `validate_params`, then the constraints 1 to 6 (raise `ArtifactError("params_invalid")`); resolves ranges and start positions exactly as specified; builds `render` per mode (never copying `params`); `submit(allow, ...)` grades with `Fraction`; `reset(allow)`; `interaction(allow)` returns an event with `result: none`, no payload. Reuse the linear-equation parser of the answer checker for the `mc_id` matching; do not hardcode MC ids.
4. `show_solution`: build `render.solution` (lines with `tex`, axis points, intersection) only after the rung check; the formatter rules are in "Input schema".
5. Leak guard: extend the existing guard with the canonical-string search and forbidden keys listed under `render` (no bare-number search).
6. API (`api/routes.py`): extend `QuizAnswer` (extra=forbid) with `kind` `interaction`, `handles: list[tuple[number, number]]` (0 to 2 items, each in [-50, 50], `allow_inf_nan=False`, strict numbers) and `point: tuple[number, number] | None`; route `function_grapher.FunctionGrapherArtifact` in `answer_artifact`; `interaction` returns `{"result": "none"}` and records the event (and resets the long_pause timer); `partial` must not call `on_artifact_answer` (it does call `end_pause`, as every submitted answer does: D-S12-01, done); add `function_grapher` to `_artifact_part` (template and `SUPPORTED_MODES` check) and to the registry of session artifact types (`session/store.py`); cap 60 events per artifact.
7. Frontend `artifacts/FunctionGrapher.tsx`: SVG canvas `dir="ltr"` (no mirroring transform), HTML axis captions, KaTeX isolate overlay for readouts and `tex`; handles with pointer drag, arrow keys, Escape; nudge pad (handle selector radio group plus four buttons); the 1 per second client throttle; Check enabled per the rules; three neutral feedback lines only; thinned grid; 44 px hit areas; dash pattern per line plus legend.
8. i18n: add the `gr.*` keys to `en.json` and `he.json`, add each to `strings.meta.json` with `he: false, en: false`, regenerate `terms.generated.ts` for `time` and `distance` from the v0.9 glossary, add `function-grapher` (he "מערכת צירים", en "Coordinate plane") to `backend/data/teacher_strings.yaml` and keep its test in step with the glossary term `coordinate-plane`.
9. Wiring: the tutor session already attaches the item's `artifact` at problem start through `_artifact_part`; add the 9 items' scripted artifact messages only if a persona script needs them (the QA scenarios for P01 and the line-equation candidate decide; none is required by this spec).
10. Tests: backend tests for constraints, resolved ranges, grading table and `mc_id` matching (section Tests 5 and 6 verbatim), leak and rung tests; frontend tests for keyboard, nudge pad, RTL ticks; the shared S7 list; privacy storage snapshot.
11. Do not implement `explore` and do not add a slope or intercept readout to any mode.
