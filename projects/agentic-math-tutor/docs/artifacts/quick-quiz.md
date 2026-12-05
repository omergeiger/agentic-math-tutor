# quick-quiz

Purpose: Show one multiple-choice or short-answer question inline, collect one committed answer, and report a content-free result (with the distractor's misconception ID) for diagnosis and the check question.
Skills: universal (`universal_templates` in `demo-subset.yaml`): any skill whose problem item is `multiple_choice` or has a short answer; also listed in the skill map for `num-7-negative-numbers`, `num-7-add-sub-integers`, `num-7-rational-fractions`, `alg-7-linear-eq-1var`, `num-8-roots`, `num-8-percent-reverse-change`, `alg-8-linear-eq-deepening`, `alg-8-linear-applications`, and others. Demo subset: all eight grade 8 skills (27 problem items in v0.3, of which 17 use `choices` and 10 use `short_answer`).
Grades / tracks: grades 7 to 9; all tracks.
Selection hint: use for check questions (D9 step 3b), stepping stones with a single numeric answer, reinforcement after a rung 3 success, and any item whose `format` is `multiple_choice`. Prefer another template when the skill is about doing something visual (marking, building, balancing). Planner data: the problem item's `format` and `artifact` entry; no other data needed. Tier 1.

## Input schema

```json
{
  "$id": "quick-quiz", "type": "object", "additionalProperties": false,
  "required": ["schema_version", "mode"],
  "properties": {
    "schema_version": {"const": "0.1"},
    "mode": {"enum": ["multiple_choice", "short_answer", "reveal_answer"]},
    "source": {"enum": ["choices", "inline"], "default": "choices"},
    "shuffle": {"type": "boolean", "default": false},
    "answer_type": {"enum": ["number", "ordered_pair", "equation", "inequality", "number_set", "text_choice"]},
    "unit_key": {"type": "string", "pattern": "^unit\\.[a-z_]{1,24}$"},
    "stem": {"type": "string", "maxLength": 200},
    "options": {
      "type": "array", "minItems": 2, "maxItems": 4,
      "items": {"type": "object", "additionalProperties": false, "required": ["label"],
                "properties": {"label": {"type": "string", "maxLength": 60}}}
    },
    "correct_index": {"type": "integer", "minimum": 0, "maximum": 3}
  },
  "allOf": [
    {"if": {"properties": {"source": {"const": "inline"}}, "required": ["source"]},
     "then": {"required": ["stem"]}},
    {"if": {"properties": {"source": {"const": "choices"}}},
     "then": {"not": {"anyOf": [{"required": ["stem"]}, {"required": ["options"]}, {"required": ["correct_index"]}]}}}
  ]
}
```

- Curriculum items use `{template: quick-quiz, source: choices}` (the stem and options come from the problem item itself, resolved by the gateway) or `{template: quick-quiz, mode: short_answer}`. In the problem bank `mode` is omitted for `source: choices`; the gateway defaults it to `multiple_choice`, and `short_answer` items default `source` to `choices` with no options. The schema above is the resolved form; the curriculum validator applies the defaults before validating.
- `source: inline` (live provider, free try only; never on the mock provider): the tutor supplies `stem`, 2 to 4 `options` and `correct_index`. `stem` and `label` may contain `$...$` math isolates; no markup, no URLs (a pattern check rejects `<`, `http`, backticks). The distractor rule (AC-08.5) applies to curriculum items; inline options carry no `mc_id`, are marked `source: inline` in `artifact_shown`, and never feed the Diagnostic agent.
- `answer_type` and `unit_key` are resolved from the problem item's `answer` block; they only select the input widget and a fixed unit label from i18n.

### Server-only fields per mode

| Mode | `student_acts` | `reveals_solution` | Server-only (never sent to client) |
| --- | --- | --- | --- |
| `multiple_choice` | yes | no | `correct`, `mc_id`, `mc_fit`, `why` of each choice; `correct_index`; the answer key |
| `short_answer` | yes | no | answer key, `common_errors` |
| `reveal_answer` | no | yes | none (shows the correct option or value); rung 4 or worked-example mode only |

Client `render` for `multiple_choice`: `{stem, options: [{option_id, label}]}` where `option_id` is a per-artifact random token, not the curriculum choice id. Order follows the item unless `shuffle` is true; the server holds the token-to-choice map.

## Student interactions

- `multiple_choice`: radio group; the student selects one option and presses "Check" (or Enter). Selecting alone emits nothing; "Check" emits `answer_submitted {option_id}`. One submission per attempt; after a wrong answer the tutor decides the next step (the quiz does not offer a free retry on its own). After a correct answer the group is locked.
- `short_answer`: one input using the chat-input component with the ADR-0005 formula preview and the typing syntax of OQ-25; "Check" or Enter emits `answer_submitted {answer}`. Equivalent forms are accepted by the server (sympy canonical compare).
- `reveal_answer`: shows the answer as a labelled "worked answer" with the item's `solution_outline` steps only when sent by the tutor at rung 4; no input.
- Reset is not offered in a quiz (a quiz is one attempt); the control row has only "Check".
- Server result mapping: `correct` or `incorrect`; for `multiple_choice` with a distractor the stored event carries `mc_id` of the chosen distractor, taken from the curriculum choice and never from the client. A `short_answer` that matches a `common_errors` entry is `incorrect` with that entry's `mc_id`, exactly like a matching distractor; this template never emits `partial` (single-answer item; ruling D-S10-12, `docs/pedagogy/escalation-ladder.md` 6c).

## Tutor feedback hooks

- `answer_submitted` + `incorrect` increments `wrong_streak` exactly like a typed wrong answer (shared S2) and the Orchestrator decides escalation; the tutor's next message may refer to the choice in words that come from the TurnPlan (`mc_id` name), not from the option text stored anywhere.
- A distractor `mc_id` feeds the Diagnostic agent under the detection rule in `docs/pedagogy/misconceptions.md` (the ADR-0007 rule: a single distractor selection is a candidate signal, not a detection by itself).
- On `correct`: the Orchestrator closes the problem (alone, with guidance or per the ladder state) or, for a check question, records the check result (AC-10.7); the next tutor message is a new problem when needed.
- The quiz is the vehicle for the D9 check question: it is a new problem with its own artifact options and starts at rung 1.

## i18n / RTL

- Stem and option labels are curriculum content in `he` and `en` (`statement.*`, `choices[].label`); the template renders them and embeds none. Fixed strings (Check, Correct, Not quite, unit labels, "short answer" hint) come from `i18n/{he,en}.json`; any Hebrew math term uses a glossary key.
- Option text is an RTL block in Hebrew with `$...$` formulas as isolated LTR units (hebrew-math-rtl rule 2); the radio control sits on the leading edge in the page direction (right in Hebrew). Option letters (A, B, C, D) are Latin in `en` and sub-question style Hebrew letters in `he` come from the i18n table, never hard-coded. Negative numbers and decimals inside labels stay inside the isolate.
- No canvas: the quiz has no `<svg>`; the LTR-canvas rule applies only to the number or point input of `ordered_pair`, which is a single LTR isolate `(x, y)`.

## Accessibility

`<fieldset>` with `<legend>` (the stem) and native radio inputs; arrow keys move within the group, Space selects, Enter on "Check" submits. The short-answer input has a label from i18n and a described-by line stating the expected format (for example "a number"); a live region announces "correct" or "not quite" with text, not color alone (an icon shape plus text). Target size 40 px or more; options stack vertically at 360 px and at 1280x720.

## Privacy

Shared S6. In addition: the chosen option text and typed answer never enter the stored event; `option_id` tokens are not stored beyond the session-scoped artifact record, and the token map is deleted with the session. `mc_id` is a catalog ID, not student content. The inline source accepts model-written text only on the live provider; it is not logged (no content logging in any build).

## Tests

Shared S7, plus:
1. Distractor rule: every `choices` item in v0.3 has exactly one `correct: true` and every distractor has an `mc_id` linked to the skill (the validator and this template refuse an item with an unmapped distractor, `quiz_distractor_rule`).
2. Server-only fields: the SSE payload and the DOM never contain `correct`, `mc_id`, `why` or the key (string search over the serialized payload and `document.body.innerHTML` for each of the 27 v0.3 items).
3. Event mapping: selecting each distractor of a fixture item stores one event with the right `mc_id` and `result: incorrect`; the correct option stores `correct` and no `mc_id`.
4. `short_answer` accepts equivalent forms (`y = 2x + 1` and `y = 1 + 2x`) and flags a `common_errors` wrong answer as `incorrect` with its `mc_id` (never `partial`; same result as the matching distractor).
5. Inline source: rejected with `schema_invalid` on the mock provider and when `stem` has markup; `correct_index` is never in the client payload.
6. Shuffle: option order differs across two renders with the same seed removed, the mapping stays correct.
7. he and en fixtures with a negative number and a fraction inside a Hebrew option (hebrew-math-rtl rule 2 and 5): no reordering of the formula, minus sign intact.
