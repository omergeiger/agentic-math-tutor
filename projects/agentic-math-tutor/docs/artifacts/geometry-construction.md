# geometry-construction

Purpose: A labelled figure (triangles, a rectangle) where the student labels parts, measures, compares and constructs from given data, to see why a rule (Pythagoras, congruence) applies. Construct and measure only: no proofs, no trigonometry.
Skills: `geo-8-pythagoras`, `geo-8-triangle-congruence`, `geo-8-isosceles-special-segments`, `geo-8-triangle-similarity`, `geo-7-triangle-angle-sum`, `geo-7-triangle-types`, `geo-7-angles-basic`, `geo-7-parallel-lines-angles`, `geo-7-angle-bisector`, `geo-7-perimeter-area-polygons`, `geo-7-quadrilaterals`, `geo-7-circle-basics`. Outside v0.1 scope although the skill map lists the template: `geo-8-cylinder` (3D) and `geo-9-trigonometry-intro` (AC-06.6); `geo-9-circle-angles` (circles are not drawn in v0.1). Demo subset: `geo-8-pythagoras`, `geo-8-triangle-congruence` (10 problem items in v0.3).
Grades / tracks: grades 7 and 8; `basic` track uses the labelling and given-measure modes, `advanced` adds construction.
Selection hint: use when the skill depends on seeing a relation in a figure: which side is the hypotenuse, which parts correspond, whether given data fix one triangle or two. Persona P03 (Pythagoras, wrong hypotenuse) is the key demo. Do not use for proofs or for any skill in the AC-06.6 exclusion list. Planner data: the problem's `artifact.params`. Tier 2 (largest to build; the fallback is text-only for a skill, AC-11.8). The first build implements only the modes of the last section, "First build scope"; the rest of this file is the full design (Next).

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

- The figure is drawn to scale (up to a maximum canvas size) in the `dir="ltr"` canvas in both languages; the figure is never mirrored in Hebrew, so vertex A is at the same place in both languages (hebrew-math-rtl rule 7, AC-17.3, AC-22.3). Vertex labels (Latin capitals), side lengths and angle measures are drawn by the KaTeX or SVG-text overlay as digits and Latin letters, never with Hebrew text inside the SVG; the degree sign and the "?" are glyphs, not translated words. The only other SVG text is the role tag (section 7, ruling 10): one Latin letter `a`, `b` or `c` inside a shape. Role names (`{term:leg}`, `{term:hypotenuse}`) are HTML only (legend, buttons, announcements).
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
6. Not mirrored: with the page in `dir="rtl"` the x-order of vertices in the DOM and the transform of the canvas are identical to `en`; vertex labels render as Latin letters; every SVG `<text>` node, at every state including `show_solution`, matches `^[A-Za-z0-9?.\u00b0 ]+$` (no character in U+0590 to U+05FF) in both `he` and `en`; the strict check passes with no allowance for role tags (ruling 10).
7. Keyboard: the whole `label_legs_and_hypotenuse` flow and a `mark_corresponding_parts` pairing complete with the keyboard only.
8. Fit: the largest v0.3 figure (the 17-diagonal rectangle) fits 800 x 300 px at 1280x720 without clipping and keeps labels legible at 360 px.

## First build scope (cycle 40; learning-designer; demo skills `geo-8-pythagoras` and `geo-8-triangle-congruence`)

Applies `artifact-template-spec`, `hebrew-math-rtl`, `escalation-ladder`, `minors-privacy`. Where this section and the full design above disagree, this section wins for the first build. Curriculum v0.9 (draft). Verdict: the spec is implementable for the two demo skills with the cuts below; no schema change is needed (the schema keeps all 7 modes, the first build implements 3).

### 1. What is built

