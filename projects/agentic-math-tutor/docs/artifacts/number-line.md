# number-line

Purpose: A horizontal number line where the student marks a solution set, locates a value (including a root) or orders points, so that sign, order and inequality direction are seen, not recited.
Skills: `alg-8-inequality-1var` (mark_solution), `num-8-roots` (locate_value), `num-7-negative-numbers`, `num-7-add-sub-integers`, `num-7-rational-fractions`, `num-7-abs-value`, `num-7-roots-intro`, `alg-8-linear-function-analysis`, `alg-7-coordinate-plane` (axis reading). Demo subset: `alg-8-inequality-1var`, `num-8-roots` (11 problem items in v0.3).
Grades / tracks: grades 7 and 8; all tracks (basic uses a narrow range and step 1; advanced may use decimals).
Selection hint: use at rung 1 in a student-acting mode when the skill is about order, sign or an inequality's solution set; the sign-flip item (`prob-ie-02`, `-2x > 6`) is the clearest ladder demo (P05). Do not use for systems or for deriving the algebraic steps (that is `equation-balancer`). Planner data: the problem's `artifact.params` and the skill's `artifact_templates`. Tier 1. Q-E (recommendation (b), README S1b): this is the artifact for inequalities in one variable; the equation balancer is not used for them.

## Input schema

```json
{
  "$id": "number-line", "type": "object", "additionalProperties": false,
  "required": ["schema_version", "range", "mode"],
  "properties": {
    "schema_version": {"const": "0.1"},
    "mode": {"enum": ["mark_solution", "locate_value", "compare_points", "show_solution"]},
    "range": {"type": "array", "minItems": 2, "maxItems": 2, "items": {"type": "number", "minimum": -100, "maximum": 100}},
    "step": {"type": "number", "enum": [0.5, 1, 2, 5, 10], "default": 1},
    "variable": {"type": "string", "pattern": "^[a-z]$", "default": "x"},
    "solution": {"type": "string", "pattern": "^[a-z] (<|>|<=|>=) -?[0-9]{1,3}(\\.[0-9]{1,2})?$"},
    "closed": {"type": "boolean"},
    "points": {"type": "array", "minItems": 2, "maxItems": 6, "uniqueItems": true, "items": {"type": "number", "minimum": -100, "maximum": 100}},
    "mark": {"type": "array", "minItems": 1, "maxItems": 3,
             "items": {"type": "string", "pattern": "^(-?[0-9]{1,3}(\\.[0-9]{1,2})?|-?[0-9]{1,3}/[0-9]{1,3}|sqrt\\([0-9]{1,4}\\))$"}},
    "tolerance": {"type": "number", "minimum": 0.05, "maximum": 1, "default": 0.25}
  },
  "allOf": [
    {"if": {"properties": {"mode": {"enum": ["mark_solution", "show_solution"]}}},
     "then": {"required": ["solution", "closed"]}},
    {"if": {"properties": {"mode": {"const": "locate_value"}}}, "then": {"required": ["mark"]}},
    {"if": {"properties": {"mode": {"const": "compare_points"}}}, "then": {"required": ["points"]}}
  ]
}
```

Constraints enforced beyond the schema: `range[0] < range[1]`, at most 25 ticks labelled at the given `step` (otherwise the template thins labels), `closed` matches the operator (`<=` and `>=` need `closed: true`, `<` and `>` need `closed: false`), every `points` and `mark` value lies inside `range`, `sqrt(n)` has `n` from 0 to 9999. The v0.3 problems validate: `{range: [-6, 6], solution: 'x > 3', closed: false, mode: mark_solution}`, `{range: [0, 10], mark: ['sqrt(53)'], mode: locate_value}`, `{range: [-4, 4], points: [-3, -1, 1, 3], mode: compare_points}`.

### Server-only fields per mode

| Mode | `student_acts` | `reveals_solution` | Server-only | Client `render` |
| --- | --- | --- | --- | --- |
| `mark_solution` | yes | no | `solution`, `closed` | `range`, `step`, `variable` (the inequality statement itself is in the chat message, not the artifact) |
| `locate_value` | yes | no | `mark` values | `range`, `step`, label key for the target (the problem text names the value, e.g. a root) |
| `compare_points` | yes | no | the sorted order | `range`, `points` (given data) |
| `show_solution` | no | yes | none | `range`, `step`, shaded ray and boundary drawn; rung 4 or worked-example mode only |

For `locate_value` the value to locate is stated in the problem text and is not an answer; `mark` is withheld only so that the tolerance check and the position of the correct tick are not in the DOM. The gateway's leak guard also refuses a `mark_solution` or `locate_value` payload that contains the answer string.

## Student interactions

