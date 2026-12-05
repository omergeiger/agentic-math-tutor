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
3. `mark_solution` checking: see the Slice 12 section below (component rule). For `x > 3`: {3, open, larger} is correct; {3, open, smaller} is `partial` (`mc_id` null for this item, no `common_errors`); {3, closed, larger} is `partial`; {3, closed, smaller} is `partial`; {2, open, larger} is `incorrect`. `prob-ie-02` fixture (`x < -3`): {-3, open, larger} is `partial` with `mc_id` `MC-no-flip-on-negative-multiply`.
4. `locate_value` tolerance: `sqrt(53)` is correct at 7.28 (tolerance 0.25) and incorrect at 7.9; `sqrt(49)` accepts exactly 7 within the snap.
5. Leak: `solution` and `mark` strings do not appear in the SSE payload or the DOM before rung 4; `show_solution` is rejected at rung 1 to 3.
6. Keyboard: the whole `mark_solution` flow (move, toggle, direction, check) completes with the keyboard only.
7. Range with 25 or more ticks thins its labels (a fixture `range: [-100, 100]` has no overlapping labels at 1280x720 and 360 px).

## Slice 12 spec (cycle 33; `alg-8-inequality-1var`, OQ-31 option a) - confirmed and completed

Owner: learning-designer. Applies `loop-plugin:artifact-template-spec`, `hebrew-math-rtl`, `minors-privacy`. The schema, server-only fields, interactions, i18n and accessibility above are confirmed unchanged for `mark_solution` and `show_solution`; this section adds what slice 12 needs and fixes one contradiction (result grading). Skill map v0.9 lists `alg-8-inequality-1var` with `artifact_templates: [number-line]` only; the equation-balancer is not offered for it (OQ-31).

### Params per problem (data, from `curriculum/v0.9/problems/alg-8-inequality-1var.yaml`; the template adds no content)
`artifact: {template: number-line, params: {mode: mark_solution, range: [lo, hi], solution: "<var> <op> <number>", closed: <bool>}}`. `step` default 1, `variable` default `x`. Rules: the solution is the FINAL simplified inequality (for `-2x > 6` it is `x < -3`); `range` contains the boundary with at least 2 ticks of margin on both sides (`prob-ie-02`: [-6, 6]); `closed` agrees with the operator (loader error otherwise); `basic` track uses `step: 1` and a range of at most 13 ticks. Server-only: `solution`, `closed`. The client gets `range`, `step`, `variable`; the inequality to solve is in the chat text. `show_solution` is offered only at rung 4 or in worked-example mode (`min_rung 4`, `reveals_solution`).

### Answer check (server only; `answer = {boundary, closed, direction}`)
Three gradable components against the parsed `solution`: boundary equals the number (exact for integers, within 1e-9 for decimals; snapped to ticks by the UI); `closed` equals the item's `closed`; `direction` (`larger` for `>`/`>=`, `smaller` for `<`/`<=`).
| Components | `result` |
| --- | --- |
| all three correct | `correct` |
| boundary wrong (whatever the others) | `incorrect` |
| boundary right and at least one of `closed`, `direction` wrong (D-S10-12 rule 1, multi-part) | `partial` |
Reason for the boundary gate: a ray direction on a wrong boundary is not independently meaningful and a coin-flip would otherwise score as partial credit. `mc_id` is set only when the (boundary, closed, direction) triple equals a `common_errors` entry parsed as a triple: for `prob-ie-02` the answer {-3, open, larger} (the typed `x > -3`) gives `partial` with `MC-no-flip-on-negative-multiply`; for `prob-ie-03` {-4, closed, larger} (`x >= -4`) gives `partial` with the same MC. An open/closed error has no catalog misconception (the skill has one linked MC; a second MC for open versus closed circle is recommended, not added here), so `mc_id` is null. Equivalent inequalities are not accepted as typed text: the template takes only the three components. The stored event keeps `template_id`, `kind`, `result`, `attempt_n`, `mc_id` (privacy: values discarded).
Ladder consequence (6b, 6c): `partial` does not count toward `wrong_streak`; it is a non-final answer. A student who keeps submitting the same `partial` still escalates through `long_pause`, `help_request` and `negative_reply`; the QA scenario for P05 must include one such path. Hand this to the developer as a known property, not a defect.

