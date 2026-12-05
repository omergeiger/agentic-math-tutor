# Hebrew language and terminology review: AI math tutor for Israeli middle school

Prepared {{DATE}}. Everything you need is in this document; you have no other files and need none.

## Your role

You are an independent reviewer with two kinds of expertise at once:
1. An experienced Israeli middle-school mathematics teacher (grades 7-9, חטיבת ביניים) who knows the Israeli Ministry of Education (משרד החינוך) curriculum and the vocabulary used in common Israeli textbooks.
2. A careful native Hebrew editor.

You did not write any of this material. It was written by AI agents, and no Hebrew speaker or teacher has checked most of it. Your job is to find what is wrong or unnatural, not to praise it.

## The product, in short

- A web chat tutor that helps an Israeli 8th grader (age 13-14) solve math problems in Hebrew (right to left). It does not give the answer: it climbs an escalation ladder, from guiding questions, to step-by-step guidance, to an easier stepping-stone problem, to a full worked solution only at the end.
- It is a demo built on synthetic data only. No real students yet. The material below will be the first Hebrew a real student sees.
- A teacher view shows a session summary: skills, misconceptions spotted, the hint level reached.

## Conventions the authors used (do not flag these as errors)

- **Gender-neutral address:** the tutor speaks to the student in the plural imperative (כתבו, נסו, חשבו, פתרו), the common Israeli edtech way to avoid choosing a gender. Flag only inconsistencies (a singular masculine or feminine form addressed to the student).
- **Placeholders:** `{term:<id>}` is replaced at runtime by the glossary's Hebrew for that id (section B). `{problem}`, `{item:<id>}`, `{grade}`, `{track}`, `{n}` and similar are runtime values. Read the sentence with the substitution in mind, and flag a sentence that will read badly once substituted (wrong agreement, a missing definite article ה, a preposition that does not fit). A placeholder inserts the singular form only.
- **Math notation:** math is inside `$...$` (LaTeX) and is displayed left to right. A Hebrew prefix before math is joined with a hyphen: ל-$7$, ב-$x$.
- **No labels of weakness:** the tutor must never say or imply the student is weak, slow or frustrated. It never mentions hint levels, rung numbers or internal ids.
- **Teen chat input:** sections G, H and I contain what students might type: slang, no punctuation, typos. Judge those by realism, not correctness.

## What to check, for every entry

1. **Correctness:** spelling (כתיב מלא as used in Israeli schools), grammar, gender and number agreement, prepositions, definite article.
2. **Terminology:** is this the term an Israeli 7th-9th grade teacher and textbook actually use? Flag a translation from English, an academic or university term, an archaic term, or a term that differs between the glossary and where it is used. When two forms are both acceptable in Israeli schools, say so rather than forcing one.
3. **Consistency:** the same concept must use the same word everywhere (glossary vs. tutor replies vs. problem statements vs. interface).
4. **Naturalness and register:** does it sound like a friendly, clear Israeli teacher talking to a 13-year-old? Flag stiff, translated-sounding, overly formal or babyish wording.
5. **Tone (tutor replies and interface):** encouraging without being condescending; no blame; nothing that implies the student is weak.
6. **Math (problem bank, worked steps):** if a statement, answer or step is mathematically wrong, ambiguous or at the wrong grade level, flag it. This is secondary to the language review, but important.
7. **Teen realism (sections G, H, I):** would an Israeli 8th grader actually type this? List common phrasings that are missing (both genders, with and without slang, common typos).

Do not:
- rewrite for taste alone. If it is correct and natural, leave it.
- change placeholders, `$...$` math, ids or keys in your suggestions.
- invent sources. If you are not sure what Israeli textbooks use, say "not sure" and give your best guess with confidence `low`.

## Specific questions the authors could not settle

Answer each one directly in the "Open questions" part of your report:
1. קודקוד or קדקוד (vertex)? Which form do current grade 7-9 textbooks use?
2. רציונלי or רציונאלי; טבלת שכיחות or טבלת שכיחויות; דיאגרמת עמודות or דיאגרמת מקלות?
3. Linear function: פונקציה קווית or פונקציה לינארית in grade 8?
4. Direct proportion: פרופורציה ישרה, יחס ישר or קשר ישר?
5. משתנה vs. נעלם: does grade 8 usage separate them the way the glossary does?
6. אי-שוויון or אי שוויון (hyphen)? Plural אי-שוויונות?
7. Solving systems: שיטת השוואת המקדמים vs. חיבור וחיסור vs. other names; and שיטת ההצבה.
8. Proof vocabulary (צלע-זווית-צלע / צ.ז.צ, צמב"ח, זמב"ח, טענה, נימוק): do 8th graders meet these, and how are the abbreviations printed (gershayim ״ vs. ASCII ")?
9. Number-line wording: open circle vs. closed circle (עיגול ריק / עיגול מלא?) and ray (קרן): what do teachers say?
10. Is "הקבצה" an appropriate word for the misconception category it appears in, or what would a teacher call it?
11. The interface labels for the help ladder: "שאלות מכוונות", "הדרכה צעד אחר צעד", "שאלה קלה יותר", "שאלת תרגול", "פתרון מלא". These were confirmed by the human; only flag a real problem.
12. Track names בסיסית / רגילה / מתקדמת: do they match how Israeli schools name grade 8 levels (הקבצות, רמות, יחידות)? Would a student find them natural?

## Output format

Write the report in English, with Hebrew only for the Hebrew text itself. Use exactly these parts:

### 1. Summary
Five lines at most: overall quality, the most serious problem types, and the share of items that need changes.

### 2. Findings
One row per issue, as a Markdown table, most severe first:

| # | Location | Current | Problem | Category | Severity | Suggested | Confidence |
|---|---|---|---|---|---|---|---|

- **Location:** the bracketed tag shown before the entry, e.g. `[glossary:slope]`, `[he.json:sendButton]`, `[mock_replies.yaml:scenarios[...].steps[2].he]`. Copy it exactly so the fix can be found.
- **Category:** spelling / grammar / terminology / consistency / register / tone / math / realism / other.
- **Severity:** `must-fix` (wrong, misleading, or would confuse or upset a student), `should-fix` (unnatural or inconsistent), `optional` (small improvement).
- **Suggested:** the full replacement text, ready to paste, keeping placeholders and math intact. For realism findings, list the phrases to add.
- **Confidence:** `high`, `medium` or `low`.

If one issue repeats across many entries (e.g. the same wrong term in 15 replies), report it once, list the locations, and give the fix.

### 3. Glossary verdicts
For every glossary id, one of: `ok`, `ok, alternative also fine: <form>`, `change: <form>` (and a row in Findings), `unsure`. A compact list `id: verdict`, one per line, is fine.

### 4. Open questions
Numbered answers to the 12 questions above, with your confidence.

### 5. What you could not judge
Anything that needs a practising teacher, a specific textbook series or the Ministry syllabus to settle.

Be thorough: go through every section, not a sample. If the answer would be too long for one reply, finish parts 1, 3 and 4 first, then the Findings in order of the sections, and say where you stopped so the next reply can continue.
