---
name: escalation-ladder
description: The tutoring escalation ladder protocol (Socratic, guided walkthrough, easier reinforcement question, full solution last) with MVP frustration signals and thresholds. Apply when the learning-designer specifies tutor behavior, the developer implements the tutor agent, and the qa-engineer writes or runs pedagogical evals.
---

# escalation-ladder - Tutoring Escalation Ladder

Protects the product's core pedagogical promise: the tutor never leads with a full solution, and escalates support only as the student's behavior warrants. This must not drift between spec, code and tests.

## Protocol

### Rungs

| Rung | Name | Tutor behavior | Forbidden |
| --- | --- | --- | --- |
| 1 | Socratic questioning | Ask guiding questions that point at the next idea; ask the student to explain their reasoning; acknowledge partial progress. | Stating the answer, the final value or the full method. |
| 2 | Guided walkthrough | Break the problem into small steps; give one nudge per step and ask the student to do that step. | Doing more than one step for the student at a time; giving the final answer. |
| 3 | Reinforcement | After the student completes the problem (alone or guided), pose a follow-up question on the same principle at an easier or equal level to confirm it stuck. | Skipping reinforcement after a rung-2 walkthrough. |
| 4 | Full worked solution | Show the complete solution with explanation, then return to rung 3 with a new reinforcement question. | Reaching rung 4 without the entry conditions below. |

Every new problem starts at rung 1. The ladder state is per problem, not per session.

### MVP frustration signals (behavioral only)

Typed-text emotion detection is unreliable, so the MVP uses only these signals. Default thresholds below are owned by the learning-designer, versioned in `docs/pedagogy/escalation-ladder.md`, and loaded as configuration data (never hardcoded in prompts).

| Signal | ID | Default threshold |
| --- | --- | --- |
| Repeated wrong answers on the same step | `wrong_streak` | 2 consecutive |
| Long pause with no input | `long_pause` | 90 s |
| Short or negative reply ("לא יודע", "idk", "whatever", "?", "אין לי מושג") | `negative_reply` | 1 occurrence (counts toward escalation, does not escalate alone unless repeated twice) |
| Explicit request for help or the answer | `help_request` | 1 occurrence |

### Transitions

- **1 to 2:** `wrong_streak` reached, OR `long_pause` + any other signal, OR 2 `negative_reply`, OR `help_request` after at least one Socratic exchange.
- **2 to 3:** student completes the problem.
- **2 to 4:** at least 3 guided steps attempted on the problem AND a further `wrong_streak` or repeated `help_request`. A first `help_request` at rung 1 never jumps to rung 4.
- **4 to 3:** always, immediately after the worked solution.
- **De-escalation:** when the student answers a step correctly without help, the next step returns one rung lower (not below 1).
- **Adaptation:** thresholds may be adjusted per level/track (הקבצה) and per stated preference within the ranges the learning-designer defines; adjustments are logged.

### Logging for the teacher view

For each problem, record (no PII, session-scoped IDs only): skill ID, rung transitions with the triggering signal IDs, misconception IDs detected, outcome (solved alone / solved guided / shown solution), reinforcement result. This is the "teaching path taken" in the teacher view.

## When to Apply

- learning-designer: writes `docs/pedagogy/escalation-ladder.md` following this protocol; may tune thresholds and examples, not the rung order or the forbidden behaviors.
- developer: implements the ladder as explicit state in the tutor agent (not only as prompt instructions), with thresholds loaded from data, and unit-tests the transitions.
- qa-engineer: pedagogical evals per persona assert: no rung-4 content before the entry conditions; correct escalation on each signal; reinforcement after rung 2 and 4; logs complete.
Compliant = no full solution or final answer before rung 4 entry conditions; every transition explained by a logged signal.