### Sign flip is a ladder matter, not a template matter
The template never shows, hints or animates the flip, and its feedback at rungs 1 to 3 is only one of the three neutral lines below (no reason, no corrected value, no arrow hint). The reversal is taught by the tutor's ladder questions, which come from the item and the misconception catalog data (`MC-no-flip-on-negative-multiply` diagnostic: test x = 0 and x = -5 in `-2x > 6`; stepping-stone pool `prob-ie-s1`, `prob-ie-s2`; remediation "substitution test values; number line"), never from template text. Rung use: rung 1 the student acts on the line; rung 2 the guided walkthrough asks the substitution question and lets the student re-mark; rung 3a stone; rung 4 `show_solution` (ray plus boundary drawn, still no method text). Teacher path shows only the template name and "wrong" or "partial" (teacher-view spec 4.6).

### Strings (all `verified: false`; Hebrew and English are design defaults for teacher confirmation; math terms only via the glossary)
| Key | Hebrew | English | Glossary terms |
| --- | --- | --- | --- |
| `nl.title` | ציר המספרים | Number line | `number-line` |
| `nl.openToggle` | עיגול ריק (הנקודה לא נכללת) | Open circle (the point is not included) | `open-circle` (new, unverified) |
| `nl.closedToggle` | עיגול מלא (הנקודה נכללת) | Closed circle (the point is included) | `closed-circle` (new, unverified) |
| `nl.dirSmaller` | לכיוון ערכים קטנים יותר | Toward smaller values | none |
| `nl.dirLarger` | לכיוון ערכים גדולים יותר | Toward larger values | none |
| `nl.rayLabel` | הקרן המסומנת | The shaded ray | `ray` (new, unverified) |
| `nl.check` | בדיקה | Check | none |
| `nl.reset` | איפוס | Reset | none |
| `nl.handleValueText` | הגבול ב-{n}, {state} | Boundary at {n}, {state} | none (`{state}` is `nl.openToggle` or `nl.closedToggle` short form) |
| `nl.feedbackCorrect` | נכון | Correct | none |
| `nl.feedbackPartial` | יש כאן חלק נכון. נסו שוב. | Part of this is right. Try again. | none |
| `nl.feedbackIncorrect` | עדיין לא. נסו שוב. | Not yet. Try again. | none |
| `nl.failedToRender` | לא הצלחתי להציג את ציר המספרים. נמשיך בלי הציר. | I could not show the number line. Let's continue without it. | `number-line` |
| `artifactName_number-line` (teacher view) | ציר המספרים | Number line | `number-line` |
Rules: the direction labels say "smaller/larger values", never "left/right" in Hebrew (existing i18n rule); `{n}` is a digit in an LTR isolate with a true minus sign; the inequality in captions stays a `{{ x < -3 }}` LTR unit. The feedback lines are short, no exclamation and no praise-by-ability words. Open item for a teacher: choose between עיגול ריק/מלא and עיגול פתוח/סגור (glossary notes), and confirm "קרן".

### Added tests (slice 12)
8. Grading table: all 8 combinations of (boundary right/wrong) x (closed right/wrong) x (direction right/wrong) on `prob-ie-02` and `prob-ie-03` give the result in the table above; `mc_id` set only for the two `common_errors` triples.
9. Property: no stored event of `mark_solution` has `result: partial` with `mc_id` null unless boundary is right; no event contains `boundary`, `closed` or `direction` values.
10. Feedback never contains the corrected direction, the sign, or the word "flip"/"reverse" (scan of `nl.*` strings and of the template response body).
11. Ladder: P05 on `prob-ie-02` (typed or marked `x > -3`) yields `partial` + `MC-no-flip-on-negative-multiply`, a `misconception_detected` row after confirmation, a rung 1 ladder question from catalog data, and `show_solution` is refused at rungs 1 to 3.
12. Strings: every `nl.*` key exists in he and en, is `verified: false` in `strings.meta.json`, and every math term resolves in the glossary (v0.9: `open-circle`, `closed-circle`, `ray`, `number-line`).