| Mode | Built | Items served (v0.9 bank) |
| --- | --- | --- |
| `label_legs_and_hypotenuse` | yes | `prob-py-01`, `prob-py-02`, `prob-py-c1` (also the stepping stone use in "Tutor feedback hooks") |
| `mark_corresponding_parts` | yes | `prob-tc-03` |
| `show_solution` | yes (for the two modes above only) | rung 4 and worked-example mode |
| `find_missing_side`, `find_height`, `compare_triangles`, `construct_both_with_given_data` | no (Next) | `prob-py-03`, `-04`, `prob-tc-01`, `-02`, `-04`, `-c1` fall back to text (AC-11.8, AC-20.4) |

- 4 of the 11 geometry items attach a working figure (3 of 5 Pythagoras items, 1 of 6 congruence items; the check and stepping-stone items `prob-py-c2` to `-c4`, `-s1` are `quick-quiz`). This is enough for the P03 demo (wrong hypotenuse) and one congruence interaction.
- Eligibility rule for the planner: an item's artifact is offered only when its `params.mode` is in the implemented set (manifest). Any other mode is treated as "no artifact" (text only); it must NOT produce an `artifact_failed` event or a reason code, because it is a known scope cut, not a failure.
- Defect to fix in the bank (learning-designer, next version, or developer if the schema is widened): `prob-tc-s1` uses `mode: label_included_angle`, which is in no schema enum. Until fixed it is treated as an unimplemented mode (text only). Recommended: remove its `artifact` field.

### 2. Exact student interactions

`label_legs_and_hypotenuse` (the only step is the roles; the length is asked in the chat):
1. The figure shows the right triangle with vertex letters, the right-angle mark, the given side lengths and "?" on the unknown side. Rotation is one of 0, 90, 180, 270 degrees, chosen server-side from the item id (never by language, so `he` and `en` draw identical coordinates; never mirrored).
2. The student selects a side (tap, or Tab to it and Enter), then presses one of two buttons: "leg" or "hypotenuse". The side shows a role tag (shape and one Latin letter, section 7 ruling 10) and the HTML legend row for that role. Marking a second side "hypotenuse" moves the mark (exactly one hypotenuse at any time). Changing a mark is allowed. Each mark emits `interaction` (no result; resets `long_pause` only).
3. "Check" is enabled only when all 3 sides are marked. It emits `answer_submitted {answer: {roles: {AB, AC, BC}}}`.
4. Result: all 3 right is `correct` (and also `step_completed {step_index: 0, result: correct}`; the artifact then locks and Reset is refused, as D-S13-01); any other labelling is `partial`, with `mc_id` only when the item lists one for the skill (`prob-py-02` lists `MC-pythagoras-leg-hypotenuse-swapped`; `prob-py-01` and `-c1` list none, so `mc_id` is null). The labelling mode never produces `incorrect` (decision, open item 4), so it never feeds `wrong_streak`; the length typed in the chat does. Feedback is one of the three feedback strings only, never the right role.
5. "Reset" before a correct check clears the marks and emits `reset`.

`mark_corresponding_parts` (vertices only in the first build; sides follow from the vertex pairs and are asked in the chat):
1. Two triangles: ABC with its given sides, and DEF drawn as a congruent copy of ABC rotated 90 degrees, with D, E, F placed as the images of A, B, C. Layout rule: no vertex of DEF lies, relative to its triangle, in the same position as its partner of ABC (so pairing by position is always a wrong pairing; test it).
2. The student selects a vertex of ABC, then a vertex of DEF; that makes a pair, shown as a numbered tag with a shape on both vertices ("Pair 1"). A vertex belongs to at most one pair; a pair can be removed ("Remove"). Creating or removing a pair emits `interaction`.
3. "Check" is enabled when 3 pairs exist. It emits `answer_submitted {answer: {pairs: [[A,D],[B,E],[C,F]]}}`.
4. Result by number of correct pairs: 3 `correct` (locks, Reset refused); 1 or 2 `partial`; 0 `incorrect` (counts toward `wrong_streak`). `mc_id` `MC-vertex-correspondence-mismatch` on `partial` or `incorrect` when the item lists it (`prob-tc-03` does). `step_completed` is not emitted in this mode.
5. "Reset" before a correct check clears the pairs and emits `reset`.

