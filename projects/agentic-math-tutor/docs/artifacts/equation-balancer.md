# equation-balancer

Purpose: Solve a linear equation or a system of two linear equations one operation per step, with the same operation applied to both sides, so that each step and its effect on the balance is visible.
Skills: attached in the demo build (served by bank items): `alg-8-system-linear-eq` only (`prob-sy-02`, `prob-sy-03`, `prob-sy-04`). Listed in the skill map but not served (no bank item, outside the demo subset): `alg-7-linear-eq-1var`, `alg-7-collect-like-terms`, `alg-7-word-problems`, `num-8-percent-reverse-change`, `alg-8-linear-eq-deepening`, `alg-8-system-word-problems`. Not this template (nonlinear or variable denominator; removed from the skill map in v0.9, cycle 38): `alg-8-zero-product`, `alg-9-quadratic-equation`, `alg-8-fractional-equations`. Not this template (OQ-31 option a): `alg-8-inequality-1var` uses `number-line`. See the slice 14 section for the confirmed table.
Grades / tracks: grade 8 in the demo (grade 7 one-variable use is schema-supported but has no bank item); the tracks of an item are its bank `tracks` (`prob-sy-02` all three, `prob-sy-03` and `prob-sy-04` standard and advanced); `basic` keeps integer coefficients.
Selection hint: use when the skill is about legitimate operations on an equation (rung 2 guided walkthrough for equations, or the systems skill). Avoid when the student only needs the final number (use `quick-quiz`). Planner data: the problem's `artifact.params` (`equations`, `method`). Tier 2 (the smallest use in the demo subset). Rung: `apply_steps` has `reveals_method: true` (README S1a), so it is offered from rung 2, never at rung 1.

## Input schema

```json
{
  "$id": "equation-balancer", "type": "object", "additionalProperties": false,
  "required": ["schema_version", "equations", "method"],
  "properties": {
    "schema_version": {"const": "0.1"},
    "mode": {"enum": ["apply_steps", "show_solution"], "default": "apply_steps"},
    "method": {"enum": ["one_variable", "elimination", "substitution"]},
    "equations": {"type": "array", "minItems": 1, "maxItems": 2,
                  "items": {"type": "string", "maxLength": 40,
                            "pattern": "^[-+0-9a-z*/(). =]{3,40}$"}},
    "variables": {"type": "array", "minItems": 1, "maxItems": 2, "uniqueItems": true, "items": {"type": "string", "pattern": "^[a-z]$"}},
    "max_steps": {"type": "integer", "minimum": 2, "maximum": 12, "default": 8},
    "allow_one_sided": {"type": "boolean", "default": true}
  },
  "allOf": [
    {"if": {"properties": {"method": {"const": "one_variable"}}}, "then": {"properties": {"equations": {"maxItems": 1}}}},
    {"if": {"properties": {"method": {"enum": ["elimination", "substitution"]}}}, "then": {"properties": {"equations": {"minItems": 2}}}}
  ]
}
```

Constraints beyond the schema: each equation parses with the server's sympy parser to a linear equation with exactly one `=`; at most the declared `variables` appear (default: inferred, at most two, single Latin letters); integer or simple fractional coefficients with absolute value at most 99; a system has a unique solution (checked at validation, so no no-solution or infinite-solution system in v0.1); the equation text is ASCII in data and displayed as an isolated math unit. The v0.3 problems validate: `{equations: ['3x + 2y = 16', '5x - 2y = 8'], method: elimination}` and `{equations: ['y = 2x - 1', 'x + y = 8'], method: substitution}`. The problem-bank form omits `mode`; the default is `apply_steps`.

### Server-only fields per mode

| Mode | `student_acts` | `reveals_solution` | Server-only | Client `render` |
| --- | --- | --- | --- | --- |
| `apply_steps` | yes | no | the solution values; the server-side step state (artifact record: original equations plus the ordered list of applied operations) | the current equations as lines (the given problem is shown; it is not an answer), the allowed operation palette |
| `show_solution` | no | yes | none | the full worked sequence (each step as an equation line with its operation label); rung 4 or worked-example mode only. This is the only auto-solving mode (artifact-template-spec rule 3) |

The client holds a display copy of the current equations; the server recomputes the state from the original equations and the step list for every event, so a tampered client cannot move the state.

