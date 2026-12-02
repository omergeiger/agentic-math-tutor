# geometry-construction

Purpose: A labelled figure (triangles, a rectangle) where the student labels parts, measures, compares and constructs from given data, to see why a rule (Pythagoras, congruence) applies. Construct and measure only: no proofs, no trigonometry.
Skills: `geo-8-pythagoras`, `geo-8-triangle-congruence`, `geo-8-isosceles-special-segments`, `geo-8-triangle-similarity`, `geo-7-triangle-angle-sum`, `geo-7-triangle-types`, `geo-7-angles-basic`, `geo-7-parallel-lines-angles`, `geo-7-angle-bisector`, `geo-7-perimeter-area-polygons`, `geo-7-quadrilaterals`, `geo-7-circle-basics`. Outside v0.1 scope although the skill map lists the template: `geo-8-cylinder` (3D) and `geo-9-trigonometry-intro` (AC-06.6); `geo-9-circle-angles` (circles are not drawn in v0.1). Demo subset: `geo-8-pythagoras`, `geo-8-triangle-congruence` (10 problem items in v0.3).
Grades / tracks: grades 7 and 8; `basic` track uses the labelling and given-measure modes, `advanced` adds construction.
Selection hint: use when the skill depends on seeing a relation in a figure: which side is the hypotenuse, which parts correspond, whether given data fix one triangle or two. Persona P03 (Pythagoras, wrong hypotenuse) is the key demo. Do not use for proofs or for any skill in the AC-06.6 exclusion list. Planner data: the problem's `artifact.params`. Tier 2 (largest to build; the fallback is text-only for a skill, AC-11.8).

## Input schema

```json
{
  "$id": "geometry-construction", "type": "object", "additionalProperties": false,
  "required": ["schema_version", "mode"],
  "properties": {
    "schema_version": {"const": "0.1"},
    "mode": {"enum": ["label_legs_and_hypotenuse", "find_missing_side", "find_height", "compare_triangles",
                      "mark_corresponding_parts", "construct_both_with_given_data", "show_solution"]},
    "triangles": {"type": "array", "minItems": 1, "maxItems": 2, "items": {"$ref": "#/$defs/triangle"}},
    "rectangles": {"type": "array", "minItems": 1, "maxItems": 1, "items": {"$ref": "#/$defs/rectangle"}},
    "correspondence": {"type": "array", "minItems": 3, "maxItems": 3,
                       "items": {"type": "array", "minItems": 2, "maxItems": 2, "items": {"type": "string", "pattern": "^[A-Z]$"}}}
  },
  "$defs": {
    "triangle": {"type": "object", "additionalProperties": false, "required": ["labels"],
      "properties": {
        "labels": {"type": "string", "pattern": "^[A-Z]{3}$"},
        "type": {"enum": ["scalene", "isosceles", "equilateral", "right"]},
        "right_angle_at": {"type": "string", "pattern": "^[A-Z]$"},
        "sides": {"type": "object", "additionalProperties": false, "patternProperties": {"^[A-Z]{2}$": {"type": "number", "exclusiveMinimum": 0, "maximum": 100}}},
        "angles": {"type": "object", "additionalProperties": false, "patternProperties": {"^[A-Z]$": {"type": "number", "exclusiveMinimum": 0, "exclusiveMaximum": 180}}},
        "unknown": {"type": "string", "pattern": "^[A-Z]{2}$"},
        "draw_height_from": {"type": "string", "pattern": "^[A-Z]$"}
      }},
    "rectangle": {"type": "object", "additionalProperties": false, "required": ["labels"],
      "properties": {"labels": {"type": "string", "pattern": "^[A-Z]{4}$"},
                     "sides": {"type": "object", "additionalProperties": false, "patternProperties": {"^[A-Z]{2}$": {"type": "number", "exclusiveMinimum": 0, "maximum": 100}}},
                     "diagonal": {"type": "object", "additionalProperties": false, "patternProperties": {"^[A-Z]{2}$": {"type": "number", "exclusiveMinimum": 0, "maximum": 150}}}}}
  },
  "allOf": [
    {"if": {"properties": {"mode": {"enum": ["label_legs_and_hypotenuse", "find_missing_side", "find_height"]}}}, "then": {"anyOf": [{"required": ["triangles"]}, {"required": ["rectangles"]}]}},
    {"if": {"properties": {"mode": {"enum": ["compare_triangles", "construct_both_with_given_data", "mark_corresponding_parts"]}}}, "then": {"required": ["triangles"], "properties": {"triangles": {"minItems": 2}}}},
    {"if": {"properties": {"mode": {"const": "mark_corresponding_parts"}}}, "then": {"required": ["correspondence"]}}
  ]
}
```