`show_solution` (rung 4 or worked-example mode only; `student_acts` false): the same figure with the answer drawn and no controls. Labelling: the hypotenuse stroked and tagged `c`, the two legs tagged `a` and `b` (ruling 10), the HTML legend naming all three, no length stated. Correspondence: the three pairs linked and numbered. The length of the unknown side stays in the chat worked solution.

Common to both: keyboard order is vertices A, B, C then D, E, F (pairing mode), then sides AB, BC, AC (labelling mode); Enter selects; Escape cancels a half-made pair. Stored events carry `template_id`, `kind`, `result`, `attempt_n` (counts `answer_submitted`), `step_index`, `mc_id` only; marks, pairs and lengths are transient.

### 3. Server-only fields (never in the client payload, DOM, SSE or logs)

- Labelling: the role of every side (hypotenuse = the side opposite `right_angle_at`, derived), and the value of `unknown` (`prob-py-01` 5, `-02` 12, `-c1` 10), also not stored.
- Pairing: `correspondence` (the answer key).
- The client receives: labels, `right_angle_at`, the given sides, the NAME of the unknown side (drawn "?"), the layout coordinates and the mode. Drawn lengths of the unknown side are in the coordinates (accepted residual limit, README S "geometry in the DOM"); no numeric value of it as text.
- Leak guard: compare the server-only values, not the bank's canonical answer strings. `prob-tc-03` canonical answers `5` and `6` are also the given sides `BC` and `AC`, so a canonical-string scan of the payload would be a false positive there; guard the `correspondence` key, the role map and the text of the unknown's value instead.
- Validation (first-build subset of the constraints above): vertex letters unique across figures; `right_angle_at` in the labels; all three sides given or two given and one `unknown`, consistent with Pythagoras; `correspondence` a bijection between the two label sets; invalid data gives `params_invalid`.

### 4. Strings (all `verified: false`; design defaults for teacher and native-speaker review; math terms only via the glossary; `{k}` an LTR isolate side or vertex label, `{i}` a digit, `{role}` the `gc.role.*` label)

| Key | Hebrew | English | Glossary terms |
| --- | --- | --- | --- |
| `gc.title.roles` | סמנו לכל צלע אם היא `{term:leg}` או `{term:hypotenuse}`. | Mark each side as a `{term:leg}` or the `{term:hypotenuse}`. | `leg`, `hypotenuse` |
| `gc.title.pairs` | התאימו כל `{term:vertex}` של ה`{term:triangle}` הראשון ל`{term:vertex}` של ה`{term:triangle}` השני. | Match each `{term:vertex}` of the first `{term:triangle}` to a `{term:vertex}` of the second. | `vertex`, `triangle` |
| `gc.role.leg` | `{term:leg}` | `{term:leg}` | `leg` |
| `gc.role.hypotenuse` | `{term:hypotenuse}` | `{term:hypotenuse}` | `hypotenuse` |
| `gc.legend.hyp` | {t} = `{term:hypotenuse}` | {t} = `{term:hypotenuse}` | `hypotenuse` |
| `gc.legend.leg` | {t} = `{term:leg}` | {t} = `{term:leg}` | `leg` |
| `gc.role.unset` | לא סומן | Not marked | none |
| `gc.part.side` | `{term:side-of-polygon}` {k} | `{term:side-of-polygon}` {k} | `side-of-polygon` |
| `gc.part.sideLength` | `{term:side-of-polygon}` {k}, אורך {n} | `{term:side-of-polygon}` {k}, length {n} | `side-of-polygon` |
| `gc.part.sideUnknown` | `{term:side-of-polygon}` {k}, האורך לא נתון | `{term:side-of-polygon}` {k}, length not given | `side-of-polygon` |
| `gc.part.vertex` | `{term:vertex}` {k} | `{term:vertex}` {k} | `vertex` |
| `gc.pair.tag` | זוג {i} | Pair {i} | none |
| `gc.pair.remove` | הסרה | Remove | none |
| `gc.check` | בדיקה | Check | none |
| `gc.reset` | איפוס | Reset | none |
| `gc.announce.role` | {k}: {role} | {k}: {role} | none |
| `gc.announce.pair` | זוג {i}: {a} עם {b} | Pair {i}: {a} with {b} | none |
| `gc.feedbackCorrect` | נכון | Correct | none (same as `eb.*`) |
| `gc.feedbackPartial` | יש כאן חלק נכון. נסו שוב. | Part of this is right. Try again. | none |
| `gc.feedbackIncorrect` | עדיין לא. נסו שוב. | Not yet. Try again. | none |
| `gc.solution.hyp` | ה`{term:hypotenuse}` היא {k}, מול הזווית הישרה. | The `{term:hypotenuse}` is {k}, opposite the right angle. | `hypotenuse` |
| `gc.solution.pair` | {a} מתאים ל-{b} | {a} matches {b} | none |
| `gc.failedToRender` | לא הצלחתי להציג את השרטוט. נמשיך בכתב. | I could not show the drawing. Let's continue in text. | none |
| teacher name (`teacher_strings.yaml`, key `geometry-construction`) | `{term:geometric-drawing}` (שרטוט גיאומטרי) | Geometric drawing | `geometric-drawing` (new, `verified: false`) |