- `mark_solution`: the student moves a boundary handle to a tick (pointer drag or arrow keys, one `step` per press), toggles the end point open or closed (button with text "open" and "closed" and different shapes, an unfilled and a filled circle), and picks the shaded direction (two buttons: toward smaller values, toward larger values; the arrow glyph on the canvas always points left or right, never mirrored). "Check" emits `answer_submitted {answer: {boundary, closed, direction}}`. Each committed change (pointer up, Enter on the handle, a toggle press) emits `interaction` with `result: none`.
- `locate_value`: the student drops a marker on the line (continuous position, snapped to 0.05). "Check" emits `answer_submitted {answer: {position}}`; the server compares with the true value (evaluated by sympy from `mark`) within `tolerance`. A position on the wrong side of the nearest integers (for a root) is `incorrect`; inside the tolerance is `correct`; between the tolerance and one `step` away is `partial`.
- `compare_points`: the student taps the points in increasing order (tap order shown as numbers 1 to n; tapping a chosen point removes it and later ones). "Check" emits `answer_submitted {answer: {order: [index...]}}`; `partial` when the order is correct up to the first swap.
- `show_solution`: no input; draws the solution set with its boundary label.
- "Reset" clears the student marks and emits `reset`. The maximum number of attempts is not a template matter; the Orchestrator decides.
- Server result and misconception hook: for `mark_solution` the server classifies a wrong answer against the item's `common_errors` (for example the right boundary with the wrong direction maps to `MC-no-flip-on-negative-multiply` for `-2x > 6`); the stored event carries `mc_id` only when the item's `common_errors` entry matches. Classification uses the typed values only on the server.

## Tutor feedback hooks

- `answer_submitted` + `incorrect` counts toward `wrong_streak`; `reset` and `interaction` do not. A direction error with the correct boundary is reported to the Orchestrator as `partial` with the matching `mc_id` so that the tutor's rung 1 question can be "what happens to the inequality sign when you divide by a negative number?" (the wording comes from the ladder prompt, not from the event).
- At rung 4 or in worked-example mode the Orchestrator may switch the same artifact instance to `show_solution`; the template never switches itself.
- `compare_points` and `locate_value` events feed the check question or stepping stone as a result (`correct` or `incorrect`, attempt number) only.

## i18n / RTL

- The line, ticks, tick numbers, negative signs, the boundary handle and the shaded ray live in the `dir="ltr"` canvas in both languages; the line is never mirrored in Hebrew (AC-17.3, hebrew-math-rtl rule 7). The smaller values are always on the left. Tick labels are plain digits with a true minus sign (U+2212) as SVG `<text>`; roots are drawn by the KaTeX isolate overlay (not inside the SVG).
- Captions ("number line", "open point", "closed point", "shade toward smaller values") are HTML outside the canvas from i18n keys that name glossary terms (`term.number-line`, `term.inequality`, `term.solution-set`); the direction buttons use the logical words "smaller" and "larger", never "left" and "right" in Hebrew text (the words would flip meaning relative to reading direction), plus the arrow glyph.
- The inequality shown in the caption (when shown) is an isolated LTR unit, `{{ x > 3 }}`, with ASCII operators converted to the display glyphs by the formatter, not in the data.

## Accessibility

The handle is a focusable `role="slider"` with `aria-valuemin`, `aria-valuemax`, `aria-valuenow` and `aria-valuetext` (for example "boundary at 3, point open"); arrow keys move one `step`, Home and End jump to the range ends, Enter commits, Escape cancels. The open and closed state is a toggle button with `aria-pressed`. The direction buttons form a radio group. The live description reads the current marks without naming the answer. Open and closed points differ by shape (filled and unfilled) and by text; the shaded ray differs from the unshaded line by thickness and a hatch pattern, not by color alone. Targets at least 40 px; the drag handle has a 44 px hit area.

## Privacy

Shared S6. The boundary, direction, position and order values are transient `answer` content: used for the check and discarded; the stored event has template id, kind, result, attempt number and `mc_id` only.

## Tests

Shared S7, plus:
1. All 11 v0.3 number-line items validate; `closed` and the operator agree; a mismatched pair is rejected.
2. Hebrew rendering: ticks in DOM order are increasing left to right with the page in `dir="rtl"`; the direction buttons do not use "left" or "right" in Hebrew strings; negative tick numbers keep their minus sign.
3. `mark_solution` checking: for `x > 3` the answer {boundary 3, open, toward larger} is correct; {boundary 3, open, toward smaller} is `partial`/`incorrect` with the mapped `mc_id` (`prob-ie-02` fixture: `x < -3` versus `x > -3`); {boundary 3, closed} is incorrect for a strict inequality.
4. `locate_value` tolerance: `sqrt(53)` is correct at 7.28 (tolerance 0.25) and incorrect at 7.9; `sqrt(49)` accepts exactly 7 within the snap.
5. Leak: `solution` and `mark` strings do not appear in the SSE payload or the DOM before rung 4; `show_solution` is rejected at rung 1 to 3.
6. Keyboard: the whole `mark_solution` flow (move, toggle, direction, check) completes with the keyboard only.
7. Range with 25 or more ticks thins its labels (a fixture `range: [-100, 100]` has no overlapping labels at 1280x720 and 360 px).
