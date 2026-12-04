# Problem bank format (curriculum v0.4)

Data contract for `curriculum/v0.4/problems/<skill-id>.yaml` (one file per demo-subset skill). Follows ADR-0004 (curriculum as versioned data). Items are data only: no prompt text, no thresholds (thresholds live in `ladder-config.yaml`). Schema validation by the loader is the developer's; the checks in `tests/scripts/problem_bank_check.py` are the learning-designer's reference rules.

## File

```yaml
version: "0.7"
skill_id: <skill-map ID>      # must be in demo-subset.yaml grade 8
problems: [ <item>, ... ]
```

## Item fields

| Field | Required | Meaning |
| --- | --- | --- |
| `id` | yes | Stable, unique, kebab-case, never reused. `prob-<skill short>-NN` (main) or `-cN` (check) or `-sN` (stepping stone) |
| `role` | yes | `main` (offered as a problem), `check` (D9 step 3b, equal or easier level), `stepping_stone` (D9 step 3a easier question). Any item can serve as a worked example (`solution_outline`) |
| `difficulty` | yes | 1 (entry), 2 (standard), 3 (extension). Ordinal within the skill, not across skills |
| `tracks` | yes | Tracks (`basic`, `standard`, `advanced`) the item suits. A hypothesis (OQ-12 open), not a filter on the skill |
| `format` | yes | `free_response` or `multiple_choice` |
| `source` | yes | `grade8-spec N.N` (based on a canonical example or topic of the secondary reference, D10) or `team` (designer-authored). The MoE source of the skill is on the skill-map entry; where the spec and the MoE program conflict the MoE program wins (no item uses a spec-only scope item) |
| `verified` | yes | `false` for all items until a teacher reviews content and Hebrew wording (agents never set true) |
| `statement.he` / `statement.en` | yes | Student-facing stem. Math inside `$...$` is an LTR isolate (hebrew-math-rtl rule 2). Latin letters for vertices and variables. Hebrew letters never label geometry |
| `statement.parts` | optional | Sub-questions `{key: a, he, en}`; the UI renders Hebrew letters from the key via i18n |
| `statement.data` | optional | Structured data shown with the stem (e.g. a table) |
| `glossary_terms` | yes | Glossary IDs for every Hebrew math term used in `statement.he` and choice labels (script lint: every glossary term whose Hebrew form occurs in the text must be listed, and every ID must exist) |
| `answer` | yes | Canonical key (below) |
| `verify_sympy` | yes | QA-only: a Python/sympy boolean expression that re-derives the key. Never evaluated by the app at runtime |
| `solution_outline` | yes | Ordered `{goal, math}` steps. `goal` is a snake_case identifier (language neutral); `math` is plain math. The tutor writes the explanation; the outline feeds rung 2 steps, rung 4 and worked-example mode. Never shown before rung 4 or an explicit worked-example request |
| `common_errors` | main, free-response checks | `{mc_id, wrong_answer, derivation}`: wrong answers the diagnostic matcher maps to a misconception (the MC must be linked to the item's skill) |
| `choices` | multiple_choice | `{id, label, value, correct, mc_id, mc_fit, why}` |
| `check_pool` | main | Ordered item IDs usable as the D9 check: same skill, role check or a main item, `difficulty` less than or equal to this item's, at least 2 (attempt 2 needs another item) |
| `stepping_stone_pool` | main | Item IDs strictly easier (lower difficulty) than this item, same skill; may be empty |
| `artifact` | yes | `{template, params}` where `template` is one of the five template IDs and the skill-map `artifact_templates` list contains it (exception: `quick-quiz` is universal for multiple-choice and short-answer items, declared as `universal_templates` in `demo-subset.yaml`). `params` are DRAFT until the template specs in `docs/artifacts/` exist (architect). `quick-quiz` with `source: choices` renders the item's own choices; `mode: short_answer` renders a free-response quiz |

## v0.4 rules (cycle 14, QA N-5, N-6, N-8)

- **Choice order (N-5).** The list order of `choices` is the authored order, not the display order. The renderer must shuffle the displayed order with a seeded RNG (the seed is a test input; QA asserts the correct option's displayed position is not fixed across items and across seeds). In the data, the correct option is placed at list index 0, 1 or 2 in rotation (not always first), and `id` follows list position (`a`, `b`, `c`); an `enum` answer's `canonical` equals the correct choice's `id`. The check script fails if the correct position is skewed.
- **`verify_sympy` (N-6).** Every item re-derives its key from the givens. Constants (`'True'`, `'70 != 90'`) are rejected. Rule-based items (congruence criteria, vertex correspondence, angle between sides) encode the rule over the data in a short Python/sympy expression. Still QA-only; the app never evaluates it.
- **Stepping stones (N-8).** Every skill has at least one `role: stepping_stone` item (difficulty 1, strictly easier than any difficulty 2 or 3 main item of the skill). Every main item of difficulty 2 or 3 has a `stepping_stone_pool` of at least 2 items that starts with a `stepping_stone` item, so step 3a and its second attempt can run on the mock provider for all 8 skills. Difficulty 1 main items have no stone pool by design (nothing is easier); the tutor then does not use step 3a and logs `stepping_stone.used = false`, reason code `not_used` (`stepping_stone_definitions` in `ladder-config.yaml`).

## Answer types

`number` (+ optional `unit`), `ordered_pair`, `equation` (line: compared after solving for `y`), `inequality` (ASCII `<`, `>`, `<=`, `>=`), `point_set`, `number_set`, `enum` (with `values`), `multi_part` with `parts: {key: answer}` (keys equal `statement.parts` keys, or named quantities when there are no parts). `canonical` strings are sympy-parsable. Equivalent forms are the answer checker's job (sympy canonical compare); no equivalence list is stored.

## Multiple-choice rule (PRD AC-06.5 distractor rule, AC-08.5)

One `correct: true` choice and 2 or 3 distractors. Every distractor has an `mc_id` linked to the item's own skill in `misconceptions.yaml`; no unmapped or generic distractor. A repeated `mc_id` within one item is allowed only with different `value`s. `mc_fit: direct` means the wrong value is exactly what the misconception produces; `partial` means the value is a plausible variant of the same belief (used only where the catalog links a single misconception to the skill: `alg-8-inequality-1var`, `num-8-percent-applications`). Items with `partial` distractors are reported by the check script, not hidden; teacher review should confirm or request a new catalog entry.

## Scope limits applied (skill map `grade8_scope_limits`)

Latin capital letters for vertices; Hebrew letters only as sub-question numbering (rendered from part keys); no trigonometry, Thales theorem, quadrilateral-family proofs or converse theorem; justification asked for in words, never a formal two-column proof (conflict C2); no grading or points.

## Privacy

Items are fixed content with no student data. Currency, names and contexts are invented (the VAT rate in `prob-pc-04` is an exercise value, not law). No real person or school appears.