Rules: no string states a role, a length, a pair or the next move before the student's own choice (the `gc.solution.*` strings are used at rung 4 only); Hebrew terms come only through `{term:id}` (singular forms; the `ה` and `ל` prefixes are attached to the resolved term by the string, as in `eb.*`); vertex, side and role-tag letters are Latin and the SVG has no Hebrew `<text>` (`{t}` in `gc.legend.*` is the tag, an LTR isolate, for example `c`; one row per tag, singular terms, no plural); the `gc.*` strings use only glossary terms already in v0.9 except `geometric-drawing`. Terms used: `leg`, `hypotenuse`, `vertex`, `triangle`, `side-of-polygon` (all exist, all unverified) and the new `geometric-drawing`.

### 5. Ladder behavior (first build; no new signal, no config key)

| Event | Ladder effect |
| --- | --- |
| `interaction`, any committed `answer_submitted`, `reset` | resets `long_pause` |
| `answer_submitted` `incorrect` (pairing, 0 right) | `wrong_streak` +1; `correct` resets it |
| `answer_submitted` `partial` | no change (doc 6b/6c rule 1) |
| `step_completed` (labelling correct) | a guided step attempted, as for any template |

Rung use: `label_legs_and_hypotenuse` is a rung 2 aid (the tutor asks "which side is opposite the right angle?" and offers the figure) and may be the stepping stone (`prob-py-01`) and the check item `prob-py-c1`; `mark_corresponding_parts` is a rung 2 aid for `prob-tc-03`. Both have `reveals_method: false`, `min_rung: 1` (README S1a), so they may also be inserted at rung 1 when the planner wants a figure; `show_solution` only at rung 4 or in worked-example mode (`mode_not_allowed_at_rung` otherwise).

### 6. Tests for the first build (QA owns the files; from the "Tests" list above)

1 restricted to the 4 served items plus the rejections (right triangle 3-4-6, labels `ABC` and `ABD`, a Hebrew label, two `unknown`, `correspondence` not a bijection); 2 and 3 as written (add: a correct labelling locks and Reset is refused; 1 right pair gives `partial`, 0 right `incorrect`); 6 (not mirrored); 7 (keyboard for both flows); 8 for the largest first-build figure (`prob-tc-03`, two triangles at 360 px width); new: pairing layout rule (no same-position pairing), a deferred mode item yields no artifact and no `artifact_failed` event, `show_solution` shows no length and is refused at rungs 1 to 3, and every `gc.*` string exists in both languages with `verified: false`. Not built, so not tested yet: tests 4 and 5.