## Student interactions

- The equations appear as stacked lines, each a single isolated LTR math unit, with the equal sign aligned across lines (two-equation mode shows the two equations as a pair labelled `(1)` and `(2)`). A balance picture is optional decoration above them: two pans that level when both sides were changed equally and tilt when only one was (`allow_one_sided`).
- Per step the student chooses: the operation (add, subtract, multiply, divide; in elimination also "add the equations" and "subtract the equations"; in substitution "substitute (1) into (2)" and "simplify"), the operand (a typed integer or simple fraction in a small input, or a variable term picked from a list for add and subtract), the target (both sides, left only, right only) and, for system modes, the equation(s) it acts on. "Apply" commits one step and emits `step_completed {step_index, answer: {op, operand, target, eq}}`. The template then shows the new equations and the result.
- Server step result: `correct` (a valid operation on both sides that moves toward the solution: it reduces the count of terms or isolates a variable, per the server's progress measure), `partial` (valid and balanced but not progressing, for example adding 0 or multiplying both sides in a way that makes the equation harder), `incorrect` (applied to one side only, so the balance tips and the step is rejected and not applied; or arithmetic done wrongly if the student typed the result, which this template never asks for). One-sided steps show the tilted balance and an "undo" is not needed because the step is not applied. Step cap: after `max_steps` applied steps the template accepts no more steps and no Reset; the answer row stays open (cycle 40 ruling, section 11).
- Final answer: once the student believes the equation is solved they press "I'm done" (a button naming the state, not the answer) and enter the value(s) in the chat or in a small answer row; `answer_submitted {answer: {values}}` is checked by the answer checker (sympy). In a system, the student may submit one variable first (`partial`) then both.
- "Reset" restores the original equations and clears the step list (server record included) and emits `reset`.

## Tutor feedback hooks

- `step_completed` events carry `result` and `step_index`; a stored `incorrect` one-sided step counts toward `wrong_streak` only through `answer_submitted` (steps do not count by default; the Orchestrator's guided-walkthrough rung already limits repeated errors, shared S2). Three consecutive `partial` steps are reported as `step_completed` with the same result, not as a new signal; the Orchestrator may use it as a candidate for rung 2 to 3 per the ladder config (this template adds no new signal id).
- Misconception hook (candidate, not a detection): a one-sided operation maps to the catalog entry for "operation applied to one side only" if the catalog has one for the skill; the server attaches its `mc_id` to the stored event only when the catalog links it to the current skill. Sign errors in the final answer map as for typed answers.
- At rung 4 or in worked-example mode the Orchestrator may swap the instance to `show_solution`; the student never sees the auto-solve before that.
- The template is a vehicle for rung 2 (guided walkthrough) in equation skills: each step maps to one tutor question ("what operation would remove the 2y?"), and the step list is the evidence for `closed_with_guidance`.

## i18n / RTL

- Equations are math, not Hebrew: each line is an isolated LTR unit (`<span class="math" dir="ltr">`), so `3x + 2y = 16` reads left to right in a Hebrew page and is never reordered; the equations column has the page direction for its row labels and operation chips, while the equation lines stay LTR and right-aligned to the leading edge in Hebrew (the left edge in English) as a block (hebrew-math-rtl rules 2 and 5). The equal signs align on the LTR axis in both languages.
- Operation names ("add to both sides", "subtract", "multiply", "divide", "add the equations", "substitute") are HTML chips from i18n keys using glossary terms (for example `term.elimination`, `term.substitution`), never composed from pieces: each full sentence-form label is one key. The operand input is an LTR field (`dir="ltr"`, `inputmode="decimal"`) in both languages.
- The balance picture (if shown) is a symmetric drawing inside `dir="ltr"` and is not mirrored (the pans are left and right of the pivot in both languages; no meaning is attached to the sides).

## Accessibility

Each step is one form: operation (select or radio group), operand (input with a label), target (radio group), Apply. The equation lines are a list (`role="list"`), the newest step announced through a live region as plain text ("step 2: both sides divided by 2; the equations are now ..."); the announcement is generated from the applied step and the new equations, which the student already sees. Valid and invalid steps are distinguished by an icon shape and text, not by color alone. The tilted balance has a text equivalent ("the sides are not equal"). Target size 40 px or more. Fits 1280x720 with up to 8 step lines by scrolling inside the artifact's own list, with the newest step in view and no page-level horizontal scroll.

## Privacy

Shared S6. Operands and typed values are transient; the in-memory server step list lives with the session-scoped artifact record and is deleted when the session ends; stored events carry `template_id`, `kind`, `result`, `attempt_n`, `step_index` and an optional `mc_id` only.

## Tests

Shared S7, plus:
1. All 3 v0.3 balancer items validate; the schema rejects three equations, a non-linear equation (`x*y = 4`), a system without a unique solution and `method: elimination` with one equation.
2. Step semantics (sympy fixtures): for `3x + 2y = 16` and `5x - 2y = 8`, "add the equations" gives `8x = 24` and is `correct`; subtracting (1) from (2) or (2) from (1) is valid and `partial` (never `incorrect`: it is a balanced step that does not reduce the unknowns); a one-sided "divide the left side by 8" is rejected, not applied, and reported `incorrect`.
3. Server state is the source of truth: replaying the step list reproduces the displayed equations; a client sending a forged current-equation field is ignored (the event schema has no such field).
4. No auto-solve before rung 4: `show_solution` rejected at rung 1 to 3 (`mode_not_allowed_at_rung`); the solution values never appear in the client payload or DOM; a step the student has not taken is not displayed.
5. Hebrew fixtures: an equation line with minus signs and parentheses inside a Hebrew caption keeps its order; the equal sign alignment is identical in `he` and `en`; the page in `dir="rtl"` does not reverse the equation.
6. Keyboard: complete a two-step elimination, then submit the final answer, with the keyboard only.
7. Step cap: after `max_steps` applied steps a further step and Reset are refused; an answer row submission is still accepted (section 11).

## Next (not MVP): inequality mode with an explicit sign-flip step

Recorded 2026-12-04 (cycle 18, learning-designer; human answer OQ-31 option a, ADR-0007 Amendment 2). `alg-8-inequality-1var` uses the `number-line` template in MVP, and `equation-balancer` v0.1 does not support inequalities. Next item: extend `equation-balancer` to inequalities in one variable with an explicit sign-flip step.
- Intent: when a step multiplies or divides both sides by a negative number, the student must choose "reverse the sign" as a separate, visible step; the balance picture tilts and the step is not applied if it is skipped (targets `MC-no-flip-on-negative-multiply`).
- Contract hooks already decided: `reveals_method: true`, `min_rung: 2` (the operation palette is the method; never at rung 1), new template `schema_version`, same content-free events and the same refusal of `show_solution` before rung 4.
- When it ships: re-add `equation-balancer` to `alg-8-inequality-1var` `artifact_templates` and to `demo-subset.yaml` `artifact_template_coverage` in a new curriculum version, and add a stepping-stone or rung 2 item that uses it.

## Slice 14 spec (cycle 38; Tier 2) - confirmed and completed

Owner: learning-designer. Applies `loop-plugin:artifact-template-spec`, `hebrew-math-rtl`, `escalation-ladder`, `minors-privacy`. Where this section and an earlier section disagree, this section wins. Curriculum v0.9 (draft).

### 1. Which skills and items attach it (final)

| Item | Skill | Diff | Tracks | `method` | `params.equations` | Chat answer (never sent to the client) |
| --- | --- | --- | --- | --- | --- | --- |
| `prob-sy-02` | `alg-8-system-linear-eq` | 2 | basic, standard, advanced | `substitution` | `y = 2x - 1`, `x + y = 8` | `(3, 5)` |
| `prob-sy-03` | same | 2 | standard, advanced | `elimination` | `3x + 2y = 16`, `5x - 2y = 8` | `(3, 7/2)` |
| `prob-sy-04` | same | 3 | standard, advanced | `elimination` | `3n + 2p = 26`, `2n + 4p = 28` | notebook 6, pen 4 |

- These 3 items are the only v0.9 bank items with `artifact.template: equation-balancer`; the demo subset maps the template to `alg-8-system-linear-eq` only (`artifact_template_coverage`). The check items and stepping stone of this skill (`prob-sy-c1`, `-c2`, `-s1`) use `quick-quiz`; the template is never used at rung 3.
- `alg-8-inequality-1var` does NOT attach it (OQ-31 option a, ADR-0007 Amendment 2): `number-line` `mark_solution`. The skill map, the demo subset and the bank agree (v0.5 onward). The Next item (inequality mode with an explicit sign-flip step) is unchanged and not MVP.
- `method: one_variable` stays in the schema and must be implemented and fixture-tested, but no v0.9 bank item uses it, so no demo path reaches it (open item 3).
- The skill-map entries of `alg-8-zero-product`, `alg-9-quadratic-equation` and `alg-8-fractional-equations` no longer list the template (cycle 38): it is linear only. `alg-7-*`, `num-8-percent-reverse-change`, `alg-8-linear-eq-deepening` and `alg-8-system-word-problems` keep the listing as a suggestion; with no bank item the planner never offers it for them (the planner reads `artifact.params` from the item, never the skill-map suggestion alone).
- No persona scenario attaches the template (`personas.yaml` has none; the earlier header claim "used by persona scenarios" is withdrawn). P01 (`alg-7-linear-eq-1var`) uses typed answers.
- Rung: the item's artifact is offered from rung 2 (`apply_steps`: `reveals_method: true`, `min_rung: 2`), never at rung 1, never at rung 3; `show_solution` at rung 4 or in worked-example mode only. An already inserted `apply_steps` artifact stays usable if de-escalation lowers the rung to 1; the rung floor is checked at insertion only (the server rejects a new `apply_steps` at rung 1 with `mode_not_allowed_at_rung`).

### 2. Equation set (final: linear, grade 8 scope)

- Each equation is first degree: every variable has exponent 1, no product of two variables, no variable in a denominator, no power, no root, no absolute value. Coefficients and constants are integers or simple fractions `p/q` with `|p|, |q|` at most 99 (the schema pattern admits `*`, `/`, parentheses; the validator enforces the rest). The parser accepts implicit multiplication (`3x`, `2(x - 1)`).
- One variable (`one_variable`): one equation, one declared variable, exactly one solution (no `0 = 0`, no `0 = 5`). Systems: exactly two equations, two declared variables, exactly one solution; no-solution and infinitely-many systems are rejected (they belong to the standard-track classification in `alg-8-system-linear-eq`, which the template does not serve in MVP).
- `substitution` also requires that one equation has the form `v = expression` with `v` a declared variable that does not occur in the expression (both `y = 2x - 1` qualifies). `elimination` has no extra rule.
- Variable names: single Latin letters; the bank uses `x, y` and `n, p`. Hebrew letters never name a variable.
- Out of scope, rejected with `params_invalid`: quadratics, `x*y`, fractions with a variable denominator, inequalities (`<`, `>`, `<=`, `>=` fail the pattern), three equations, parameters.

### 3. Allowed step operations (final; the only vocabulary)

Every step derives a NEW numbered line from existing lines; originals are kept (so back-substitution can use line (1) after (3) exists). Lines are numbered `(1)`, `(2)` for the given equations and `(3)`, `(4)`, ... for the derived ones; at most `2 + max_steps` lines. The server computes every result; the student never types a result.

| `op` | Lines used | `operand` | `target` | New line |
| --- | --- | --- | --- | --- |
| `add`, `subtract` | `eq` | a non-negative number or a variable term (`3`, `1/2`, `2y`, `y`) | `both`, `left` or `right` | the chosen side(s) changed, then collected |
| `multiply`, `divide` | `eq` | a non-zero number (negative allowed): integer or `p/q` | `both`, `left` or `right` | the chosen side(s) scaled, then collected |
| `add_equations`, `subtract_equations` | `eq` and `eq2` (the first minus or plus the second: `subtract` gives `eq - eq2`) | null | null (treated as both) | the two sides combined, then collected |
| `substitute` | `eq2` is the line `v = expression` (solved form), `eq` is the line containing `v` | null | null | `v` replaced by the expression in `eq`, NOT simplified (for example `x + (2x - 1) = 8`) |
| `simplify` | `eq` | null | null | brackets expanded and like terms collected; numeric fractions evaluated |

- Not allowed (no button, `step_invalid` if sent): "move a term across the equals sign" (the palette is balanced operations, so `MC-move-term-sign-unchanged` cannot arise inside a step; the sign is what the student must choose in `add` or `subtract`), dividing or multiplying by a variable or an expression, multiplying or dividing by 0, powers and roots, taking a line to the other side, deleting a line, free typing of a line.
- `target: left` or `right` is offered only when `allow_one_sided` is true (default). A one-sided step whose effect is non-zero breaks equivalence: result `incorrect`, the step is NOT applied, no new line, `step_index` does not advance; the balance picture tilts. A one-sided step with zero effect (add 0, multiply by 1) is equivalent and is judged like any valid step.
- Server validation: `eq`, `eq2` must exist and differ; `operand` matches its pattern (`^-?\d{1,2}(/\d{1,2})?$` for numbers, `^(\d{1,2}(/\d{1,2})?)?[a-z]$` for a variable term, whose letter must be a declared variable); a malformed or forbidden step is HTTP 422 `step_invalid`, no stored event (it is not an attempt). Event cap and `max_steps` as in the shared rules; after `max_steps` applied steps further steps and Reset are refused but the answer row stays open (section 11, cycle 40 ruling D-S14-04; this overrides the earlier word "locks").
- Event payload `answer` of `step_completed` (transient, never stored): `{op, operand, target, eq, eq2}` with `op` in the 8 values above (replaces the 4-key form of the earlier section; `eq2` is null for one-line ops).

### 4. Step result (the progress measure, final)

A step is judged by the server with sympy, in this order:
1. Equivalent? The new line must have the same solution set as its source line(s) (for `add_equations`, `subtract_equations`, `substitute`: the new line must hold at the solution of the system). If not: `incorrect` (not applied).
2. Else `correct` if at least one holds: (a) the new line has exactly one variable and is isolated (`v = number`); (b) it has fewer distinct variables with a non-zero coefficient than its smallest source; (c) it has fewer non-zero monomials, counted over both sides of the collected line, than its source (single-source ops); (d) `multiply` or `divide` in a system makes the absolute coefficients of some variable equal in the two given lines (elimination preparation; `prob-sy-04`: doubling (1) gives `6n + 4p = 52`, `p` coefficient 4 equals that of (2)); (e) `simplify` changed the displayed line; (f) `substitute` produced a line with one variable.
3. Else `partial` (valid and balanced, no progress: add 0, scaling that does not help, subtracting the equations of `prob-sy-03`, `simplify` on a collected line).
Fixtures: `x + 5 = 12`, subtract 5 both: `x = 7` correct; `2x + 3 = 11`, divide 2 both: `x + 3/2 = 11/2` partial (3 monomials before and after, not isolated), subtract 3 both: `2x = 8` correct; `3x + 2y = 16`, `5x - 2y = 8` add_equations: `8x = 24` correct; subtract_equations: `-2x + 4y = 8` partial; `divide` left only by 8: `incorrect`.

### 5. Final answer row (final)

- "I'm done" opens the answer row: one numeric field per declared variable (`x =`, `y =`), each optional, values as integer or `p/q`. `answer_submitted {answer: {values: {x: "3", y: "7/2"}}}` is checked by sympy against the server-held solution of the given equations (not against the bank's canonical string, so `n, p` need no mapping to "notebook, pen").
- One variable: `correct` or `incorrect`. System: both right `correct`; exactly one right and the other missing or wrong `partial`; none right `incorrect`.
- The chat remains a second, separate path: a typed chat answer to the problem is graded by the chat answer checker and produces no artifact event; each submission goes through exactly one path, so nothing is counted twice.
- `mc_id` (data-driven, from the item's `common_errors`, only an MC linked to the item's skill, never on `correct` or `partial`): `incorrect` with the two values equal to the swapped solution (`x` submitted as the true `y` and the reverse, true values different) gives `MC-ordered-pair-reversed` when the item lists it (all three items do; `prob-sy-04` lists the swap `{notebook: 4, pen: 6}`). `MC-solve-for-one-variable-only` is NOT assigned by the artifact (a first single-variable submission is a legal `partial`); it comes from the chat answer path (`x = 3`). A one-sided step gets `MC-operate-one-side-only` only when the item's skill links it (`alg-7-linear-eq-1var`; not `alg-8-system-linear-eq`, so `mc_id` is null for the three demo items). No step event ever carries any other `mc_id`.

### 6. Ladder behavior (final; no new signal, no config key changed)

| Event | Ladder effect |
| --- | --- |
| any committed `step_completed`, `answer_submitted`, `reset` | resets `long_pause` (shared S2) |
| `answer_submitted` `incorrect` | `wrong_streak` +1 (config `wrong_answer_submitted_counts_as_wrong_streak`); `correct` resets it |
| `answer_submitted` `partial` | no change to `wrong_streak` (ladder doc 6b/6c rule 1) |
| `step_completed` `incorrect` (rejected one-sided step) | no `wrong_streak` change: the step was not applied, so the state of the problem did not change; the balance tilt is the feedback. Decision recorded in open item 2 |
| `step_completed` `partial` | no change; three `partial` steps in a row stay a plain event, the Orchestrator may use them as context for a rung 2 nudge, not as a signal |
| `step_completed` `correct` | counts as a guided step attempted for the 2 to 4 entry condition (3 guided steps); an unaided correct step lets the next step go one rung lower (ladder de-escalation) |

Rung behavior: rung 2 only: one nudge per step in the chat, the student chooses and applies the step ("what would remove the `2y`?"); the tutor never names the operation or operand before the student's attempt. Rung 3: not used (check items are `quick-quiz`). Rung 4: swap to `show_solution`: the server generates a deterministic worked sequence in the same vocabulary (each step `correct` under section 4), shown as lines with their operation labels; then return to rung 3 with a new check question. Feedback at rungs 2 and 3 is only the three feedback strings below, never a reason or a value (S1a). Stored event: `template_id`, `kind`, `result`, `attempt_n` (counts `answer_submitted` only), `step_index`, `mc_id`; nothing else.

### 7. Strings (all `verified: false`; design defaults for teacher and native-speaker review; math terms only via the glossary; `{term:id}` resolves from the glossary; `{n}` an LTR isolate number or term, `{k}` `{a}` `{b}` an LTR isolate line label such as `(1)`, `{i}` a digit, `{line}` an LTR isolate equation)

| Key | Hebrew | English | Glossary terms |
| --- | --- | --- | --- |
| `eb.title.one` | `{term:equation}` | `{term:equation}` (Equation) | `equation` |
| `eb.title.system` | `{term:system-of-equations}` | `{term:system-of-equations}` (System of equations) | `system-of-equations` |
| `eb.lineLabel` | {k} | {k} | none |
| `eb.group.op` | פעולה | Operation | none (UI wording; native review) |
| `eb.group.target` | על | Apply to | none (UI wording) |
| `eb.group.value` | ערך | Value | none (UI wording) |
| `eb.group.line` | `{term:equation}` | `{term:equation}` | `equation` |
| `eb.target.both` | `{term:both-sides}` | `{term:both-sides}` | `both-sides` (new) |
| `eb.target.left` | ה`{term:side-of-equation}` השמאלי | the left `{term:side-of-equation}` | `side-of-equation` |
| `eb.target.right` | ה`{term:side-of-equation}` הימני | the right `{term:side-of-equation}` | `side-of-equation` |
| `eb.op.add` | `{term:add-verb}` | `{term:add-verb}` (Add) | `add-verb` |
| `eb.op.subtract` | `{term:subtract-verb}` | Subtract | `subtract-verb` |
| `eb.op.multiply` | `{term:multiply-verb}` | Multiply by | `multiply-verb` |
| `eb.op.divide` | `{term:divide-verb}` | Divide by | `divide-verb` |
| `eb.op.addEq` | `{term:adding-equations}` | `{term:adding-equations}` | `adding-equations` (new) |
| `eb.op.subEq` | `{term:subtracting-equations}` | `{term:subtracting-equations}` | `subtracting-equations` (new) |
| `eb.op.substitute` | `{term:substitution}` | `{term:substitution}` | `substitution` |
| `eb.op.simplify` | `{term:expanding-brackets}` ו`{term:collecting-like-terms}` | `{term:expanding-brackets}` and `{term:collecting-like-terms}` | `expanding-brackets`, `collecting-like-terms` |
| `eb.apply` | ביצוע | Apply | none |
| `eb.reset` | איפוס | Reset | none |
| `eb.done` | סיימתי | I'm done | none |
| `eb.balanced` | ה`{term:side-of-equation}` השמאלי וה`{term:side-of-equation}` הימני שווים. | The left and right `{term:side-of-equation}` are equal. | `side-of-equation` |
| `eb.unbalanced` | ה`{term:side-of-equation}` השמאלי וה`{term:side-of-equation}` הימני אינם שווים. | The left and right `{term:side-of-equation}` are not equal. | `side-of-equation` |
| `eb.announce.balanced` | שלב {i}: {op} {n}, {target}. `{term:equation}` חדשה {k}: {line} | Step {i}: {op} {n}, {target}. New `{term:equation}` {k}: {line} | `equation` |
| `eb.announce.eqop` | שלב {i}: {op}. `{term:equation}` חדשה {k}: {line} | Step {i}: {op}. New `{term:equation}` {k}: {line} | `equation` |
| `eb.feedbackCorrect` | נכון | Correct | none |
| `eb.feedbackPartial` | יש כאן חלק נכון. נסו שוב. | Part of this is right. Try again. | none |
| `eb.feedbackIncorrect` | עדיין לא. נסו שוב. | Not yet. Try again. | none |
| `eb.cap` | השלבים נגמרו. אפשר להזין תשובה או להמשיך בשיחה. | No steps left. You can enter your answer or continue in the chat. | none (cycle 40, replaces the earlier wording) |
| `eb.failedToRender` | לא הצלחתי להציג את ה`{term:equation}`. נמשיך בכתב. | I could not show the `{term:equation}`. Let's continue in text. | `equation` |
| teacher name (`teacher_strings.yaml`, key `equation-balancer`) | `{term:solving-equations}` | Equation balancer | `solving-equations` (new, cycle 40) |

Rules: no sentence is assembled from fragments except by these keys; `{op}` in `eb.announce.balanced` is the `eb.op.*` label of the applied step and `{target}` the `eb.target.*` label; no string states a solution value, the next operation or the operand to use; a full stop after an isolated unit stays at the visual left end (hebrew-math-rtl rule 5); `השמאלי` and `הימני` name the physical left and right of the LTR equation line (the equation never mirrors), so they are position words by design and not mirrored in Hebrew; plural Hebrew forms are avoided (the resolver has none), hence the compound terms; the operand is a separate LTR field labelled by the selected `eb.op.*` chip, never inlined in a Hebrew label.

### 8. Implementation checklist for the developer (in order)

1. Schema: write `app/shared/artifact-schemas/equation-balancer.schema.json` from the "Input schema" block (add `$schema`, `$id`); the step payload schema is the `answer` of section 3. Run the registry validator on the 3 items first.
2. Manifest entry (`apply_steps`: `student_acts`, `reveals_method: true`, `min_rung: 2`; `show_solution`: `reveals_method: true`, `reveals_solution: true`, `min_rung: 4`), events `[interaction, answer_submitted, step_completed, reset]`.
3. Server module (`equation_balancer.py`): sympy parse with implicit multiplication; the linearity and unique-solution validators of section 2; step engine of sections 3 and 4 (pure function of the original equations and the step list; replayable); answer check of section 5 against the solution computed from `params`; `show_solution` generator.
4. Client render: only lines, the palette and labels; the solution values never in the payload or DOM (leak guard on the three items' canonical answers).
5. Strings: `eb.*` into `he.json` and `en.json`, each `verified: false` in `strings.meta.json`; `{term:id}` resolves from the glossary (v0.9 adds `both-sides`, `adding-equations`, `subtracting-equations`).
6. Wire the planner path: the problem's `artifact` field is offered from rung 2; teacher display name from `teacher_strings.yaml`.
7. D-S13-03: apply the function-grapher start-marker rule (separate item in the same slice).

### 9. Additional tests (add to the list above; QA owns the files)

8. Swapped answer: `prob-sy-03` values `x = 7/2, y = 3` gives `incorrect` with `MC-ordered-pair-reversed`; `x = 3` only gives `partial` with `mc_id` null; `x = 3, y = 7/2` gives `correct`.
9. Step table of section 4 as fixtures, including `prob-sy-04` double (1) `correct`, `prob-sy-02` substitute then simplify (both `correct`), `prob-sy-03` subtract `partial`, `divide` by 0 `step_invalid` with no stored event.
10. One-sided step: not applied, `step_index` unchanged, balance tilts, event `incorrect` with `mc_id` null for the demo items, `wrong_streak` unchanged; the same step on an `alg-7-linear-eq-1var` fixture item carries `MC-operate-one-side-only`.
11. Rung floor: `apply_steps` at rung 1 rejected (`mode_not_allowed_at_rung`); an already inserted artifact survives a de-escalation to rung 1; `show_solution` at rung 2 or 3 rejected.
12. `elimination` with an equation set having no unique solution, a quadratic, and `x/y = 2` rejected with `params_invalid`.
13. Strings: every `eb.*` key in both languages, `verified: false`, every `{term:id}` resolves; no `eb.*` string contains a digit solution value.

### 10. Open items

1. Teacher or native review of all `eb.*` strings and the 3 new glossary terms (all `verified: false`).
2. Rejected one-sided steps do not feed `wrong_streak` (this spec). If QA scripts show a stuck student who can only repeat rejected steps, add a ladder-config key in a new curriculum version; no change now.
3. `one_variable` has no bank item; its prerequisites (`alg-8-linear-eq-deepening`, `alg-7-linear-eq-1var`) have no bank items either. Recommendation for v0.10: two one-variable items (one with a one-sided trap) tied to `alg-8-linear-eq-deepening`, after the demo subset question (OQ-09) is revisited.
4. `prob-sy-02` lists the `basic` track while the skill-map `basic` track note for this skill says graphical solution: product or teacher to confirm whether `basic` students get the substitution balancer.

### 11. Rulings of cycle 40 (slice 14 gate; override earlier text where they differ)

**D-S14-04 (step cap and the answer row): RULED. The answer row stays open after the cap; steps and Reset lock.**
- Reason: the cap limits the working, not the right to answer. Locking the answer row sends a student who used all steps to the chat with the work unrecorded, and a stuck student is the one the ladder most needs a graded attempt from. The chat path stays a second path (section 5); nothing is counted twice.
- Rules: only applied steps count toward `max_steps` (a rejected one-sided step does not). After the cap: a further `step` is refused (HTTP 422, no event); `reset` is refused (a Reset would grant a fresh cap and defeat it); `answer_submitted` through the answer row is accepted and graded as in section 5, including `wrong_streak` +1 on `incorrect`. "I'm done" stays available. A `correct` answer locks everything as before (D-S13-01 rule). The answer row is bounded by the shared event cap (60), not by a separate attempt limit.
- The cap text `eb.cap` now says the answer can still be entered (section 7). The cap-reached state shows the cap text once, in the artifact's live region.
- Margin: `prob-sy-04` needs 7 applied steps on its shortest worked path, cap 8. Keep the default 8 (a longer cap weakens the nudge to ask for help); items may set `params.max_steps` up to 12 when a bank item needs it. No bank change now.
- Developer: change the cap branch in `routes._balancer_answer` and the artifact record so `answer` is accepted when `steps_applied >= max_steps`; replace the QA pin `test_observation_d_s14_01_after_the_cap_the_answer_row_and_reset_are_refused` with: step refused, reset refused, answer accepted and graded, correct answer then locks all. Client: after the cap disable the operation form and Reset, keep "I'm done" and the answer row enabled.

**D-S14-05 (Hebrew teacher-view name): RULED. New glossary term `solving-equations` = "פתרון משוואות", unverified.**
- Reason: "משוואה" names the object, not the activity or the tool, and would equally describe any future equation artifact; the teacher view lists templates by what the student did, as with "ציר המספרים" and "מערכת צירים". "פתרון משוואות" says it is a solving-by-steps activity. The Hebrew word for the scale picture (מאזניים) is not used because the picture is optional decoration and the template covers systems.
- English teacher name unchanged: "Equation balancer". Hebrew and English now differ in framing; accepted (the same is true of other templates). Flagged for teacher review with the `eb.*` strings.
- Status (cycle 41 check): both rulings are already in the code (`equation_balancer.py` `_acts(answering=True)`; `teacher_strings.yaml` `he: "פתרון משוואות"`; glossary v0.9 `solving-equations`, `verified: false`). No developer action remains except the QA test replacement named above, if not yet done.
- Developer (done, kept for the record): `app/backend/data/teacher_strings.yaml` key `equation-balancer` `he` becomes "פתרון משוואות"; update the test that pins it to the glossary term `equation` (`test_equation_balancer.py`, QA string-table tests) to `solving-equations`. The glossary is v0.9 (in-place, draft), so no loader change.