Constraints beyond the schema: every side or angle key refers to vertices in that figure's `labels` (a side key is two of its letters), labels are unique across figures in one artifact, the given data is consistent (a triangle with `right_angle_at` satisfies Pythagoras when all three sides are given; the triangle inequality holds; angle sum under 180), `unknown` names a side without a length, and at most one `unknown` per triangle. Latin capital labels only (AC-06.5); no Hebrew letter ever labels a vertex. All v0.3 grade 8 items validate, for example `{triangles: [{labels: ABC, right_angle_at: C, sides: {AC: 3, BC: 4}, unknown: AB}], mode: label_legs_and_hypotenuse}` and `{triangles: [{labels: ABC, sides: {AB: 4, BC: 5, AC: 6}}, {labels: DEF}], correspondence: [[A, D], [B, E], [C, F]], mode: mark_corresponding_parts}`. Note that `labels: ABC` is parsed from a bare string and in YAML it stays a string.

### Server-only fields per mode

| Mode | `student_acts` | `reveals_solution` | Server-only | Client `render` |
| --- | --- | --- | --- | --- |
| `label_legs_and_hypotenuse` | yes | no | which side is the hypotenuse; the value of `unknown` | the triangle drawn to scale, given sides labelled, `unknown` marked "?" |
| `find_missing_side` | yes | no | the missing length | the rectangle (or triangle) with its given sides and diagonal labelled, the target side marked "?" |
| `find_height` | yes | no | the foot of the height; the height length | the triangle with its given sides; the base marked |
| `compare_triangles` | yes | no | the verdict and the criterion | both triangles with given measures |
| `mark_corresponding_parts` | yes | no | `correspondence` | both triangles with labelled vertices and any given sides |
| `construct_both_with_given_data` | yes | no | whether the data fix one triangle or allow two | the given measures and the construction rules (the constrained drag paths); not the number of possible triangles |
| `show_solution` | no | yes | none | draws the answer on the figure (hypotenuse highlighted, the corresponding pairs linked, the height drawn with its length); rung 4 or worked-example mode only |

## Student interactions

- `label_legs_and_hypotenuse`: the student taps a side and picks "leg" or "hypotenuse" (two buttons, shape and text). "Check" emits `answer_submitted {answer: {roles: {AB: hypotenuse, AC: leg, BC: leg}}}`. Naming the sides and finding the unknown's value are separate steps: the template checks the roles; the tutor asks for the length in chat (`quick-quiz` or typed), and the length goes through the answer checker like a typed answer. Emits `step_completed {step_index: 0}` when the roles are right.
- `find_missing_side`: as above but the student types the length in a small field after labelling (second step: `step_completed {step_index: 1}`), checked by sympy (an irrational result is accepted as `sqrt(...)` or a decimal to two places, per the answer type).
- `find_height`: the student drags the foot of the height along the base; it snaps to the perpendicular position within half a grid step; "Check" (step 0) emits `answer_submitted {answer: {foot: t}}` where t is the fraction along the base; the length is entered in a second step as in `find_missing_side`. The foot position is transient and never stored.
- `compare_triangles`: the student picks a verdict ("congruent", "not necessarily congruent", "cannot tell") and, if congruent, a criterion from `sss`, `sas`, `asa` (glossary term keys); the matching parts of the given data are highlighted on both triangles when the student taps a measure, so the pairing is visible. "Check" emits `answer_submitted {answer: {verdict, criterion}}`.
- `mark_corresponding_parts`: the student taps a vertex or a side in the first triangle, then in the second, to create a pair; pairs are shown as matching colored and numbered tags (shape and number, not color alone); a pair can be removed. "Check" emits `answer_submitted {answer: {pairs: [[A,D],...]}}`; `partial` when some pairs are right (this is the usual P-level error: pairing by position rather than by size).
- `construct_both_with_given_data`: the construction is constraint based, not freehand. The given sides and angles are fixed; the one free vertex moves along its allowed path (a ray at the given angle, or an arc of the given radius), and snaps to each position that satisfies all constraints, at most two. The student tries to build a second, different triangle; then picks a verdict ("the data fix one triangle", "the data allow two different triangles"). "Check" emits `answer_submitted {answer: {verdict}}`. This is the costliest mode; if it slips, the two problem items using it fall back to text (AC-11.8, AC-20.4).
- Common: drag moves use the keyboard alternative (arrow keys move the focused vertex along its path by one step). "Reset" clears marks and emits `reset`. Only committed actions emit events (tap on "Check", pair created, snap committed).