### 7. Rulings from the review of the built template (cycle 41; learning-designer; override earlier text where they differ)

Reviewed: `geometry_construction.py`, `GeometryConstruction.tsx`, the 4 served items (`prob-py-01`, `-02`, `-c1`, `prob-tc-03`). Result: the build matches sections 1 to 6 on modes, results, locking, `mc_id` rules, the server-only fields, eligibility (an unbuilt mode, including `prob-tc-s1`'s `label_included_angle`, is text only with no `artifact_failed`) and the strings. The points below are where the spec was silent, ambiguous or the code differs.

1. Pairing layout "same position" (section 2) is defined as the left-to-right rank of the vertex within its own triangle (ties by y). The copy is the first of the two quarter turns (90 or 270, chosen from the item id) that gives every vertex a different rank from its partner; if neither does the server refuses with `params_invalid`. Not covered: top-to-bottom rank. Accepted; the rank rule is what the test pins.
2. Pairing mode draws no side lengths on the figure. The item statement carries the lengths of `ABC` and the question is asked in the chat (`prob-tc-03`: EF, DF), so the figure shows only vertices, the right-angle mark if any, and tags. Section 2 text "ABC with its given sides" means the sides are in the payload, not drawn. No change to the build.
3. Controls: the selectable parts are a row of buttons below the figure (sides in labelling mode, vertices in pairing mode), not focusable elements inside the SVG. The SVG is `role="img"` and decorative for selection. Accessible names, keyboard order and Escape follow the "Accessibility" section through the buttons. The 44 px side hit-area in the SVG is a pointer aid only; at 360 px width the viewBox scales it to about 30 px, which is accepted because the buttons are 40 px or more.
4. Exactly one hypotenuse: the client enforces it, the server does not (it accepts 0, 2 or 3 `hypotenuse` roles and grades `partial`, attaching the swap `mc_id`). Rule: the server rejects a role map without exactly one `hypotenuse` as `params_invalid`, 422, no event (not an attempt), like the other malformed answers. Developer action (low).
5. Event cap (shared 60) and `interaction`: every mark or pair change is an event, so a student who fiddles can exhaust the cap, after which Check silently does nothing (client treats `result: none` as no change). Rule: `interaction` events are accepted only while fewer than 40 events exist; from the 41st on they are ignored (`{"result": "none"}`, no event); `answer_submitted` and `reset` stay accepted up to 60, as with the answer row in D-S14-04. Developer action (low); a QA test: 40 interactions, then a Check still grades. Other templates: the same issue exists wherever interactions are events; architect or README S2 owner to decide whether to generalize.
6. `reset`: the client sends it only if something was marked, paired or checked; with nothing to clear no event is emitted (section 2 "Reset clears" read as a UI action, the event is conditional). Accepted.
7. `show_solution` labelling: legs and the hypotenuse are told apart by shape on the figure (circle, square) and the sentence `gc.solution.hyp`; legs have no text tag. Add a text tag per side (reuse `gc.role.leg` and `gc.role.hypotenuse`, no new string) so the roles do not depend on shape alone (Accessibility: shape and text). Developer action (low).
8. The SVG `aria-label` is only the title; given measures reach a screen reader through the side buttons' names (`gc.part.sideLength`). Pairing mode has no text list of given measures (see 2), so none is needed. Accepted.
9. Tests: the "Fit" test (8) for the first build is `prob-tc-03` at 360 px; test 4 and 5 remain not built. Add the two tests of rulings 4 and 5.

10. Ruling D-S15-02 (role tags; supersedes the text-tag wording of ruling 7 and of the `show_solution` and labelling lines of section 2; the shape-plus-text intent of ruling 7 stands). Ruling 7 and the "no Hebrew `<text>`" rule (section i18n, Test 6) are reconciled so that both hold:
    - SVG role tags are language-neutral: a shape (as built: circle and square, kept) containing one Latin letter by the textbook convention of `a^2 + b^2 = c^2`: `c` for the hypotenuse, `a` and `b` for the two legs (`a` is the leg whose side key sorts first, for example `AB` before `BC`). No `gc.role.*` text, no Hebrew and no English word is drawn in the SVG. Test 6 is unchanged and strict.
    - Full terms live in an HTML legend directly below the figure (`gc.legend.hyp`, `gc.legend.leg`, one row per tag shown, glossary terms only through `{term:}`), inheriting the page `dir`, with the tag letter as an LTR isolate. The buttons, `gc.announce.role` and the side buttons' accessible names keep using `gc.role.*`, so the role never depends on shape or letter alone.
    - When tags and legend appear: at `show_solution` all three tags and all three legend rows; in student labelling mode a tag and its legend row appear only for a role the student has marked, so nothing is revealed that the student did not choose (Test 4 stays: no role, pair or value in the DOM or SSE at rungs 1 to 3 before a mark). Pairing mode keeps `gc.pair.tag` as HTML.
    - Layout rules (fix for D-S15-01): (a) the tag is centered on the side midpoint, on the stroke, with a filled shape (page background fill, 1.5 unit outline) so it needs no halo and adds no width; it no longer uses `outward(f, mid, 38)`. (b) Length labels stay on the outward normal at an offset of at least tag radius plus 8 units, so a tag and a length label never share a box. (c) Tag size is set in rendered pixels: at least 22 px diameter and 14 px letter at 360 px width and at 1280, converted to viewBox units by the current scale. (d) Collision check in the layout code: tag boxes, vertex labels and length labels are pairwise disjoint with at least 2 units gap; on a short side the tag slides along the side within 35 to 65 percent of its length to satisfy this; if no position works the figure is scaled down until it does (never overlaps). (e) The viewBox is computed as the union of the figure, all labels and all tags plus a 6 unit margin, instead of clamping individual items, so no item has a negative x or exceeds the width; the SVG is `width: 100%` with `max-width` and the page must not scroll horizontally at 360 px. (f) Tags are not hit targets (selection stays on the buttons, ruling 3). Hebrew and English have the same SVG, since the SVG has no language-dependent text; only the legend differs.
    - Developer action (medium): replace the tag text and placement in `GeometryConstruction.tsx`, add the two legend strings, keep one tag renderer for student and solution states. QA: re-run the slice 15 browser script; the 8 D-S15-01 FAILs (clipped, overlap, he and en, 1280 and 360) and the 2 strict Test 6 FAILs should clear; add checks that the legend is HTML, absent before a mark at rungs 1 to 3, and that the SVG text set is exactly vertex letters, digits, `?`, `a`, `b`, `c`.
11. Ruling D-S15-03 (over-cap client reaction; applies to ruling 5): when the server answers an `interaction` with `{"result": "none"}` the client keeps its local state (the mark, pair or removal stays visible, the role tag and legend row update as normal), shows no error and no message, and the next Check sends the full role map or pair set as usual and is graded. `none` only means "not recorded". Browser test (he and en, 1280 and 360, mock provider): make 40 marks or pairs, make a 41st, assert the mark is shown and no error element or console error appears, press Check and assert the grade arrives and a correct answer locks the figure.

### 8. Open items

1. Teacher review of every `gc.*` string and of `geometric-drawing`.
2. No persona script attaches the template (`personas.yaml` has no geometry step; P03 is in the roster text only). If the demo must show it with a named persona, a scripted step with the `prob-py-01` figure is needed (learning-designer, with QA).
3. `prob-tc-s1` mode defect (section 1).
4. Whether labelling should ever be `incorrect` (feeding `wrong_streak`): left `partial` here, per the full design and test 2; revisit if QA sees a student stuck on wrong labels without escalation.
