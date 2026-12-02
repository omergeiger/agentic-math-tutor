# function-grapher

Purpose: A coordinate grid where the student builds, reads, fits or investigates linear functions (slope, intercepts, a line through points, the intersection of two lines).
Skills: `alg-8-linear-function`, `alg-8-line-equation`, `alg-8-system-linear-eq`, `alg-8-linear-function-analysis`, `alg-8-lines-relative-position`, `alg-8-linear-applications`, `alg-7-coordinate-plane`, `alg-7-number-patterns`, `alg-7-proportional-relation`. Not for `alg-9-quadratic-function` in the demo (quadratics are outside this template's v0.1 scope; adding them is a new `schema_version`). Demo subset: three grade 8 skills (9 problem items in v0.3).
Grades / tracks: grades 7 to 8 (linear only); `basic` track keeps integer slopes and the standard grid, `advanced` may use fractional slopes.
Selection hint: use when the skill needs the picture to connect two representations (points and equation, slope and steepness, intersection and the solution of a system). The most visible artifact in the demo. Use `build_line` for "find the equation from two points", `read_slope_intercept` for slope and intercept questions, `find_intersection` for systems. Planner data: the problem's `artifact.params`. Tier 1.

## Input schema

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
    "points": {"type": "array", "maxItems": 6, "items": {"type": "array", "minItems": 2, "maxItems": 2, "items": {"type": "number", "minimum": -50, "maximum": 50}}},
    "point_labels": {"type": "array", "maxItems": 6, "uniqueItems": true, "items": {"type": "string", "pattern": "^[A-Z]$"}},
    "fixed_slope": {"type": "number", "minimum": -20, "maximum": 20},
    "lines": {"type": "array", "minItems": 1, "maxItems": 3,
              "items": {"type": "object", "additionalProperties": false, "required": ["m", "b"],
                        "properties": {"m": {"type": "number", "minimum": -20, "maximum": 20},
                                       "b": {"type": "number", "minimum": -50, "maximum": 50}}}},
    "show_axis_points": {"type": "boolean", "default": true},
    "axis_label_keys": {"type": "object", "additionalProperties": false,
                        "properties": {"x": {"enum": ["x", "time", "quantity", "distance"]}, "y": {"enum": ["y", "cost", "amount", "height"]}}}
  },
  "allOf": [
    {"if": {"properties": {"mode": {"const": "build_line"}}}, "then": {"required": ["points"]}},
    {"if": {"properties": {"mode": {"const": "fit_line"}}}, "then": {"required": ["points"]}},
    {"if": {"properties": {"mode": {"enum": ["read_slope_intercept", "model_situation", "investigate"]}}}, "then": {"required": ["lines"]}},
    {"if": {"properties": {"mode": {"const": "find_intersection"}}}, "then": {"required": ["lines"]}},
    {"if": {"properties": {"mode": {"const": "show_solution"}}}, "then": {"anyOf": [{"required": ["lines"]}, {"required": ["points"]}]}}
  ]
}
```

Constraints beyond the schema: `x_range[0] < x_range[1]`, same for `y_range` (default: computed to contain all `points` and the lines' values over `x_range`, with a margin); at most 40 grid lines per axis; `point_labels` length at most `points` length; `find_intersection` needs exactly two lines with different `m`; `model_situation` needs `x_range[0] >= 0` when `axis_label_keys.x` is `time`, `quantity` or `distance`. Axis label keys are i18n ids, not free text; the situation itself is in the chat message. The v0.3 problems validate, for example `{points: [[2, 5], [4, 11]], point_labels: [A, B], mode: build_line}` and `{lines: [{m: 3, b: 12}], x_range: [0, 10], mode: model_situation}`.

### Server-only fields per mode

| Mode | `student_acts` | `reveals_solution` | Server-only | Client `render` |
| --- | --- | --- | --- | --- |
| `explore` | yes | no | none | grid, ranges; free movable points; live line through two placed points; slope and intercept readout allowed (no answer is at stake) |
| `build_line` | yes | no | the target line (`m`, `b`) derived from `points` and `fixed_slope` | grid, given `points` with `point_labels`, `fixed_slope` as a stated constraint; no equation, no `m`, no `b` |
| `fit_line` | yes | no | the best-fit `m`, `b` | grid and `points` (data) |
| `read_slope_intercept` | yes | no | `lines[].m`, `lines[].b` | the line as drawn geometry only (path endpoints at the plot edges); no equation text, no axis-point labels; `show_axis_points` false hides marked intercepts |
| `find_intersection` | yes | no | the intersection point | the two lines as drawn geometry |
| `model_situation` | yes | no | `lines[].m`, `lines[].b` | the line as drawn geometry, axis labels from keys, readout of the marker position only |
| `investigate` | yes | no | `lines[].m`, `lines[].b`, intercepts | the line as drawn geometry; `show_axis_points: false` removes the intercept markers |
| `show_solution` | no | yes | none | draws the labelled solution (the line with its equation, or the intersection point); rung 4 or worked-example mode only |

Answer-in-DOM limit: see shared S4. The accessible description in a line-reading mode says "a line is drawn on the grid" and gives the marker position the student chose, never the slope or intercept.

## Student interactions

- Move a labelled handle or marker by pointer drag or arrow keys (one `grid_step` per press; coordinates snap to the grid; a free point snaps to 0.5 of a step for `fit_line` handles). A live readout shows the marker position as an isolated LTR unit, `{{ (2, 5) }}`.
- `build_line`: two handles define the line drawn through them; the given points are drawn as targets with their Latin labels (or one given point plus `fixed_slope`, in which case a second handle is not needed and the student sets the line by a single handle at a slope-constrained position). "Check" emits `answer_submitted {answer: {handles: [[x,y],[x,y]]}}`; correct if the drawn line passes through every given point (and has `fixed_slope` when given).
- `fit_line`: two draggable handles set slope and intercept against the scattered points; "Check" is correct when the line passes through all points of a linear data set (the v0.3 item is exactly linear).
- `read_slope_intercept` and `investigate`: the student drags a marker along the line to find where it meets an axis or to read the rise per step, and enters nothing on the canvas; the answer is typed or chosen in the chat (the tutor asks "what is the slope?"), checked by the answer checker as a normal message. The artifact emits only `interaction` events here. (One path to the answer, so the number never appears in an event.)
- `find_intersection`: the student drags a marker to the point where the lines cross; "Check" emits `answer_submitted {answer: {point: [x,y]}}`, correct within half a grid step of the true intersection when it is exact on the grid, else within 0.25 step.
- `model_situation`: the student moves a marker along the line, the readout shows its position, and the question about the situation is answered in the chat; events as `read_slope_intercept`.
- `explore`: no check; interactions only.
- "Reset" returns handles to the start positions and emits `reset`. Only committed moves emit `interaction` (pointer up, Enter).

## Tutor feedback hooks

- `answer_submitted` + `incorrect` counts toward `wrong_streak`; in `build_line` a line that passes through the first point with the wrong slope is `partial` with the `mc_id` the item's `common_errors` lists when the swapped-axes or inverted-slope pattern matches (the server compares the student's line with the item's `common_errors` lines); otherwise `incorrect` with no `mc_id`.
- Interaction events in the investigating modes reset `long_pause`; their rate is not otherwise used for ladder signals.
- The Orchestrator can offer `explore` as a rung 1 or rung 2 aid for any of the three skills, and `show_solution` only at rung 4 or in worked-example mode.
- A stepping stone for `alg-8-line-equation` may re-use the same template with fewer points (a one-point `build_line` with `fixed_slope`, as `prob-le-01`).

## i18n / RTL

- Axes, tick numbers, point labels (Latin capitals), the plotted line and the coordinate readout all sit in the `dir="ltr"` canvas and are never mirrored in Hebrew: x grows to the right, y grows upward, in both languages (AC-17.3, hebrew-math-rtl rule 7). The y axis is on the left in both languages.
- Axis names come from i18n keys naming glossary terms (`term.x-axis`, `term.y-axis`, or the situation key from `axis_label_keys`); they are HTML captions outside the canvas, not SVG text. The readout and any equation (rung 4 `show_solution`) are isolated LTR units; sentence punctuation stays outside the unit (hebrew-math-rtl rule 2).
- Hebrew letters never label points (Latin capitals only; AC-06.5).

## Accessibility

Handles are focusable `role="slider"`-like controls (two-axis: arrow keys move in x and y, one `grid_step` each, with `aria-valuetext` "point A at 2, 5"); Tab moves between handles; Enter commits; Escape reverts the last move. Lines differ by dash pattern and thickness in addition to color when two are shown (and each line has a Latin legend label `l1`, `l2` in a caption). Grid lines are low-contrast decoration (`aria-hidden`); the data points and the line meet 3:1 against the background. The text description lists the chosen marker positions and the number of lines, never `m` or `b` before rung 4. Target size 40 px or more (handle hit area 44 px).

## Privacy

Shared S6. Handle and marker positions and the typed values are transient content; events keep `template_id`, `kind`, `result`, `attempt_n`, `step_index` and an optional `mc_id` only. No coordinates are logged.

## Tests

Shared S7, plus:
1. All 9 v0.3 function-grapher items validate and render in `he` and `en`; the schema rejects a two-line `build_line`, a `find_intersection` with parallel lines and a non-Latin point label.
2. Not mirrored: with `dir="rtl"` on the page the x tick labels are increasing left to right and the y axis is on the left (assert the DOM x-coordinates of the tick elements).
3. Leak: no `m`, `b`, equation string, intercept coordinate or intersection point appears in the SSE payload or DOM of `read_slope_intercept`, `find_intersection` and `investigate` before rung 4 (search the serialized payload and `innerHTML` for the item's values); `show_solution` is rejected at rung 1 to 3.
4. `build_line` check: the line through A(2,5) and B(4,11) is correct; swapping the axes (5,2),(11,4) is incorrect; slope inverted (`y = x/3`-type line) maps to the item's `common_errors` `mc_id` when listed.
5. `find_intersection` with `{m:1,b:1}` and `{m:-1,b:5}` accepts (2,3) and rejects (3,2) (swapped coordinates).
6. Keyboard: move both handles to the given points and check using the keyboard only; one event per committed move, none per arrow repeat during a held key until release (throttle test).
7. Range edge cases: `x_range` of `[0, 10]` with a negative handle position is clamped; a line leaving the plot is clipped to the canvas with no overflow outside the SVG.
