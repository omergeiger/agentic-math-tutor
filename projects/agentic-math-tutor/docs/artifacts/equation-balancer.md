# equation-balancer

Purpose: Solve a linear equation or a system of two linear equations one operation per step, with the same operation applied to both sides, so that each step and its effect on the balance is visible.
Skills: `alg-8-system-linear-eq` (elimination and substitution), `alg-7-linear-eq-1var`, `alg-7-collect-like-terms`, `alg-7-word-problems`, `num-8-percent-reverse-change`, `alg-8-linear-eq-deepening`, `alg-8-fractional-equations`, `alg-8-system-word-problems`, `alg-8-zero-product`, `alg-9-quadratic-equation` (not in v0.1 scope: no quadratics). Demo subset: `alg-8-system-linear-eq` (3 problem items in v0.3), plus grade 7 one-variable equations used by persona scenarios. The skill map also lists it for `alg-8-inequality-1var`; v0.1 does not support inequalities (the number line carries that skill), so that listing is not served: Q-E recommendation (b), inequalities use the number line (README S1b); the learning-designer removes the listing once Q-E is answered.
Grades / tracks: grades 7 and 8; `basic` track uses one-variable mode with integer coefficients, `standard` and `advanced` add systems.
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
- Server step result: `correct` (a valid operation on both sides that moves toward the solution: it reduces the count of terms or isolates a variable, per the server's progress measure), `partial` (valid and balanced but not progressing, for example adding 0 or multiplying both sides in a way that makes the equation harder), `incorrect` (applied to one side only, so the balance tips and the step is rejected and not applied; or arithmetic done wrongly if the student typed the result, which this template never asks for). One-sided steps show the tilted balance and an "undo" is not needed because the step is not applied. Step cap: after `max_steps` the template locks and emits no more steps (the Orchestrator moves on).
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
2. Step semantics (sympy fixtures): for `3x + 2y = 16` and `5x - 2y = 8`, "add the equations" gives `8x = 24` and is `correct`; subtracting is valid but `partial` or `incorrect` per the progress measure (fixture-defined); a one-sided "divide the left side by 8" is rejected, not applied, and reported `incorrect`.
3. Server state is the source of truth: replaying the step list reproduces the displayed equations; a client sending a forged current-equation field is ignored (the event schema has no such field).
4. No auto-solve before rung 4: `show_solution` rejected at rung 1 to 3 (`mode_not_allowed_at_rung`); the solution values never appear in the client payload or DOM; a step the student has not taken is not displayed.
5. Hebrew fixtures: an equation line with minus signs and parentheses inside a Hebrew caption keeps its order; the equal sign alignment is identical in `he` and `en`; the page in `dir="rtl"` does not reverse the equation.
6. Keyboard: complete a two-step elimination, then submit the final answer, with the keyboard only.
7. Step cap: after `max_steps` the control locks and no further event is accepted.

## Next (not MVP): inequality mode with an explicit sign-flip step

Recorded 2026-12-04 (cycle 18, learning-designer; human answer OQ-31 option a, ADR-0007 Amendment 2). `alg-8-inequality-1var` uses the `number-line` template in MVP, and `equation-balancer` v0.1 does not support inequalities. Next item: extend `equation-balancer` to inequalities in one variable with an explicit sign-flip step.
- Intent: when a step multiplies or divides both sides by a negative number, the student must choose "reverse the sign" as a separate, visible step; the balance picture tilts and the step is not applied if it is skipped (targets `MC-no-flip-on-negative-multiply`).
- Contract hooks already decided: `reveals_method: true`, `min_rung: 2` (the operation palette is the method; never at rung 1), new template `schema_version`, same content-free events and the same refusal of `show_solution` before rung 4.
- When it ships: re-add `equation-balancer` to `alg-8-inequality-1var` `artifact_templates` and to `demo-subset.yaml` `artifact_template_coverage` in a new curriculum version, and add a stepping-stone or rung 2 item that uses it.
