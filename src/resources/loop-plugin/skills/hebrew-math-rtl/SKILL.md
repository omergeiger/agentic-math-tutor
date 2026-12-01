---
name: hebrew-math-rtl
description: Hebrew/English math glossary format and authority rules, plus RTL/LTR rendering rules for mixed Hebrew text and math. Apply when the learning-designer edits the glossary, when anyone writes Hebrew student-facing text, when the developer implements rendering, and when the qa-engineer checks terminology or rendering.
---

# hebrew-math-rtl - Hebrew Math Glossary and RTL Rendering

Protects two things the demo audience will notice immediately: Hebrew math terms that match the textbooks exactly, and correctly rendered right-to-left Hebrew around left-to-right formulas.

## Glossary

### Location and format

`projects/<active_project>/curriculum/vX.Y/glossary.yaml`:

```yaml
version: "0.1"
terms:
  - id: equation               # stable kebab-case ID
    he: משוואה
    en: equation
    he_plural: משוואות          # optional
    grades: [7, 8, 9]
    domain: algebra             # numbers-operations | algebra | geometry
    skill_ids: [alg-linear-eq-1var]
    notes: ""                   # usage notes, forbidden synonyms
    forbidden_variants: []      # e.g. colloquial or wrong forms
    source: "<textbook / curriculum section, or unverified>"
    verified: false             # true only after the human or a teacher confirms
```

### Authority rules

1. The glossary is the only source of Hebrew math terms for UI strings, tutor prompts (injected as data), artifacts, docs and tests.
2. A term not in the glossary is added as `verified: false` with a `source`; never invent a term inline.
3. Only the human (via human_directives.md) or a quoted teacher review can set `verified: true`. Agents never flip it themselves.
4. Changes follow curriculum versioning: new version directory + `curriculum/CHANGELOG.md` entry.
5. Unverified terms are allowed in the demo but reported by the QA gate (count and list); they do not block release.

### Seed terms (all start `verified: false`)

משוואה equation · נעלם unknown · ביטוי אלגברי algebraic expression · כינוס איברים דומים collecting like terms · פונקציה קווית linear function · שיפוע slope · נקודת חיתוך intersection point · מערכת משוואות system of equations · אי-שוויון inequality · ציר המספרים number line · מספר שלילי negative number · ערך מוחלט absolute value · שבר fraction · מונה numerator · מכנה denominator · אחוז percent · יחס ratio · חזקה power · שורש root · זווית angle · חוצה זווית angle bisector · משולש triangle · משולש שווה שוקיים isosceles triangle · היקף perimeter · שטח area · משפט פיתגורס Pythagorean theorem · חפיפת משולשים triangle congruence · דמיון משולשים triangle similarity

## RTL/LTR rendering rules

1. Hebrew UI: `dir="rtl"` on the document/chat container; English UI: `dir="ltr"`. Each message bubble sets `dir` from its language, not from the first character alone.
2. Every math expression is isolated as an LTR unit: wrap it in a math element (e.g. KaTeX/MathJax output or `<bdi dir="ltr">` / `unicode-bidi: isolate`) so operators, minus signs, parentheses and digits never reorder within Hebrew text.
3. Expressions are written left to right as in Israeli textbooks (`2x + 3 = 7`), even inside RTL sentences. Variables are Latin letters.
4. Negative numbers and subtraction: the minus sign stays attached on the left of the number inside the isolated unit (`-5`, never `5-`).
5. Punctuation that ends a Hebrew sentence after a formula stays at the visual left end of the sentence.
6. Student input fields accept mixed input; parse math with direction-independent logic, and show a rendered preview.
7. Artifacts: axis labels and numbers LTR; Hebrew captions and instructions RTL; coordinate systems are never mirrored. Number lines run left to right (negative on the left) in both languages.
8. Line breaks never split a math expression.
9. Fonts must include Hebrew glyphs and math symbols; no fallback boxes.

### Rendering test checklist (qa-engineer)

For each of: chat message, tutor question, student input preview, each artifact template, teacher view:
- Hebrew sentence with an inline equation at start, middle and end.
- Negative numbers, fractions, exponents, inequalities, parentheses.
- Sentence-final punctuation after a formula.
- Mixed Hebrew/English in one message.
- Narrow (mobile) width wrapping.
Assert DOM `dir` attributes and isolation, plus a visual snapshot where the stack supports it.

## When to Apply

- learning-designer: every glossary edit.
- developer: all text rendering, i18n strings, prompts (terms injected from the glossary), artifacts.
- qa-engineer: glossary conformance test (every Hebrew math term shown is in the glossary) and the rendering checklist.
- product-manager / architect: Hebrew terms in docs come from the glossary.
Compliant = no Hebrew math term outside the glossary; all math isolated LTR; checklist passes.