## Tutor feedback hooks

- `answer_submitted` + `incorrect` counts toward `wrong_streak`. A wrong hypotenuse choice (picking a leg as the hypotenuse, the P03 pattern) is stored as `partial` with the `mc_id` of the skill's catalog entry when the item's `common_errors` lists it; the server decides that from the roles it received, not the client. A `compare_triangles` verdict of "congruent" for angle-angle-angle data maps to the catalog entry for the AAA belief if linked to the skill.
- Step events (`step_completed`) distinguish "chose the right sides" from "computed the value", so the Orchestrator can tell a conceptual error from an arithmetic one; neither changes the ladder directly.
- `show_solution` is available only at rung 4 or in worked-example mode; at rung 2 the tutor may highlight the given measures through the normal rung 2 prompts without enabling any revealing mode.
- A stepping stone for `geo-8-pythagoras` may reuse `label_legs_and_hypotenuse` with the 3-4-5 triangle (`prob-py-01`) before the main item.

## i18n / RTL

- The figure is drawn to scale (up to a maximum canvas size) in the `dir="ltr"` canvas in both languages; the figure is never mirrored in Hebrew, so vertex A is at the same place in both languages (hebrew-math-rtl rule 7, AC-17.3, AC-22.3). Vertex labels (Latin capitals), side lengths and angle measures are drawn by the KaTeX or SVG-text overlay as digits and Latin letters, never with Hebrew text inside the SVG; the degree sign and the "?" are glyphs, not translated words.
- Captions, buttons and feedback are HTML from i18n keys naming glossary terms (`term.hypotenuse`, `term.leg`, `term.congruent-triangles`, `term.sss`, `term.sas`, `term.asa`, `term.corresponding-sides`); Hebrew labels such as "ניצב" are never typed in code. Formulas in captions, for example `{{ AB = 13 }}` or `{{ \angle B = 40^\circ }}`, are isolated LTR units (rule 2). Sub-question letters in the chat, if any, come from the item's part keys through i18n (Hebrew letters only there, never on the figure).

## Accessibility

Every selectable part (vertex, side) is a focusable control with an accessible name ("side AB, length 13", "vertex A") from i18n; arrow keys or Tab move between parts in a fixed order (vertices A, B, C, then sides AB, BC, AC); Enter selects or creates a pair; Escape cancels. Roles and pairs are shown by text tags and shapes in addition to color. The text description lists the given measures and the current marks, never the unknown's value or the hypotenuse before the student's own choice. Contrast 3:1 for strokes and 4.5:1 for text; targets 40 px or more (side hit areas are 44 px wide). The figure scales to 360 px width using `viewBox`; labels keep a readable minimum size and the layout moves the controls below it.

## Privacy

Shared S6. Selected roles, pairs, foot positions and typed lengths are transient content; stored events carry `template_id`, `kind`, `result`, `attempt_n`, `step_index` and an optional `mc_id` only. Figures use invented labels and measures from the synthetic problem bank.

## Tests

Shared S7, plus:
1. All 10 v0.3 geometry items validate; the schema or constraint check rejects inconsistent data (a right triangle with sides 3, 4, 6; labels `ABC` and `ABD` in one artifact; a Hebrew letter label; two `unknown` sides).
2. Labelling check: for `AC = 3, BC = 4, right angle at C` the roles `AB: hypotenuse` are correct and `BC: hypotenuse` is `partial` with the item's `mc_id`; the DOM and the payload do not contain the hypotenuse role or the value 5 before rung 4.
3. Correspondence: `[[A,D],[B,E],[C,F]]` is correct, any pair swap is `partial` or `incorrect` per the number of correct pairs; the `correspondence` field is absent from the client payload.
4. `construct_both_with_given_data`: side-side-angle data (`AB 7, BC 5, angle A 30`) allows two snap positions; the verdict "two triangles" is correct; angle-side-angle data allows one; the number of positions is not in the payload.
5. `find_height`: the foot snaps to the perpendicular; dragging beyond the base is clamped; the length check accepts `12` for the isosceles 13-13-10 fixture.
6. Not mirrored: with the page in `dir="rtl"` the x-order of vertices in the DOM and the transform of the canvas are identical to `en`; vertex labels render as Latin letters; the SVG contains no Hebrew `<text>`.
7. Keyboard: the whole `label_legs_and_hypotenuse` flow and a `mark_corresponding_parts` pairing complete with the keyboard only.
8. Fit: the largest v0.3 figure (the 17-diagonal rectangle) fits 800 x 300 px at 1280x720 without clipping and keeps labels legible at 360 px.
