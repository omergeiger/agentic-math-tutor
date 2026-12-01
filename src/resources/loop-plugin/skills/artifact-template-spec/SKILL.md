---
name: artifact-template-spec
description: Contract for interactive learning artifact templates that the tutor inserts into the chat (function grapher, geometry construction, equation balancer, number line, quick quiz). Apply when the architect designs the template library, the developer implements a template, the learning-designer links templates to skills, and the qa-engineer tests one.
---

# artifact-template-spec - Interactive Artifact Templates

Keeps every artifact template interchangeable for the tutor agent: the agent picks a template by ID and fills it with structured parameters. Templates are pre-built code, never generated at runtime.

## Template contract

Each template has a spec file `projects/<active_project>/docs/artifacts/<template-id>.md` and an implementation in the app per the architecture. The spec has these fields:

```markdown
# <template-id>
Purpose: <one line>
Skills: [<skill-map IDs it supports>]
Grades / tracks: <applicable range>
Selection hint: <when the tutor should choose it; data the planner uses>

## Input schema
<JSON Schema of the parameters the tutor fills; every field typed and bounded>

## Student interactions
<what the student can do; what events are emitted (e.g. answer_submitted, step_completed) and their payloads>

## Tutor feedback hooks
<how interaction events feed back into the conversation and the escalation ladder>

## i18n / RTL
<Hebrew and English strings come from i18n files using glossary terms; layout rules per hebrew-math-rtl (axes and numbers LTR, captions RTL, never mirror coordinates)>

## Accessibility
<keyboard operation, labels, contrast, no color-only meaning>

## Privacy
<events carry session-scoped IDs only; no free-text PII stored>

## Tests
<schema validation, rendering in he and en, interaction events, invalid-parameter handling>
```

## Rules

1. The tutor fills parameters only; it never sends HTML, code or styles. Invalid parameters are rejected by schema validation and the tutor falls back to text.
2. Templates read terms from the glossary and never embed curriculum content.
3. An artifact that reveals a full solution (e.g. a balancer that auto-solves) must respect the escalation ladder: solution-revealing modes are only enabled at rung 4.
4. Interaction events are the diagnostic agent's input and appear in the teacher view's teaching path.
5. Each template works at mobile width and on a projected screen.

## Starter set (MVP)

| ID | Purpose |
| --- | --- |
| `function-grapher` | Linear functions: plot, slope, intercepts, intersections |
| `geometry-construction` | Angles, triangles, angle bisectors |
| `equation-balancer` | Step-by-step solving of linear equations, one operation per step |
| `number-line` | Negative numbers, ordering, inequalities |
| `quick-quiz` | Multiple choice and short answer, used for reinforcement |

The architect may change this set via an ADR; the product-manager reflects it in the PRD.

## When to Apply

- architect: library design and the ADR on rendering technology.
- learning-designer: `Skills` and `Selection hint` fields; linking templates from the skill map.
- developer: implement exactly the spec, with its tests.
- qa-engineer: run each template's tests plus the RTL checklist.
Compliant = spec file complete, schema-validated parameters, he/en rendering correct, ladder respected, tests pass.
