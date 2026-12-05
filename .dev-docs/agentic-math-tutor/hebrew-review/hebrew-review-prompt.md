# Hebrew language and terminology review: AI math tutor for Israeli middle school

Prepared 2026-12-05. Everything you need is in this document; you have no other files and need none.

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



---

## Material to review


### A. App interface strings (student and teacher screens)
Source: `app/frontend/src/i18n/he.json` with `en.json` alongside. `status: human` means the human already confirmed the Hebrew; still flag a real error there, but expect few. `{name}` are runtime variables; `{term:id}` are glossary placeholders.

```text
[he.json:title] (unverified) HE: מורה וירטואלי למתמטיקה
    EN: Virtual math tutor
    NOTE: W1 title (placeholder wording kept)
[he.json:endSession] (unverified) HE: סיום שיחה
    EN: End conversation
    NOTE: W2 A; en was "End"
[he.json:scriptedBadge] (unverified) HE: מדומה: מצב הדגמה
    EN: Scripted demo mode
    NOTE: W9b B (AC-20.2)
[he.json:gradeTrack] (unverified) HE: כיתה {grade} · רמה {track}
    EN: Grade {grade} · {track}
    NOTE: W2 C
[he.json:grade_7] (unverified) HE: ז
    EN: 7
    NOTE: W1
[he.json:grade_8] (unverified) HE: ח
    EN: 8
    NOTE: W1
[he.json:grade_9] (unverified) HE: ט
    EN: 9
    NOTE: W1
[he.json:track_basic] (unverified) HE: בסיסית
    EN: Basic
    NOTE: W1 (OQ-12 track names unverified)
[he.json:track_standard] (unverified) HE: רגילה
    EN: Standard
    NOTE: W1
[he.json:track_advanced] (unverified) HE: מתקדמת
    EN: Advanced
    NOTE: W1
[he.json:langSwitchLabel] (unverified) HE: שפה
    EN: Language
    NOTE: W1 (language selector label)
[he.json:send] (unverified) HE: שליחה
    EN: Send
    NOTE: W2
[he.json:inputPlaceholder] (unverified) HE: כתבו את התשובה...
    EN: Type your answer...
    NOTE: W2
[he.json:inputLabel] (unverified) HE: התשובה שלכם
    EN: Your answer
    NOTE: W2
[he.json:previewLabel] (unverified) HE: תצוגה מקדימה
    EN: Preview
    NOTE: W2 I
[he.json:thinking] (unverified) HE: חושב...
    EN: Thinking...
    NOTE: W9a
[he.json:tutorLabel] (unverified) HE: מורה
    EN: Tutor
    NOTE: W2
[he.json:studentLabel] (unverified) HE: אני
    EN: Me
    NOTE: W2
[he.json:errorBanner] (human) HE: ההודעה שלכם לא אבדה - נסו שוב
    EN: Your message was not lost - try again
    NOTE: E1, human-confirmed text (orchestrator brief 2026-12-04); replaces the placeholder "לא הצלחנו לקבל תשובה כרגע. ההודעה שלכם נשמרה."
[he.json:retry] (unverified) HE: נסו שוב
    EN: Try again
    NOTE: W9a button (same wording as the E1 banner; developer may prefer a different button label)
[he.json:endConfirmText] (unverified) HE: לסיים את השיחה? נתוני השיחה יימחקו.
    EN: End the conversation? The conversation data will be deleted.
    NOTE: W10a
[he.json:endConfirmYes] (unverified) HE: סיום
    EN: End
    NOTE: W10a
[he.json:endConfirmNo] (unverified) HE: ביטול
    EN: Cancel
    NOTE: W10a
[he.json:endedNotice] (unverified) HE: השיחה הסתיימה ושום מידע לא נשמר.
    EN: The conversation ended and no data was saved.
    NOTE: W10b (AC-16.6)
[he.json:newSession] (unverified) HE: שיחה חדשה
    EN: New conversation
    NOTE: W10
[he.json:aiDisclosure] (human) HE: זהו מורה וירטואלי המופעל על ידי בינה מלאכותית, לא אדם. הוא עלול לטעות, ולכן אם משהו לא נראה לכם הגיוני אפשר לשאול אותו שוב או לשאול מורה.
    EN: This is a virtual tutor powered by artificial intelligence, not a person. It can make mistakes, so if something does not look right, ask it again or ask a teacher.
    NOTE: shown at the start of every student chat; confirmed by the human 2026-12-04 (Q-AI-DISCLOSURE); legal review (OQ-06) still gates real-student use
[he.json:aiDisclosureScripted] (human) HE: בגרסת ההדגמה הזאת התשובות כתובות מראש ואינן נוצרות בזמן אמת.
    EN: In this demo version the replies are written in advance and are not generated live.
    NOTE: second line, shown only while the mock provider answers (AC-20.2); confirmed by the human 2026-12-04 (Q-AI-DISCLOSURE)
[he.json:trialNotice] (human) HE: שיחת ניסיון - שום מידע לא נשמר
    EN: Trial conversation - no information is saved
    NOTE: W8 notice, human-confirmed text (orchestrator brief 2026-12-04); replaces "סשן ניסיון, ללא שמירה"
[he.json:supportLevel_socratic] (human) HE: שאלות מכוונות
    EN: Guiding questions
    NOTE: F-7 human-confirmed
[he.json:supportLevel_guided] (human) HE: הדרכה צעד אחר צעד
    EN: Step-by-step guidance
    NOTE: F-7 human-confirmed
[he.json:supportLevel_easier] (human) HE: שאלה קלה יותר
    EN: Easier question
    NOTE: F-7 human-confirmed
[he.json:supportLevel_check] (human) HE: שאלת תרגול
    EN: Practice question
    NOTE: F-7 human-confirmed
[he.json:supportLevel_full] (human) HE: פתרון מלא
    EN: Full solution
    NOTE: F-7 human-confirmed
[he.json:reason_wrong_streak] (human) HE: טעויות חוזרות באותו צעד
    EN: Repeated mistakes on the same step
    NOTE: F-9 human-confirmed
[he.json:reason_long_pause] (human) HE: הפסקה ארוכה ללא פעולה
    EN: Long pause with no activity
    NOTE: F-9 human-confirmed
[he.json:reason_negative_reply] (human) HE: תגובות קצרות או שליליות
    EN: Short or negative replies
    NOTE: F-9 human-confirmed
[he.json:reason_help_request] (human) HE: בקשת עזרה
    EN: Request for help
    NOTE: F-9 human-confirmed
[he.json:checkDividerLabel] (human) HE: עוד שאלה בנושא
    EN: Another question on this topic
    NOTE: C-9 divider, human-confirmed; same text after a success and after a full solution
[he.json:workedExampleBadge] (human) HE: מצב דוגמאות פתורות
    EN: Worked-examples mode
    NOTE: W15 teacher-only badge, human-confirmed; never shown in the student chat (AC-16.5)
[he.json:moveMoreSupport] (unverified) HE: מעבר לתמיכה רבה יותר
    EN: Move to more support
    NOTE: F-8 proposal
[he.json:moveLessSupport] (unverified) HE: מעבר לתמיכה פחותה
    EN: Move to less support
    NOTE: F-8 proposal
[he.json:pickerTitle] (unverified) HE: בחרו תלמיד/ה לדוגמה (כל התלמידים מדומים)
    EN: Choose an example student (all students are simulated)
    NOTE: W1 C
[he.json:syntheticMark] (unverified) HE: מדומה
    EN: Simulated
    NOTE: W1 D
[he.json:startButton] (unverified) HE: התחל
    EN: Start
    NOTE: W1
[he.json:freeTry] (unverified) HE: ניסיון חופשי
    EN: Free try
    NOTE: W1 E
[he.json:gradeLabel] (unverified) HE: כיתה
    EN: Grade
    NOTE: W14
[he.json:trackLabel] (unverified) HE: רמה
    EN: Track
    NOTE: W14
[he.json:languageHebrew] (unverified) HE: עברית
    EN: Hebrew
    NOTE: W14
[he.json:freeTryMockNotice] (unverified) HE: במצב הדגמה אין מודל חי: אפשר לבחור תלמיד/ה לדוגמה, ללא קלט חופשי מלא.
    EN: Demo mode has no live model: choose an example student; full free input is not available.
    NOTE: W14 (AC-14.4)
[he.json:freeTryLiveNotice] (unverified) HE: הקלט נשלח לשירות מודל חיצוני. אין להקליד שמות או פרטים אישיים.
    EN: Your input is sent to an external model service. Do not type names or personal details.
    NOTE: W14 (ADR-0008); only after Q-TERMS
[he.json:freeInputNeedsLiveModel] (unverified) HE: קלט חופשי דורש את המודל החי, שאינו פעיל בגרסה זו. בחרו תלמיד/ה לדוגמה או נסו בעיה מהרשימה.
    EN: Free input needs the live model, which is not active in this version. Choose an example student or try a problem from the list.
    NOTE: W9b (AC-14.4)
[he.json:freeTryWelcome] (unverified) HE: כתבו נושא או תרגיל, או בחרו מהרשימה.
    EN: Type a topic or a problem, or pick one from the list.
    NOTE: free-try matcher spec v0.1 section 8 (D-G44-01)
[he.json:freeTryOfferIntro] (unverified) HE: תרגילים לכיתה שלכם:
    EN: Problems for your grade:
    NOTE: free-try matcher spec v0.1 section 8 (D-G44-01)
[he.json:freeTryMatchedIntro] (unverified) HE: הנה תרגיל בנושא {skill_name}:
    EN: Here is a problem on {skill_name}:
    NOTE: free-try matcher spec v0.1 section 8 (D-G44-01)
[he.json:freeTryAskFirst] (unverified) HE: לפני שמתחילים, מה אתם מבחינים בו קודם? כתבו את הצעד הראשון.
    EN: Before we start, what do you notice first? Write your first step.
    NOTE: free-try matcher spec v0.1 section 8 (D-G44-01)
[he.json:freeTryFinishCurrentFirst] (unverified) HE: נסיים קודם את התרגיל הזה, ואחר כך נעבור למה שביקשתם.
    EN: Let us finish this problem first, then we can move to what you asked.
    NOTE: free-try matcher spec v0.1 section 8 (D-G44-01)
[he.json:freeTryLaterTopic] (unverified) HE: זה נושא למועד מאוחר יותר ואני לא מלמד אותו בגרסה הזו. נמשיך בתרגילים מהרשימה.
    EN: That is a later topic and I do not teach it in this version. Let us continue with problems from the list.
    NOTE: free-try matcher spec v0.1 section 8 (D-G44-01)
[he.json:freeTryOutsideDemo] (unverified) HE: הנושא הזה מחוץ לתת-הקבוצה של הדמו. הנה תרגילים שכן נמצאים בה:
    EN: That topic is outside the demo subset. Here are problems that are in it:
    NOTE: free-try matcher spec v0.1 section 8 (D-G44-01)
[he.json:freeTryNotThisGrade] (unverified) HE: הנושא הזה לא ברשימה של הכיתה שלכם בגרסה הזו. הנה תרגילים לכיתה שלכם:
    EN: That topic is not on the list for your grade in this version. Here are problems for your grade:
    NOTE: free-try matcher spec v0.1 section 8 (D-G44-01)
[he.json:freeTryProviderError] (unverified) HE: לא הצלחתי להכין תשובה כרגע. הנה התרגיל שוב:
    EN: I could not prepare a reply just now. Here is the problem again:
    NOTE: free-try matcher spec v0.1 section 8 (D-G44-01)
[he.json:freeTryNudgeRung1] (unverified) HE: בואו ניקח צעד קטן יותר. מה הדבר הראשון שהייתם עושים כאן?
    EN: Let us take a smaller step. What is the first thing you would do here?
    NOTE: developer draft, cycle 45 (free-try planner replies the spec leaves open, O-1); teacher review pending
[he.json:freeTryNudgeRung2] (unverified) HE: בואו נתקדם צעד אחד בכל פעם. כתבו רק את הצעד הבא שהייתם עושים.
    EN: Let us go one step at a time. Write only the next single step you would do.
    NOTE: developer draft, cycle 45 (free-try planner replies the spec leaves open, O-1); teacher review pending
[he.json:freeTryCorrect] (unverified) HE: נכון, כל הכבוד.
    EN: Correct, well done.
    NOTE: developer draft, cycle 45 (free-try planner replies the spec leaves open, O-1); teacher review pending
[he.json:freeTryCheckRetry] (unverified) HE: לא בדיוק. ננסה שאלה נוספת באותו נושא.
    EN: Not quite. Let us try another question on the same topic.
    NOTE: developer draft, cycle 45 (free-try planner replies the spec leaves open, O-1); teacher review pending
[he.json:freeTryCheckDone] (unverified) HE: נמשיך הלאה.
    EN: Let us move on.
    NOTE: developer draft, cycle 45 (free-try planner replies the spec leaves open, O-1); teacher review pending
[he.json:freeTryBackToProblem] (unverified) HE: חוזרים לתרגיל שלנו:
    EN: Back to where we were:
    NOTE: developer draft, cycle 45 (free-try planner replies the spec leaves open, O-1); teacher review pending
[he.json:freeTryAskExample] (unverified) HE: רוצים לראות דוגמה פתורה? אם כן, כתבו זאת.
    EN: Would you like to see a worked example? If so, say so.
    NOTE: developer draft, cycle 45 (free-try planner replies the spec leaves open, O-1); teacher review pending
[he.json:freeTryExampleLater] (unverified) HE: דוגמאות פתורות עדיין לא זמינות בגרסה הזו. נמשיך עם התרגיל.
    EN: Worked examples are not available in this version yet. Let us keep going with the problem.
    NOTE: developer draft, cycle 45 (free-try planner replies the spec leaves open, O-1); teacher review pending
[he.json:toPicker] (unverified) HE: למסך הבחירה
    EN: To the start screen
    NOTE: W9b
[he.json:backToPicker] (unverified) HE: חזרה למסך הבחירה
    EN: Back to the start screen
    NOTE: W8c
[he.json:thumbsUpLabel] (unverified) HE: תשובה מועילה
    EN: Helpful reply
    NOTE: W2 F (AC-07.2); tutor-quality counter only
[he.json:thumbsDownLabel] (unverified) HE: תשובה לא מועילה
    EN: Not a helpful reply
    NOTE: W2 F (AC-07.2)
[he.json:partLabel_a] (unverified) HE: א'
    EN: a)
    NOTE: FORMAT.md: sub-question letters rendered from part keys
[he.json:partLabel_b] (unverified) HE: ב'
    EN: b)
    NOTE: FORMAT.md
[he.json:partLabel_c] (unverified) HE: ג'
    EN: c)
    NOTE: FORMAT.md
[he.json:partLabel_d] (unverified) HE: ד'
    EN: d)
    NOTE: FORMAT.md
[he.json:artifactCheck] (unverified) HE: בדיקה
    EN: Check
    NOTE: W2, W6, W16 button
[he.json:artifactReset] (unverified) HE: איפוס
    EN: Reset
    NOTE: W2, W6, W16 button
[he.json:artifactFailed] (unverified) HE: לא ניתן להציג את האיור. הנה המשימה במילים:
    EN: The figure cannot be shown. Here is the task in words:
    NOTE: W6b (AC-20.4, AC-20.5)
[he.json:artifactFallbackNumberLine] (unverified) HE: סמנו על {term:number-line} את הפתרון של {term:inequality}, מ-{lo} עד {hi}. המשתנה הוא {var}.
    EN: Mark the solution of the {term:inequality} on a {term:number-line} from {lo} to {hi}. The variable is {var}.
    NOTE: AC-20.4 text fallback (cycle 47); terms by glossary id; teacher review pending
[he.json:artifactFallbackGrapher] (unverified) HE: עבדו עם {term:graph} של {term:linear-function} על רשת.
    EN: Work with the {term:graph} of a {term:linear-function} on a grid.
    NOTE: AC-20.4 text fallback (cycle 47); terms by glossary id; teacher review pending
[he.json:artifactFallbackBalancer] (unverified) HE: פתרו {term:system-of-equations} צעד אחר צעד, במשתנים {vars}.
    EN: Solve the {term:system-of-equations} step by step, in the variables {vars}.
    NOTE: AC-20.4 text fallback (cycle 47); terms by glossary id; teacher review pending
[he.json:artifactFallbackGeometryRoles] (unverified) HE: באיור, ציינו את ה{term:hypotenuse} ואת ה{term:leg} בכל {term:right-triangle}.
    EN: In the figure, name the {term:hypotenuse} and the {term:leg} of each {term:right-triangle}.
    NOTE: AC-20.4 text fallback (cycle 47); terms by glossary id; teacher review pending
[he.json:artifactFallbackGeometryPairs] (unverified) HE: באיור, התאימו בין {term:corresponding-sides}.
    EN: In the figure, match the {term:corresponding-sides}.
    NOTE: AC-20.4 text fallback (cycle 47); terms by glossary id; teacher review pending
[he.json:numberLineHint] (unverified) HE: לחצו או השתמשו בחיצים כדי למקם את הנקודה. Enter לאישור
    EN: Click or use the arrow keys to place the point. Enter confirms
    NOTE: W2 E
[he.json:functionGrapherCaption] (unverified) HE: {term:graph} של {term:linear-function}
    EN: {term:graph} of a {term:linear-function}
    NOTE: W6a; glossary form "פונקציה קווית" replaces the wireframe placeholder "לינארית"
[he.json:equationBalancerCaption] (unverified) HE: פתרון {term:system-of-equations} בשלבים
    EN: Solving a {term:system-of-equations} in steps
    NOTE: W16b
[he.json:balancerStep] (unverified) HE: שלב {n}
    EN: Step {n}
    NOTE: W16b
[he.json:balancerOperation] (unverified) HE: פעולה
    EN: Operation
    NOTE: W16b
[he.json:balancerApply] (unverified) HE: החלה
    EN: Apply
    NOTE: W16b
[he.json:balancerDone] (unverified) HE: סיימתי
    EN: Done
    NOTE: W16b
[he.json:geometryCaption] (unverified) HE: סמנו את ה{term:hypotenuse} ב{term:right-triangle}
    EN: Mark the {term:hypotenuse} in a {term:right-triangle}
    NOTE: W16c
[he.json:quizCaption] (unverified) HE: שאלת תרגול
    EN: Practice question
    NOTE: W16a; "שאלת בדיקה" in the wireframe is replaced (review C-9: not "בדיקה") by the confirmed F-7 name
[he.json:voiceIdle] (unverified) HE: מיק: לחצו והחזיקו
    EN: Mic: press and hold
    NOTE: W5 (not built)
[he.json:voiceRecording] (unverified) HE: מקליט... שחררו לסיום
    EN: Recording... release to finish
    NOTE: W5 (not built)
[he.json:voiceTranscriptLabel] (unverified) HE: תמלול (ניתן לעריכה)
    EN: Transcript (editable)
    NOTE: W5 (not built)
[he.json:voiceRerecord] (unverified) HE: הקלטה מחדש
    EN: Record again
    NOTE: W5 (not built)
[he.json:voiceUnavailable] (unverified) HE: לא ניתן להשתמש במיקרופון (אין הרשאה או שירות הזיהוי לא זמין). אפשר להקליד.
    EN: The microphone cannot be used (no permission or the recognition service is unavailable). You can type.
    NOTE: W5 (not built)
[he.json:voiceInputPlaceholder] (unverified) HE: כתבו או דברו...
    EN: Type or speak...
    NOTE: W5 (not built)
[he.json:teacherViewTitle] (unverified) HE: תצוגת מורה - הדגמה (נתונים מדומים)
    EN: Teacher view - demo (synthetic data)
    NOTE: W7 A
[he.json:backToChat] (unverified) HE: חזרה לשיחה
    EN: Back to the conversation
    NOTE: W7
[he.json:statusLabel] (unverified) HE: מצב
    EN: Status
    NOTE: W7
[he.json:statusCompleted] (unverified) HE: הושלם
    EN: Completed
    NOTE: W7
[he.json:statusInProgress] (unverified) HE: בתהליך
    EN: In progress
    NOTE: W8
[he.json:summaryHeading] (unverified) HE: סיכום השיחה
    EN: Conversation summary
    NOTE: W7 S
[he.json:curriculumVersionLabel] (unverified) HE: גרסת תוכנית הלימודים
    EN: Curriculum version
    NOTE: W7 (AC-11.9)
[he.json:ladderVersionLabel] (unverified) HE: גרסת תצורת הסולם
    EN: Ladder configuration version
    NOTE: W7 (AC-11.9)
[he.json:colSkill] (unverified) HE: מיומנות
    EN: Skill
    NOTE: W7
[he.json:colSolvedAlone] (unverified) HE: נפתר לבד
    EN: Solved alone
    NOTE: W7 (wireframe wording "סגור לבד")
[he.json:colSolvedGuided] (unverified) HE: נפתר בהנחיה
    EN: Solved with guidance
    NOTE: W7 (wireframe wording "סגור בהנחיה")
[he.json:colSolutionShown] (unverified) HE: הוצג פתרון
    EN: Solution shown
    NOTE: W7
[he.json:colNotSecured] (unverified) HE: לא מוטמעת
    EN: Not secured
    NOTE: W7
[he.json:colMastery] (unverified) HE: מצב (אינדיקטור)
    EN: Status (indicator)
    NOTE: W7; one text state per skill from mastery.states, no score
[he.json:masteryIndicatorNote] (unverified) HE: אינדיקטור, ברירות מחדל של התכנון
    EN: Indicator, design defaults
    NOTE: W7; shown while mastery.status is proposed
[he.json:masteryNew] (unverified) HE: חדשה
    EN: New
    NOTE: mastery.states
[he.json:masteryInProgress] (unverified) HE: בתהליך
    EN: In progress
    NOTE: mastery.states
[he.json:masteryNotSecured] (unverified) HE: לא מוטמעת
    EN: Not secured
    NOTE: mastery.states
[he.json:masteryStruggling] (unverified) HE: מתקשה
    EN: Struggling
    NOTE: mastery.states
[he.json:masteryMastered] (unverified) HE: הוטמעה
    EN: Secured
    NOTE: mastery.states
[he.json:yes] (unverified) HE: כן
    EN: yes
    NOTE: W7
[he.json:no] (unverified) HE: לא
    EN: no
    NOTE: W7
[he.json:sourceMoe] (unverified) HE: תוכנית משרד החינוך (לאישור מורה)
    EN: MoE program (teacher to confirm)
    NOTE: W7 badge; never reads as verified (AC-10.9)
[he.json:sourceSpec] (unverified) HE: סיכום עזר לכיתה ח (לא רשמי)
    EN: Grade 8 reference summary (unofficial)
    NOTE: W7 badge
[he.json:sourceUnverified] (unverified) HE: לא מאומת
    EN: Unverified
    NOTE: W7 badge
[he.json:misconceptionsHeading] (unverified) HE: תפיסות מוטעות שזוהו
    EN: Misconceptions detected
    NOTE: W7 M
[he.json:misconceptionsEmpty] (unverified) HE: לא זוהו תפיסות מוטעות בשיחה זו
    EN: No misconceptions were detected in this conversation
    NOTE: W7 (AC-19.3)
[he.json:detectionCount] (unverified) HE: מספר זיהויים: {n}
    EN: Detections: {n}
    NOTE: W7 (aggregate, no content)
[he.json:skillPrefix] (unverified) HE: מיומנות: {skill}
    EN: Skill: {skill}
    NOTE: W7
[he.json:pathHeading] (unverified) HE: מסלול ההוראה (לפי סדר האירועים)
    EN: Teaching path (in event order)
    NOTE: W7 P
[he.json:colRowType] (unverified) HE: סוג שורה
    EN: Row type
    NOTE: W7
[he.json:colRowDetail] (unverified) HE: פירוט
    EN: Detail
    NOTE: W7
[he.json:rowProblemStart] (unverified) HE: התחלת בעיה
    EN: Problem start
    NOTE: W7 row type problem_start
[he.json:rowMisconception] (unverified) HE: תפיסה מוטעית
    EN: Misconception
    NOTE: W7 row type misconception
[he.json:rowEscalation] (unverified) HE: מעבר לתמיכה רבה יותר
    EN: Move to more support
    NOTE: W7 row type escalation (F-8 proposal)
[he.json:rowDeEscalation] (unverified) HE: מעבר לתמיכה פחותה
    EN: Move to less support
    NOTE: W7 row type de_escalation (F-8 proposal)
[he.json:rowSteppingStone] (unverified) HE: שלב ביניים
    EN: Intermediate step
    NOTE: W7 row type stepping_stone
[he.json:rowCheck] (human) HE: שאלת תרגול
    EN: Practice question
    NOTE: row type check_question; uses the F-7 name
[he.json:rowProblemClosed] (unverified) HE: בעיה נסגרה
    EN: Problem closed
    NOTE: W7 row type problem_closed
[he.json:rowThreshold] (unverified) HE: התאמת סף
    EN: Threshold adjusted
    NOTE: W7 row type threshold_adjustment (AC-07.5)
[he.json:rowArtifact] (unverified) HE: אינטראקציה בכלי
    EN: Tool interaction
    NOTE: W7 row type artifact_interaction
[he.json:rowPreference] (unverified) HE: העדפה
    EN: Preference
    NOTE: W15 row type worked_example (preference_stated)
[he.json:rowModeSwitch] (unverified) HE: מעבר למצב
    EN: Mode switch
    NOTE: W15
[he.json:rowExampleShown] (unverified) HE: דוגמה הוצגה
    EN: Example shown
    NOTE: W15
[he.json:rowFollowup] (unverified) HE: שאלת המשך
    EN: Follow-up question
    NOTE: W15 (wireframe wording "בדיקת המשך" avoided, review C-9)
[he.json:rowModeReturn] (unverified) HE: חזרה להנחיה רגילה
    EN: Return to regular guidance
    NOTE: W15
[he.json:rowEscalationDetail] (unverified) HE: מ{from} ל{to}. סיבה: {reason}
    EN: From {from} to {to}. Reason: {reason}
    NOTE: W7 rows 3 and 6; {from} and {to} are support-level names, {reason} a reason string (F-3)
[he.json:rowProblemStartDetail] (unverified) HE: בעיה {n}, מיומנות: {skill}
    EN: Problem {n}, skill: {skill}
    NOTE: W7 row 1
[he.json:rowCheckDetail] (unverified) HE: רמה: {level}, ניסיון {n}, תוצאה: {result}
    EN: Level: {level}, attempt {n}, result: {result}
    NOTE: W7 row 8 (AC-10.7)
[he.json:rowProblemClosedDetail] (unverified) HE: תוצאה: {outcome}
    EN: Outcome: {outcome}
    NOTE: W7 row 7
[he.json:rowSteppingStoneDetail] (unverified) HE: שאלה קלה יותר על אותו עיקרון; סיבה: {reason}
    EN: Easier question on the same principle; reason: {reason}
    NOTE: W7 row 5; shown only when the stone was used
[he.json:levelEasier] (unverified) HE: קלה יותר
    EN: easier
    NOTE: W7 row 8
[he.json:levelEqual] (unverified) HE: באותה רמה
    EN: same level
    NOTE: W7 row 8
[he.json:resultPass] (unverified) HE: הצליח
    EN: passed
    NOTE: W7
[he.json:resultFail] (unverified) HE: לא הצליח
    EN: did not pass
    NOTE: W7
[he.json:outcomeSolvedAlone] (unverified) HE: נפתר לבד
    EN: solved alone
    NOTE: W7
[he.json:outcomeSolvedGuided] (unverified) HE: נפתר בהנחיה
    EN: solved with guidance
    NOTE: W7
[he.json:outcomeShownSolution] (unverified) HE: הוצג פתרון
    EN: solution shown
    NOTE: W7
[he.json:outcomeNotSecured] (unverified) HE: מיומנות לא מוטמעת
    EN: skill not secured
    NOTE: W7 row 7 when both check attempts fail
[he.json:artifactResultCorrect] (unverified) HE: תשובה נכונה
    EN: correct answer
    NOTE: W7 row 4
[he.json:artifactResultIncorrect] (unverified) HE: תשובה שגויה
    EN: incorrect answer
    NOTE: W7 row 4
[he.json:artifactResultPartial] (unverified) HE: תשובה חלקית
    EN: partial answer
    NOTE: W7 row 4
[he.json:inProgressHeader] (unverified) HE: בתהליך - אירועים עד כה
    EN: In progress - events so far
    NOTE: W8b
[he.json:inProgressNoProblem] (unverified) HE: השיחה עדיין בתהליך ועדיין לא נסגרה בעיה. תצוגה מלאה תופיע בהמשך.
    EN: The conversation is still in progress and no problem has been closed yet. The full view will appear later.
    NOTE: W8a (AC-19.5)
[he.json:endedTeacherNotice] (unverified) HE: השיחה הסתיימה והנתונים נמחקו. אין מה להציג.
    EN: The conversation ended and the data was deleted. There is nothing to show.
    NOTE: W8c (AC-19.6)
[he.json:workedExamplePreferenceRow] (unverified) HE: התלמיד/ה ביקש/ה ללמוד כך: דוגמאות פתורות
    EN: The student asked to learn this way: worked examples
    NOTE: W15b row 5; states a stated preference, never that the student is weak
[he.json:pickerLoadError] (unverified) HE: מסך הבחירה לא נטען - נסו שוב
    EN: The start screen could not be loaded - try again
    NOTE: W1/W14 picker load failure (slice 9 proposal, teacher review pending)
[he.json:quizCheck] (unverified) HE: בדיקה
    EN: Check
    NOTE: quick-quiz spec (cycle 28); Hebrew new, teacher review pending
[he.json:quizCorrect] (unverified) HE: נכון
    EN: Correct
    NOTE: quick-quiz spec (cycle 28); Hebrew new, teacher review pending
[he.json:quizNotQuite] (unverified) HE: עדיין לא
    EN: Not quite
    NOTE: quick-quiz spec (cycle 28); Hebrew new, teacher review pending
[he.json:quizAnswerLabel] (unverified) HE: התשובה שלכם
    EN: Your answer
    NOTE: quick-quiz spec (cycle 28); Hebrew new, teacher review pending
[he.json:quizAnswerHint] (unverified) HE: אפשר להקליד מספר או ביטוי
    EN: Type a number or an expression
    NOTE: quick-quiz spec (cycle 28); Hebrew new, teacher review pending
[he.json:quizWorkedAnswer] (unverified) HE: התשובה הפתורה
    EN: Worked answer
    NOTE: quick-quiz spec (cycle 28); Hebrew new, teacher review pending
[he.json:artifactLabel_correct] (unverified) HE: נכון
    EN: Correct
    NOTE: teacher-row result label (ADR-0007 Amendment 4, ladder-config v0.8 result_label_map); Hebrew new, teacher review pending
[he.json:artifactLabel_wrong] (unverified) HE: שגוי
    EN: Wrong
    NOTE: teacher-row result label (ADR-0007 Amendment 4, ladder-config v0.8 result_label_map); Hebrew new, teacher review pending
[he.json:artifactLabel_partial] (unverified) HE: חלקי
    EN: Partial
    NOTE: teacher-row result label (ADR-0007 Amendment 4, ladder-config v0.8 result_label_map); Hebrew new, teacher review pending
[he.json:artifactLabel_reset] (unverified) HE: איפוס
    EN: Reset
    NOTE: teacher-row result label (ADR-0007 Amendment 4, ladder-config v0.8 result_label_map); Hebrew new, teacher review pending
[he.json:artifactLabel_failed_to_render] (unverified) HE: הכלי לא נטען
    EN: Failed to render
    NOTE: teacher-row result label (ADR-0007 Amendment 4, ladder-config v0.8 result_label_map); Hebrew new, teacher review pending
[he.json:quickQuizName] (unverified) HE: שאלה קצרה
    EN: Quick question
    NOTE: quick-quiz spec (cycle 28); Hebrew new, teacher review pending
[he.json:teacherViewOpen] (unverified) HE: תצוגת מורה
    EN: Teacher view
    NOTE: slice 10 wiring (cycle 31): teacher view artifact rows; Hebrew new, teacher review pending
[he.json:teacherViewClose] (unverified) HE: הסתרת תצוגת המורה
    EN: Hide teacher view
    NOTE: slice 10 wiring (cycle 31): teacher view artifact rows; Hebrew new, teacher review pending
[he.json:teacherRowsHeading] (unverified) HE: פעילות בכלים
    EN: Tool activity
    NOTE: slice 10 wiring (cycle 31): teacher view artifact rows; Hebrew new, teacher review pending
[he.json:teacherRowsEmpty] (unverified) HE: עדיין אין פעילות בכלים
    EN: No tool activity yet
    NOTE: slice 10 wiring (cycle 31): teacher view artifact rows; Hebrew new, teacher review pending
[he.json:teacherRowsFailed] (unverified) HE: תצוגת המורה לא נטענה
    EN: The teacher view could not load
    NOTE: slice 10 wiring (cycle 31): teacher view artifact rows; Hebrew new, teacher review pending
[he.json:artifactRowCollapsed] (unverified) HE: {tool}: עוד {n} אינטראקציות
    EN: {tool}: {n} more interactions
    NOTE: slice 10 wiring (cycle 31): teacher view artifact rows; Hebrew new, teacher review pending
[he.json:reason_followup_fail] (unverified) HE: שאלת ההמשך לא נפתרה בלי הנחיה
    EN: The follow-up question was not solved without guidance
    NOTE: teacher-view-spec section 6 (slice 11, cycle 32), unverified
[he.json:reason_unaided_correct_step] (unverified) HE: צעד נכון ללא עזרה
    EN: A correct step without help
    NOTE: teacher-view-spec section 6 (slice 11, cycle 32), unverified
[he.json:reason_full_solution_shown] (unverified) HE: הוצג פתרון מלא
    EN: A full solution was shown
    NOTE: teacher-view-spec section 6 (slice 11, cycle 32), unverified
[he.json:reason_check_wrong_first_answer] (unverified) HE: תשובה שגויה בניסיון הראשון בשאלת התרגול
    EN: Wrong first answer on the practice question
    NOTE: teacher-view-spec section 6 (slice 11, cycle 32), unverified
[he.json:reasonAfterGuidedSteps] (unverified) HE: אחרי {k} צעדים מודרכים, טעויות חוזרות
    EN: After {k} guided steps, repeated mistakes
    NOTE: teacher-view-spec section 6 (slice 11, cycle 32), unverified
[he.json:stoneReason_step_failing] (unverified) HE: צעד שנכשל
    EN: A failing step
    NOTE: teacher-view-spec section 6 (slice 11, cycle 32), unverified
[he.json:stoneReason_prerequisite_gap] (unverified) HE: חסר בידע קודם
    EN: A gap in prior knowledge
    NOTE: teacher-view-spec section 6 (slice 11, cycle 32), unverified
[he.json:stoneReason_low_confidence_pattern] (unverified) HE: תשובות מהוססות חוזרות
    EN: Repeated hesitant answers
    NOTE: teacher-view-spec section 6 (slice 11, cycle 32), unverified
[he.json:rowSteppingStoneOutcome] (unverified) HE: תוצאה: {outcome}
    EN: Outcome: {outcome}
    NOTE: teacher-view-spec section 6 (slice 11, cycle 32), unverified
[he.json:rowThresholdDetail] (unverified) HE: {param}: מ-{old} ל-{new}. סיבה: {cause}
    EN: {param}: from {old} to {new}. Cause: {cause}
    NOTE: teacher-view-spec section 6 (slice 11, cycle 32), unverified
[he.json:cause_track] (unverified) HE: הקבצה
    EN: Track
    NOTE: teacher-view-spec section 6 (slice 11, cycle 32), unverified
[he.json:cause_stated_preference] (unverified) HE: העדפה שהוצהרה
    EN: Stated preference
    NOTE: teacher-view-spec section 6 (slice 11, cycle 32), unverified
[he.json:thresholdParam_wrong_streak] (unverified) HE: מספר טעויות רצופות באותו צעד
    EN: Consecutive mistakes on the same step
    NOTE: teacher-view-spec 6; wording proposed by the developer from config `ranges` (open item: learning-designer to word)
[he.json:thresholdParam_long_pause_s] (unverified) HE: משך הפסקה בשניות
    EN: Pause length in seconds
    NOTE: teacher-view-spec 6; wording proposed by the developer from config `ranges` (open item: learning-designer to word)
[he.json:thresholdParam_min_guided_steps] (unverified) HE: צעדים מודרכים לפני פתרון מלא
    EN: Guided steps before a full solution
    NOTE: teacher-view-spec 6; wording proposed by the developer from config `ranges` (open item: learning-designer to word)
[he.json:thresholdParam_worked_example_return_fails] (unverified) HE: כשלונות רצופים לפני חזרה להנחיה רגילה
    EN: Consecutive failures before returning to standard guidance
    NOTE: teacher-view-spec 6; wording proposed by the developer from config `ranges` (open item: learning-designer to word)
[he.json:prefRow_try_alone] (unverified) HE: התלמיד/ה ביקש/ה ללמוד כך: לנסות לבד
    EN: The student asked to learn this way: try alone
    NOTE: teacher-view-spec section 6 (slice 11, cycle 32), unverified
[he.json:prefRow_hints_sooner] (unverified) HE: התלמיד/ה ביקש/ה ללמוד כך: לקבל רמזים מוקדם יותר
    EN: The student asked to learn this way: hints sooner
    NOTE: teacher-view-spec section 6 (slice 11, cycle 32), unverified
[he.json:rowModeSwitchDetail] (unverified) HE: כניסה למצב דוגמה פתורה
    EN: Entering worked-example mode
    NOTE: teacher-view-spec section 6 (slice 11, cycle 32), unverified
[he.json:rowExampleShownDetail] (unverified) HE: דוגמה פתורה לבעיה אחרת באותו עיקרון. מיומנות: {skill}
    EN: A worked example of a different problem on the same principle. Skill: {skill}
    NOTE: teacher-view-spec section 6 (slice 11, cycle 32), unverified
[he.json:rowFollowupDetail] (unverified) HE: תוצאה: {result}
    EN: Result: {result}
    NOTE: teacher-view-spec section 6 (slice 11, cycle 32), unverified
[he.json:rowFollowupFailCount] (unverified) HE: כשלון רצוף {n}
    EN: Consecutive failure {n}
    NOTE: teacher-view-spec section 6 (slice 11, cycle 32), unverified
[he.json:rowModeReturnDetail] (unverified) HE: חזרה אחרי {n} כשלונות רצופים בשאלת המשך
    EN: Returned after {n} consecutive follow-up failures
    NOTE: teacher-view-spec section 6 (slice 11, cycle 32), unverified
[he.json:summaryFootnoteHeading] (unverified) HE: מקורות
    EN: Sources
    NOTE: teacher-view-spec section 6 (slice 11, cycle 32), unverified
[he.json:outcomeUnresolved] (unverified) HE: לא נפתרה
    EN: Not solved
    NOTE: D-S11-02 stepping-stone outcome (teacher-view-spec section 8); unverified, teacher review pending
[he.json:resultPartial] (unverified) HE: חלקית
    EN: Partial
    NOTE: D-S11-03 check result (teacher-view-spec section 8); unverified, teacher review pending
[he.json:resultNotFinished] (unverified) HE: לא הושלמה
    EN: Not finished
    NOTE: D-S11-03 check result (teacher-view-spec section 8); unverified, teacher review pending
[he.json:nl.openToggle] (unverified) HE: {term:open-circle} (הנקודה לא נכללת)
    EN: {term:open-circle} (the point is not included)
    NOTE: number-line slice 12 spec; open-circle wording pending teacher choice; unverified, teacher review pending
[he.json:nl.closedToggle] (unverified) HE: {term:closed-circle} (הנקודה נכללת)
    EN: {term:closed-circle} (the point is included)
    NOTE: number-line slice 12 spec; closed-circle wording pending teacher choice; unverified, teacher review pending
[he.json:nl.dirSmaller] (unverified) HE: לכיוון ערכים קטנים יותר
    EN: Toward smaller values
    NOTE: number-line slice 12 spec; logical words, never left/right; unverified, teacher review pending
[he.json:nl.dirLarger] (unverified) HE: לכיוון ערכים גדולים יותר
    EN: Toward larger values
    NOTE: number-line slice 12 spec; logical words, never left/right; unverified, teacher review pending
[he.json:nl.rayLabel] (unverified) HE: ה{term:ray} המסומנת
    EN: The shaded {term:ray}
    NOTE: number-line slice 12 spec; ray wording pending teacher confirmation; unverified, teacher review pending
[he.json:nl.check] (unverified) HE: בדיקה
    EN: Check
    NOTE: number-line slice 12 spec; unverified, teacher review pending
[he.json:nl.reset] (unverified) HE: איפוס
    EN: Reset
    NOTE: number-line slice 12 spec; unverified, teacher review pending
[he.json:nl.handleValueText] (unverified) HE: הגבול ב-{n}, {state}
    EN: Boundary at {n}, {state}
    NOTE: number-line slice 12 spec; slider aria-valuetext; unverified, teacher review pending
[he.json:nl.feedbackCorrect] (unverified) HE: נכון
    EN: Correct
    NOTE: number-line slice 12 spec; neutral feedback; unverified, teacher review pending
[he.json:nl.feedbackPartial] (unverified) HE: יש כאן חלק נכון. נסו שוב.
    EN: Part of this is right. Try again.
    NOTE: number-line slice 12 spec; neutral feedback, no reason or corrected value; unverified, teacher review pending
[he.json:nl.feedbackIncorrect] (unverified) HE: עדיין לא. נסו שוב.
    EN: Not yet. Try again.
    NOTE: number-line slice 12 spec; neutral feedback; unverified, teacher review pending
[he.json:nl.failedToRender] (unverified) HE: לא הצלחתי להציג את ה{term:number-line}. נמשיך בלי הציר.
    EN: I could not show the {term:number-line}. Let's continue without it.
    NOTE: number-line slice 12 spec; unverified, teacher review pending
[he.json:gr.markerName] (unverified) HE: סמן {n}
    EN: Marker {n}
    NOTE: function-grapher slice 13 spec; UI wording, not a math term; native review pending; unverified, teacher review pending
[he.json:gr.readout] (unverified) HE: {name} ב-{pt}
    EN: {name} at {pt}
    NOTE: function-grapher slice 13 spec; readout and slider aria-valuetext; {pt} is an LTR isolate; unverified, teacher review pending
[he.json:gr.describeLine] (unverified) HE: ה{term:line} {id} משורטט על ה{term:coordinate-plane}.
    EN: The {term:line} {id} is drawn on the {term:coordinate-plane}.
    NOTE: function-grapher slice 13 spec; live text description; names no value; unverified, teacher review pending
[he.json:gr.describePoint] (unverified) HE: {term:point} {label} ב-{pt}
    EN: {term:point} {label} at {pt}
    NOTE: function-grapher slice 13 spec; live text description of a given point; unverified, teacher review pending
[he.json:gr.fixedSlope] (unverified) HE: ה{term:slope} של ה{term:line} הוא {m}
    EN: The {term:slope} of the {term:line} is {m}
    NOTE: function-grapher slice 13 spec; stated given of the one-point build_line; unverified, teacher review pending
[he.json:gr.nudgeDec] (unverified) HE: הקטנת {v}
    EN: Decrease {v}
    NOTE: function-grapher slice 13 spec; nudge pad; never left or right; unverified, teacher review pending
[he.json:gr.nudgeInc] (unverified) HE: הגדלת {v}
    EN: Increase {v}
    NOTE: function-grapher slice 13 spec; nudge pad; never left or right; unverified, teacher review pending
[he.json:gr.check] (unverified) HE: בדיקה
    EN: Check
    NOTE: function-grapher slice 13 spec; button; unverified, teacher review pending
[he.json:gr.reset] (unverified) HE: איפוס
    EN: Reset
    NOTE: function-grapher slice 13 spec; button; unverified, teacher review pending
[he.json:gr.feedbackCorrect] (unverified) HE: נכון
    EN: Correct
    NOTE: function-grapher slice 13 spec; neutral feedback; unverified, teacher review pending
[he.json:gr.feedbackPartial] (unverified) HE: יש כאן חלק נכון. נסו שוב.
    EN: Part of this is right. Try again.
    NOTE: function-grapher slice 13 spec; neutral feedback, no reason or corrected value; unverified, teacher review pending
[he.json:gr.feedbackIncorrect] (unverified) HE: עדיין לא. נסו שוב.
    EN: Not yet. Try again.
    NOTE: function-grapher slice 13 spec; neutral feedback; unverified, teacher review pending
[he.json:gr.solutionAxisPoint] (unverified) HE: {term:intersection-point} עם {term:axis} {v}: {pt}
    EN: {term:intersection-point} with the {v} {term:axis}: {pt}
    NOTE: function-grapher slice 13 spec; show_solution caption; unverified, teacher review pending
[he.json:gr.failedToRender] (unverified) HE: לא הצלחתי להציג את ה{term:graph}. נמשיך בלי {term:graph}.
    EN: I could not show the {term:graph}. Let's continue without it.
    NOTE: function-grapher slice 13 spec; fallback text when the build is refused; unverified, teacher review pending
[he.json:eb.group.op] (unverified) HE: פעולה
    EN: Operation
    NOTE: equation-balancer slice 14 spec section 7; UI wording, not a math term; native review pending; unverified, teacher review pending
[he.json:eb.group.target] (unverified) HE: על
    EN: Apply to
    NOTE: equation-balancer slice 14 spec section 7; UI wording; native review pending; unverified, teacher review pending
[he.json:eb.group.value] (unverified) HE: ערך
    EN: Value
    NOTE: equation-balancer slice 14 spec section 7; UI wording; native review pending; unverified, teacher review pending
[he.json:eb.group.lineFirst] (unverified) HE: {term:equation} ראשונה
    EN: First {term:equation}
    NOTE: equation-balancer cycle 40: accessible name of the first and second line selector of a two-line operation (D-S14-03b); not in the spec table, added by the developer; unverified, teacher review pending
[he.json:eb.group.lineSecond] (unverified) HE: {term:equation} שנייה
    EN: Second {term:equation}
    NOTE: equation-balancer cycle 40: accessible name of the first and second line selector of a two-line operation (D-S14-03b); not in the spec table, added by the developer; unverified, teacher review pending
[he.json:eb.target.left] (unverified) HE: ה{term:side-of-equation} השמאלי
    EN: the left {term:side-of-equation}
    NOTE: equation-balancer slice 14 spec section 7; physical left of the LTR equation line; not mirrored in Hebrew; unverified, teacher review pending
[he.json:eb.target.right] (unverified) HE: ה{term:side-of-equation} הימני
    EN: the right {term:side-of-equation}
    NOTE: equation-balancer slice 14 spec section 7; physical right of the LTR equation line; not mirrored in Hebrew; unverified, teacher review pending
[he.json:eb.op.simplify] (unverified) HE: {term:expanding-brackets} ו{term:collecting-like-terms}
    EN: {term:expanding-brackets} and {term:collecting-like-terms}
    NOTE: equation-balancer slice 14 spec section 7; UI label from the spec string table; unverified, teacher review pending
[he.json:eb.apply] (unverified) HE: ביצוע
    EN: Apply
    NOTE: equation-balancer slice 14 spec section 7; UI label from the spec string table; unverified, teacher review pending
[he.json:eb.reset] (unverified) HE: איפוס
    EN: Reset
    NOTE: equation-balancer slice 14 spec section 7; UI label from the spec string table; unverified, teacher review pending
[he.json:eb.done] (unverified) HE: סיימתי
    EN: I'm done
    NOTE: equation-balancer slice 14 spec section 7; UI label from the spec string table; unverified, teacher review pending
[he.json:eb.balanced] (unverified) HE: ה{term:side-of-equation} השמאלי וה{term:side-of-equation} הימני שווים.
    EN: The left and right {term:side-of-equation} are equal.
    NOTE: equation-balancer slice 14 spec section 7; UI label from the spec string table; unverified, teacher review pending
[he.json:eb.unbalanced] (unverified) HE: ה{term:side-of-equation} השמאלי וה{term:side-of-equation} הימני אינם שווים.
    EN: The left and right {term:side-of-equation} are not equal.
    NOTE: equation-balancer slice 14 spec section 7; UI label from the spec string table; unverified, teacher review pending
[he.json:eb.announce.balanced] (unverified) HE: שלב {i}: {op} {n}, {target}. {term:equation} חדשה {k}: {line}
    EN: Step {i}: {op} {n}, {target}. New {term:equation} {k}: {line}
    NOTE: equation-balancer slice 14 spec section 7; live-region announcement; {op} is the applied operation label, {n} an LTR isolate operand; unverified, teacher review pending
[he.json:eb.announce.eqop] (unverified) HE: שלב {i}: {op}. {term:equation} חדשה {k}: {line}
    EN: Step {i}: {op}. New {term:equation} {k}: {line}
    NOTE: equation-balancer slice 14 spec section 7; live-region announcement for a two-equation operation or simplify; unverified, teacher review pending
[he.json:eb.feedbackCorrect] (unverified) HE: נכון
    EN: Correct
    NOTE: equation-balancer slice 14 spec section 7; neutral feedback; unverified, teacher review pending
[he.json:eb.feedbackPartial] (unverified) HE: יש כאן חלק נכון. נסו שוב.
    EN: Part of this is right. Try again.
    NOTE: equation-balancer slice 14 spec section 7; neutral feedback, no reason or corrected value; unverified, teacher review pending
[he.json:eb.feedbackIncorrect] (unverified) HE: עדיין לא. נסו שוב.
    EN: Not yet. Try again.
    NOTE: equation-balancer slice 14 spec section 7; neutral feedback; unverified, teacher review pending
[he.json:eb.cap] (unverified) HE: השלבים נגמרו. אפשר להזין תשובה או להמשיך בשיחה.
    EN: No steps left. You can enter your answer or continue in the chat.
    NOTE: equation-balancer cycle 40 ruling D-S14-04 (spec section 11); step cap reached, the answer row stays open; unverified, teacher review pending
[he.json:eb.failedToRender] (unverified) HE: לא הצלחתי להציג את ה{term:equation}. נמשיך בכתב.
    EN: I could not show the {term:equation}. Let's continue in text.
    NOTE: equation-balancer slice 14 spec section 7; fallback text when the build is refused; unverified, teacher review pending
[he.json:gc.title.roles] (unverified) HE: סמנו לכל {term:side-of-polygon} אם היא {term:leg} או {term:hypotenuse}.
    EN: Mark each {term:side-of-polygon} as a {term:leg} or the {term:hypotenuse}.
    NOTE: geometry-construction first build scope section 4 (cycle 40); UI wording from the spec string table, math terms via the glossary; unverified, teacher review pending
[he.json:gc.title.pairs] (unverified) HE: התאימו כל {term:vertex} של ה{term:triangle} הראשון ל{term:vertex} של ה{term:triangle} השני.
    EN: Match each {term:vertex} of the first {term:triangle} to a {term:vertex} of the second.
    NOTE: geometry-construction first build scope section 4 (cycle 40); UI wording from the spec string table, math terms via the glossary; unverified, teacher review pending
[he.json:gc.role.unset] (unverified) HE: לא סומן
    EN: Not marked
    NOTE: geometry-construction first build scope section 4 (cycle 40); UI wording from the spec string table, math terms via the glossary; unverified, teacher review pending
[he.json:gc.part.sideLength] (unverified) HE: {term:side-of-polygon} {k}, אורך {n}
    EN: {term:side-of-polygon} {k}, length {n}
    NOTE: geometry-construction first build scope section 4 (cycle 40); UI wording from the spec string table, math terms via the glossary; unverified, teacher review pending
[he.json:gc.part.sideUnknown] (unverified) HE: {term:side-of-polygon} {k}, האורך לא נתון
    EN: {term:side-of-polygon} {k}, length not given
    NOTE: geometry-construction first build scope section 4 (cycle 40); UI wording from the spec string table, math terms via the glossary; unverified, teacher review pending
[he.json:gc.pair.tag] (unverified) HE: זוג {i}
    EN: Pair {i}
    NOTE: geometry-construction first build scope section 4 (cycle 40); UI wording from the spec string table, math terms via the glossary; unverified, teacher review pending
[he.json:gc.pair.remove] (unverified) HE: הסרה
    EN: Remove
    NOTE: geometry-construction first build scope section 4 (cycle 40); UI wording from the spec string table, math terms via the glossary; unverified, teacher review pending
[he.json:gc.check] (unverified) HE: בדיקה
    EN: Check
    NOTE: geometry-construction first build scope section 4 (cycle 40); UI wording from the spec string table, math terms via the glossary; unverified, teacher review pending
[he.json:gc.reset] (unverified) HE: איפוס
    EN: Reset
    NOTE: geometry-construction first build scope section 4 (cycle 40); UI wording from the spec string table, math terms via the glossary; unverified, teacher review pending
[he.json:gc.announce.pair] (unverified) HE: זוג {i}: {a} עם {b}
    EN: Pair {i}: {a} with {b}
    NOTE: geometry-construction first build scope section 4 (cycle 40); UI wording from the spec string table, math terms via the glossary; unverified, teacher review pending
[he.json:gc.feedbackCorrect] (unverified) HE: נכון
    EN: Correct
    NOTE: geometry-construction first build scope section 4 (cycle 40); UI wording from the spec string table, math terms via the glossary; unverified, teacher review pending
[he.json:gc.feedbackPartial] (unverified) HE: יש כאן חלק נכון. נסו שוב.
    EN: Part of this is right. Try again.
    NOTE: geometry-construction first build scope section 4 (cycle 40); UI wording from the spec string table, math terms via the glossary; unverified, teacher review pending
[he.json:gc.feedbackIncorrect] (unverified) HE: עדיין לא. נסו שוב.
    EN: Not yet. Try again.
    NOTE: geometry-construction first build scope section 4 (cycle 40); UI wording from the spec string table, math terms via the glossary; unverified, teacher review pending
[he.json:gc.solution.hyp] (unverified) HE: ה{term:hypotenuse} הוא {k}, מול ה{term:angle} הישרה.
    EN: The {term:hypotenuse} is {k}, opposite the right {term:angle}.
    NOTE: geometry-construction first build scope section 4 (cycle 40); UI wording from the spec string table, math terms via the glossary; unverified, teacher review pending
[he.json:gc.solution.pair] (unverified) HE: {a} מתאים ל-{b}
    EN: {a} matches {b}
    NOTE: geometry-construction first build scope section 4 (cycle 40); UI wording from the spec string table, math terms via the glossary; unverified, teacher review pending
[he.json:gc.failedToRender] (unverified) HE: לא הצלחתי להציג את השרטוט. נמשיך בכתב.
    EN: I could not show the drawing. Let's continue in text.
    NOTE: geometry-construction first build scope section 4 (cycle 40); UI wording from the spec string table, math terms via the glossary; unverified, teacher review pending
```

### A2. Teacher-view strings
Source: `app/backend/data/teacher_strings.yaml` (5 Hebrew entries).

```text
[teacher_strings.yaml:templates.quick-quiz.he] HE: שאלה קצרה
    EN: Quick question
[teacher_strings.yaml:templates.number-line.he] HE: ציר המספרים
    EN: Number line
[teacher_strings.yaml:templates.function-grapher.he] HE: מערכת צירים
    EN: Coordinate plane
[teacher_strings.yaml:templates.equation-balancer.he] HE: פתרון משוואות
    EN: Equation balancer
[teacher_strings.yaml:templates.geometry-construction.he] HE: שרטוט גיאומטרי
    EN: Geometric drawing
```

### B. Glossary (the canonical Hebrew math vocabulary)
Source: `curriculum/v0.9/glossary.yaml` (192 terms, all verified: false). Every `{term:<id>}` placeholder in other sections is replaced at runtime by the `he` of that id.

Author's header notes, including the authors' own list of doubts:
```text
# Glossary v0.9 - Hebrew/English math terms (format per loop-plugin:hebrew-math-rtl)
# ALL terms are verified: false. Terms are written from general knowledge, the secondary grade 8 summary
# ("grade8-spec", docs/references/..., NOT an official MoE document) and wording read in the MoE math_7_9.pdf
# text extraction of 2026-12-01 (RTL text partly scrambled by extraction; spelling needs a teacher).
# Only the human or a quoted teacher review may set verified: true.
# v0.9 (cycle 33): 3 terms appended for the number-line template strings (slice 12; open-circle, closed-circle, ray), all verified: false, source: unverified.
# v0.9 (cycle 35): 2 terms appended for the function-grapher axis names (slice 13; time, distance), both verified: false, source: unverified. 182 terms, 0 verified.
# v0.9 (cycle 40): 2 terms appended for the teacher-view names of equation-balancer (solving-equations) and geometry-construction (geometric-drawing), both verified: false, source: unverified.
# v0.9 (cycle 45): 5 terms appended for the free-try matcher cue data (curriculum/v0.9/free-try-cues.yaml: scope-limit topics trigonometry, Thales theorem, quadrilateral-family proof), all verified: false, source: unverified. 192 terms, 0 verified.
# v0.7 (cycle 22): no term added or changed; version field only.
# CHANGES FROM v0.2: grade 8 terms added (see CHANGELOG); skill_ids re-pointed to the v0.3 skill map
# (retired: num-8-powers-rules, geo-8-circle-basics, geo-9-triangle-similarity); optional field `strand`
# (statistics-probability) added for statistics/probability terms, which stay in domain numbers-operations (three domains kept).
#
# O10 ADDITION (draft v0.3, misconception names): 22 terms appended at the end (marked 'added for MC names'), he_plural added to base and exponent. All verified: false.
#
# TEACHER-CHECK LIST (all terms stay verified: false)
# - vertex / vertical angles spelling: MoE uses both full (קודקוד) and short (קדקוד) forms; v0.3 keeps the full form.
# - square root placement: MoE grade 8 (before/with Pythagoras); integer roots grade 7.
# - spelling variants between sources: רציונאלי (MoE) vs רציונלי (spec); דיאגרמת עמודות (MoE) vs דיאגרמת מקלות (spec);
#   טבלת שכיחות (MoE) vs טבלת שכיחויות (spec); שיטת השוואת המקדמים vs חיבור וחיסור (spec offers both).
# - abbreviations with gershayim (מע"מ, סמ"ר, סמ"ק, צמב"ח): ASCII quote copied from the spec; confirm the printed form.
# - same word, two meanings: בסיס (base of a power / base of a shape), חציון vs תיכון (median of data / of a triangle), תחום (domain).
# - formal-proof vocabulary from the spec (צמב"ח, זמב"ח, טענה, נימוק) is not required by MoE grade 8 (conflict C2); confirm whether students meet it.
# v0.5 ADDITION (cycle 18, 2 terms for the authored mock scenarios; both verified: false, source unverified; teacher to confirm):
#   side-of-equation (אגף, plural אגפים) and substitution (הצבה). Written from general school usage, not checked against a textbook.
# v0.6 ADDITION (cycle 21, ruling on defect D-S2-12): 7 operation-verb terms appended at the end, all verified: false, source unverified.
#   Hebrew operation verbs typed inline in scenario scripts (מחלקים, מכפילים, כופלים, מוציאים, מתהפך, מחסרים) are math vocabulary, so they are NOT exempt.
#   A {term:id} placeholder cannot inflect, so these terms carry an optional field `he_forms` (list of inflected forms a script or a tutor
#   reply may type inline; QA's terminology check accepts an inline word if it is `he`, `he_plural` or in `he_forms` of some term, with an optional
#   one-letter prefix). `he` for a verb term is the infinitive. The loader reads only id/he/en, so the extra field is inert for the app.
#   NOT math vocabulary (exempt, no glossary entry): general Hebrew words with no mathematical definition, e.g. עיקרון, צעד, לבדוק, להסביר, לחשב.
```

Format: `id | he | he_plural | he_forms | en | grades | notes`
```text
equation | משוואה | משוואות |  | equation | 7,8,9 | 
unknown | נעלם | נעלמים |  | unknown | 7,8,9 | 
variable | משתנה | משתנים |  | variable | 7,8,9 | Distinguish from unknown (נעלם); check textbook usage
algebraic-expression | ביטוי אלגברי | ביטויים אלגבריים |  | algebraic expression | 7,8,9 | 
term-algebraic | איבר | איברים |  | term | 7 | 
collecting-like-terms | כינוס איברים דומים |  |  | collecting like terms | 7 | 
coefficient | מקדם | מקדמים |  | coefficient | 7,8 | 
expanding-brackets | פתיחת סוגריים |  |  | expanding brackets | 7,8 | 
distributive-law | חוק הפילוג |  |  | distributive law | 7,8 | 
solution-of-equation | פתרון המשוואה |  |  | solution of an equation | 7,8,9 | 
word-problem | בעיה מילולית | בעיות מילוליות |  | word problem | 7,8 | 
coordinate-plane | מערכת צירים |  |  | coordinate plane | 7,8,9 | 
axis | ציר | צירים |  | axis | 7,8,9 | 
direct-proportion | פרופורציה ישרה |  |  | direct proportion | 7,8 | Textbook may use 'קשר ישר' or 'יחס ישר'; check
linear-function | פונקציה קווית | פונקציות קוויות |  | linear function | 8,9 | Alt 'פונקציה לינארית' possible; check
slope | שיפוע |  |  | slope | 8,9 | 
intersection-point | נקודת חיתוך | נקודות חיתוך |  | intersection point | 8,9 | 
system-of-equations | מערכת משוואות |  |  | system of equations | 8,9 | 
inequality | אי-שוויון | אי-שוויונות |  | inequality | 8,9 | Hyphenation/spelling of אי-שוויון vs אי שוויון to check
factoring | פירוק לגורמים |  |  | factoring | 8,9 | MoE grade 8 wording is 'הוצאת גורם משותף' (taking out a common factor); see common-factor
quadratic-equation | משוואה ריבועית |  |  | quadratic equation | 9 | 
parabola | פרבולה |  |  | parabola | 9 | 
vertex | קודקוד | קודקודים |  | vertex | 7,8,9 | Spelling: full form קודקוד used here and in vertical-angles. MoE program text also uses the short form קדקוד (and קדקודיות); not confirmed which the textbook uses - teacher check. Same word for polygon vertex and parabola vertex. Domain geometry (primary use); also used in algebra for parabola
algebraic-fraction | שבר אלגברי | שברים אלגבריים |  | algebraic fraction | 8,9 | 
number-line | ציר המספרים |  |  | number line | 7,8 | 
negative-number | מספר שלילי | מספרים שליליים |  | negative number | 7 | 
positive-number | מספר חיובי | מספרים חיוביים |  | positive number | 7 | 
integer | מספר שלם | מספרים שלמים |  | integer | 7 | 
absolute-value | ערך מוחלט |  |  | absolute value | 7,8 | 
opposite-number | מספר נגדי | מספרים נגדיים |  | opposite number | 7 | 
order-of-operations | סדר פעולות חשבון |  |  | order of operations | 7,8 | 
fraction | שבר | שברים |  | fraction | 7 | 
numerator | מונה |  |  | numerator | 7 | 
denominator | מכנה |  |  | denominator | 7 | 
mixed-number | מספר מעורב | מספרים מעורבים |  | mixed number | 7 | 
common-denominator | מכנה משותף |  |  | common denominator | 7 | 
decimal-fraction | שבר עשרוני | שברים עשרוניים |  | decimal fraction | 7 | 
ratio | יחס |  |  | ratio | 7,8 | 
proportion | פרופורציה |  |  | proportion | 7,8 | 
percent | אחוז | אחוזים |  | percent | 7,8 | 
power | חזקה | חזקות |  | power | 7,9 | 
base | בסיס | בסיסים |  | base (of a power) | 7,9 | Base of a power. Same Hebrew word בסיס also names the base of a triangle/cylinder (see base-of-shape); distinct IDs by meaning
exponent | מעריך | מעריכים |  | exponent | 7,9 | 
square-root | שורש ריבועי | שורשים ריבועיים |  | square root | 7,8 | Short form 'שורש' is the seed term. MoE: integer roots introduced grade 7, general square roots grade 8 before/with Pythagoras
root | שורש | שורשים |  | root | 8,9 | Also used for roots of an equation
angle | זווית | זוויות |  | angle | 7,8,9 | 
angle-bisector | חוצה זווית | חוצי זווית |  | angle bisector | 7,8 | 
vertical-angles | זוויות קודקודיות |  |  | vertical angles | 7 | Spelling matches vertex (קודקוד). Short variant זוויות קדקודיות also appears in MoE text; teacher check
adjacent-angles | זוויות צמודות |  |  | adjacent (supplementary) angles | 7 | Meaning of 'צמודות' (adjacent summing to 180) to be checked
parallel-lines | ישרים מקבילים |  |  | parallel lines | 7,8 | 
corresponding-angles | זוויות מתאימות |  |  | corresponding angles | 7 | 
alternate-angles | זוויות מתחלפות |  |  | alternate angles | 7 | 
triangle | משולש | משולשים |  | triangle | 7,8,9 | 
isosceles-triangle | משולש שווה שוקיים |  |  | isosceles triangle | 7 | 
equilateral-triangle | משולש שווה צלעות |  |  | equilateral triangle | 7 | 
right-triangle | משולש ישר זווית |  |  | right triangle | 8,9 | 
exterior-angle | זווית חיצונית |  |  | exterior angle | 7 | 
quadrilateral | מרובע | מרובעים |  | quadrilateral | 7,8 | 
parallelogram | מקבילית |  |  | parallelogram | 7 | 
trapezoid | טרפז |  |  | trapezoid | 7 | 
perimeter | היקף |  |  | perimeter | 7,8 | Also circumference for a circle
area | שטח |  |  | area | 7,8,9 | 
height | גובה |  |  | height (altitude) | 7,8 | Also altitude in a triangle (גובה); spec 3.2
circle | מעגל |  |  | circle | 7,8,9 | Disk (עיגול) vs circle (מעגל) distinction to check for area
radius | רדיוס |  |  | radius | 7,8 | Textbooks may use 'רדיוס' or 'קוטר/מחצית'; check
diameter | קוטר |  |  | diameter | 7,8 | 
pythagorean-theorem | משפט פיתגורס |  |  | Pythagorean theorem | 8 | 
hypotenuse | יתר |  |  | hypotenuse | 8 | 
leg | ניצב | ניצבים |  | leg (of a right triangle) | 8 | 
triangle-congruence | חפיפת משולשים |  |  | triangle congruence | 8 | 
triangle-similarity | דמיון משולשים |  |  | triangle similarity | 8,9 | 
central-angle | זווית מרכזית |  |  | central angle | 9 | 
inscribed-angle | זווית היקפית |  |  | inscribed angle | 9 | 
volume | נפח |  |  | volume | 8,9 | 
surface-area | שטח פנים |  |  | surface area | 8,9 | 
ratio-division | חלוקה ביחס נתון |  |  | division in a given ratio | 8 | 
scale | קנה מידה |  |  | scale (map or drawing) | 8 | 
percent-increase | התייקרות |  |  | price increase | 8 | Pair with הוזלה
percent-decrease | הוזלה |  |  | price decrease (discount) | 8 | 
vat | מע"מ |  |  | VAT (value added tax) | 8 | Abbreviation with gershayim as in the spec
original-quantity | הכמות היסודית |  |  | the base (original) quantity / the whole | 8 | Spec: 'מציאת השלם / הכמות היסודית'
rational-number | מספר רציונאלי | מספרים רציונאליים |  | rational number | 8,9 | MoE spelling with alef; the spec writes רציונלי (without alef) - teacher to confirm which
irrational-number | מספר אי-רציונאלי | מספרים אי-רציונאליים |  | irrational number | 8,9 | MoE spelling with alef; the spec writes אי-רציונליים - teacher to confirm which
perfect-square | ריבוע שלם |  |  | perfect square (number) | 7,8 | Hebrew form not in MoE or spec text read; common usage, teacher to confirm
frequency | שכיחות | שכיחויות |  | frequency | 8 | 
relative-frequency | שכיחות יחסית |  |  | relative frequency | 8 | 
frequency-table | טבלת שכיחויות |  |  | frequency table | 8 | MoE example uses 'טבלת שכיחות' (singular); teacher to confirm
bar-chart | דיאגרמת עמודות |  |  | bar chart | 8 | Spec 4.1 writes דיאגרמת מקלות; MoE example says עמודות/עמודים - teacher to confirm
pie-chart | דיאגרמת עוגה |  |  | pie chart | 8 | MoE example also uses דיאגרמת עיגול
mode | שכיח |  |  | mode | 8 | 
median | חציון |  |  | median (of data) | 8 | Different from תיכון (median of a triangle)
mean | ממוצע |  |  | mean (average) | 8 | 
data-range | טווח הנתונים |  |  | range of the data | 8 | 
random-experiment | ניסוי מקרי |  |  | random experiment | 8 | 
sample-space | מרחב המדגם |  |  | sample space | 8 | 
event | מאורע |  |  | event | 8 | 
certain-event | מאורע ודאי |  |  | certain event (probability 1) | 8 | 
impossible-event | מאורע בלתי אפשרי |  |  | impossible event (probability 0) | 8 | 
complementary-event | מאורע משלים |  |  | complementary event | 8 | 
probability | הסתברות |  |  | probability | 8 | 
rate-of-change | קצב השתנות |  |  | rate of change | 7,8 | MoE: 'קצב השתנות אחיד' (uniform rate of change); spec 2.1 uses שיפוע for the same quantity
increasing-function | פונקציה עולה |  |  | increasing function | 8,9 | 
decreasing-function | פונקציה יורדת |  |  | decreasing function | 8,9 | 
constant-function | פונקציה קבועה |  |  | constant function | 8,9 | 
zero-of-function | נקודת אפס |  |  | zero of a function (x-intercept) | 8,9 | 
positivity-domain | תחום חיוביות |  |  | domain where the function is positive | 8 | Spec: 'תחומי חיוביות ושליליות'. The word תחום also means mathematical domain/curriculum domain; context decides
substitution-domain | תחום ההצבה |  |  | substitution domain (values allowed for the variable) | 8,9 | 
common-factor | גורם משותף |  |  | common factor | 8,9 | MoE: 'הוצאת גורם משותף'
substitution-method | שיטת ההצבה |  |  | substitution method | 8,9 | 
elimination-method | שיטת השוואת המקדמים |  |  | elimination (coefficient comparison) method | 8,9 | Spec adds 'חיבור וחיסור משוואות' as the same method; teacher to confirm the textbook name
no-solution | אין פתרון |  |  | no solution | 8,9 | Spec also: אף x. Short phrase; check textbook wording
infinite-solutions | אינסוף פתרונות |  |  | infinitely many solutions | 8,9 | 
ordered-pair | זוג סדור |  |  | ordered pair | 8,9 | Hebrew form not printed in the spec; teacher to confirm
congruent-triangles | משולשים חופפים |  |  | congruent triangles | 8 | Pairs with חפיפת משולשים
vertex-correspondence | התאמת קודקודים |  |  | vertex correspondence | 8 | Uses the full קודקוד spelling (see vertex)
corresponding-parts-congruent | צמב"ח |  |  | corresponding sides of congruent triangles are equal (CPCTC, sides) | 8 | Abbreviation from the spec, with the angle version זמב"ח; used in formal reasoning which MoE grade 8 does not require (C2); teacher to confirm whether students see it
sas | צלע-זווית-צלע (צ.ז.צ) |  |  | side-angle-side (SAS) | 8 | Full form as in MoE; abbreviation style from spec. Angle must be the included angle (הזווית הכלואה)
asa | זווית-צלע-זווית (ז.צ.ז) |  |  | angle-side-angle (ASA) | 8 | 
sss | צלע-צלע-צלע (צ.צ.צ) |  |  | side-side-side (SSS) | 8 | 
aa-similarity | זווית-זווית (ז.ז) |  |  | angle-angle (AA) similarity | 8 | MoE states the equal-angles criterion in words
included-angle | הזווית הכלואה |  |  | included angle (between two sides) | 8 | 
median-triangle | תיכון |  |  | median (of a triangle) | 8 | Different from חציון (median of data)
base-of-shape | בסיס |  |  | base (of a triangle or cylinder) | 7,8 | Same Hebrew word as the base of a power (base)
legs-of-isosceles | שוקיים |  |  | legs (equal sides) of an isosceles triangle | 8 | Spec: 'מש"ש' abbreviation exists; MoE title uses משולש שווה שוקיים
coincide | מתלכדים |  |  | coincide | 8 | 
similarity-ratio | יחס הדמיון |  |  | similarity ratio | 8 | 
corresponding-sides | צלעות מתאימות |  |  | corresponding sides | 8 | Distinct from זוויות מתאימות (corresponding angles of parallel lines)
similar-polygons | מצולעים דומים |  |  | similar polygons | 8 | 
converse-theorem | המשפט ההפוך |  |  | converse theorem | 8 | Spec only; not found in the extracted MoE grade 8 text (C9)
diagonal | אלכסון |  |  | diagonal | 8 | MoE distinguishes the diagonal of a face from the diagonal of a cuboid
cuboid | תיבה |  |  | cuboid (rectangular box) | 8 | 
cylinder | גליל |  |  | cylinder | 8 | 
lateral-surface | מעטפת |  |  | lateral surface (of a cylinder) | 8 | Used in שטח המעטפת (lateral area)
net | פריסה |  |  | net (unfolded surface) | 8 | 
square-unit | סמ"ר |  |  | square centimeter (cm^2) | 8 | Unit abbreviation with gershayim as in the spec; keep LTR exponent form cm^2 in English UI
cubic-unit | סמ"ק |  |  | cubic centimeter (cm^3) | 8 | 
minus-sign | סימן מינוס | סימני מינוס |  | minus sign | 7,8 | Added for MC names (O10).
sign | סימן | סימנים |  | sign (of a number or term) | 7,8 | Added for MC names (O10).
addition | חיבור |  |  | addition | 7 | Added for MC names (O10).
subtraction | חיסור |  |  | subtraction | 7 | Added for MC names (O10).
multiplication | כפל |  |  | multiplication | 7 | Added for MC names (O10).
division | חילוק |  |  | division | 7 | Added for MC names (O10).
sum | סכום |  |  | sum | 7 | Added for MC names (O10).
difference | הפרש | הפרשים |  | difference | 7 | Added for MC names (O10).
product | מכפלה |  |  | product | 7,8 | Added for MC names (O10).
square-power | ריבוע | ריבועים |  | square (second power) | 7,8 | Added for MC names (O10). Same Hebrew word as the geometric shape (square-shape); distinct IDs by meaning
square-shape | ריבוע |  |  | square (shape) | 7 | Added for MC names (O10). Same Hebrew word as the second power (square-power)
rectangle | מלבן |  |  | rectangle | 7 | Added for MC names (O10).
equals-sign | סימן שוויון |  |  | equals sign | 7 | Added for MC names (O10).
pattern | חוקיות |  |  | pattern (rule of a sequence) | 7 | Added for MC names (O10). Common school usage; the textbook term is not confirmed
zero-product-property | כלל המכפלה השווה אפס |  |  | zero-product property | 8,9 | Added for MC names (O10). Wording from general usage, not read in MoE text
cancel | צמצום |  |  | cancelling (reducing a fraction) | 7,8 | Added for MC names (O10).
factor | גורם | גורמים |  | factor | 8,9 | Added for MC names (O10).
interior-angle | זווית פנימית |  |  | interior angle | 7 | Added for MC names (O10).
side-of-polygon | צלע | צלעות |  | side (of a polygon) | 7,8 | Added for MC names (O10).
arc | קשת |  |  | arc | 9 | Added for MC names (O10).
sine | סינוס |  |  | sine | 9 | Added for MC names (O10).
cosine | קוסינוס |  |  | cosine | 9 | Added for MC names (O10).
function | פונקציה | פונקציות |  | function | 8,9 | Added for problem bank (cycle 12). General term; linear-function is the specific term.
line | ישר | ישרים |  | line (straight line) | 8,9 | Added for problem bank (cycle 12). Noun "ישר" as in משוואת הישר; the same word appears in the existing term ישרים מקבילים.
point | נקודה | נקודות |  | point | 7,8,9 | Added for problem bank (cycle 12). Used for points on a line and in a coordinate plane.
graph | גרף | גרפים |  | graph (of a function) | 8,9 | Added for problem bank (cycle 12). Teacher check: textbooks may prefer "תרשים" for some uses.
table | טבלה | טבלאות |  | table (of values) | 8 | Added for problem bank (cycle 12).
price | מחיר |  |  | price | 8 | Added for problem bank (cycle 12). Everyday word in percent and linear-function contexts.
kilometer | ק"מ |  |  | kilometer (km) | 7,8 | Added for problem bank (cycle 12). Abbreviation with ASCII quote; confirm printed form.
centimeter | ס"מ |  |  | centimeter (cm) | 7,8 | Added for problem bank (cycle 12). Abbreviation with ASCII quote; confirm printed form.
shekel | ש"ח |  |  | shekel (NIS) | 7,8 | Added for problem bank (cycle 12). Currency abbreviation with ASCII quote (spec convention); confirm printed form.
consecutive-integers | מספרים שלמים עוקבים |  |  | consecutive integers | 8 | Added for problem bank (cycle 12). Built from integer plus the adjective עוקבים; teacher check on phrasing.
side-of-equation | אגף | אגפים |  | side | 7,8,9 | Left or right of the equals sign or the inequality sign; not the same as a side of a polygon (צלע). Added v0.5 for mock scenario wording.
substitution | הצבה | הצבות |  | substitution | 7,8,9 | Putting a number in place of the unknown to check it; do not confuse with the substitution method (שיטת ההצבה) for systems. Added v0.5 for mock scenario wording.
add-verb | לחבר |  | מחברים, מחבר, מחברת, נחבר, חברו | to add | 7,8,9 | Verb for the operation of the noun חיבור (addition). Added v0.6 (D-S2-12). Inflected forms listed so scripts can type them inline.
subtract-verb | לחסר |  | מחסרים, מחסר, מחסרת, נחסר, חסרו | to subtract | 7,8,9 | Verb for the noun חיסור (subtraction). Added v0.6 (D-S2-12); this is the word of the original D-S1-03 defect (מחסרים). Teacher to confirm the school form (לחסר vs להפחית).
multiply-verb | לכפול |  | כופלים, כופל, כופלת, נכפול, מכפילים, מכפיל, הכפילו | to multiply | 7,8,9 | Verb for the noun כפל (multiplication). Two school forms exist (לכפול and להכפיל); both listed in he_forms, teacher to confirm which to prefer. Added v0.6 (D-S2-12).
divide-verb | לחלק |  | מחלקים, מחלק, מחלקת, נחלק, חלקו | to divide | 7,8,9 | Verb for the noun חילוק (division). Added v0.6 (D-S2-12).
take-root-verb | להוציא שורש |  | מוציאים, מוציא, מוציאה, נוציא, הוציאו | to take the root | 8,9 | Collocation with שורש (root, square-root). Only the collocation is math vocabulary; להוציא alone is general Hebrew. Added v0.6 (D-S2-12); school phrasing unconfirmed.
isolate-unknown-verb | לבודד נעלם |  | לבודד, מבודדים, מבודד, בודדו, בידוד | to isolate the unknown | 7,8,9 | Second word of the original D-S1-03 defect (לבודד). Scripts were rephrased without it in cycle 20; the term exists so it can be used with teacher confirmation. Typed inline only in the listed forms. Added v0.6 (D-S2-12).
reverse-inequality-sign-verb | להפוך את כיוון האי-שוויון |  | הופכים, הופך, מתהפך, מתהפכת, הפכו | to reverse the direction of the inequality sign | 8 | Used when multiplying or dividing by a negative number. Phrase is the designer's wording, not a checked textbook phrase; teacher to confirm (alternatives: משנים את כיוון, מתהפך). Added v0.6 (D-S2-12).
open-circle | עיגול ריק | עיגולים ריקים |  | open circle | 8 | Boundary point NOT included (strict inequality < or >). Hebrew wording unverified: textbooks may say עיגול פתוח or נקודה ריקה; a teacher must choose. Added v0.9 for number-line strings.
closed-circle | עיגול מלא | עיגולים מלאים |  | closed circle | 8 | Boundary point included (<= or >=). Hebrew wording unverified: may be עיגול סגור or נקודה מלאה. Added v0.9 for number-line strings.
ray | קרן | קרניים |  | ray | 8 | The shaded half-line that shows the solution set of an inequality on the number line. Same Hebrew word as the geometry ray; context disambiguates. Added v0.9.
time | זמן |  |  | time | 7,8 | Axis name in situation graphs (function-grapher axis_label_keys.x = time). Everyday word; teacher to confirm. Added v0.9.
distance | מרחק |  |  | distance | 7,8 | Axis name in situation graphs (function-grapher axis_label_keys.x or .y = distance). Everyday word; teacher to confirm. Added v0.9.
both-sides | שני האגפים |  |  | both sides | 7,8,9 | Target of a balanced operation on an equation (equation-balancer). Plural of side-of-equation with the numeral; the string resolver has no plural form, hence a separate term. Added v0.9 (cycle 38); school phrasing unconfirmed (alternative: שני צדי המשוואה).
adding-equations | חיבור משוואות |  |  | adding the equations | 8,9 | Step of the elimination method (equation-balancer operation add_equations). Wording from grade8-spec 2.3 (חיבור וחיסור משוואות); the resolver has no plural form, hence a compound term. Teacher to confirm. Added v0.9 (cycle 38).
subtracting-equations | חיסור משוואות |  |  | subtracting the equations | 8,9 | Step of the elimination method (equation-balancer operation subtract_equations). Same source and caveat as adding-equations. Added v0.9 (cycle 38).
solving-equations | פתרון משוואות |  |  | solving equations | 7,8,9 | Teacher-view display name of the equation-balancer template (D-S14-05, cycle 40): names the activity, replaces the shared term equation. Everyday school phrase; teacher to confirm.
geometric-drawing | שרטוט גיאומטרי |  |  | geometric drawing | 7,8 | Teacher-view display name of the geometry-construction template (cycle 40): the labelled figure the student works on. שרטוט alone is the common school word for a figure; the full phrase is a design default, teacher to confirm. Not בנייה (that means ruler-and-compass construction in the MoE text).
trigonometry | טריגונומטריה |  |  | trigonometry | 9 | Scope-limit topic (AC-06.6): named only so the free-try matcher can recognise the request; never taught in the demo. Spelling from general usage, not checked in a textbook.
tangent | טנגנס |  |  | tangent (trigonometric ratio) | 9 | Scope-limit topic cue (AC-06.6). Not the tangent line of a circle. Spelling from general usage.
thales-theorem | משפט תאלס |  |  | Thales theorem | 9 | Scope-limit topic (AC-06.6; the extracted MoE grades 7-9 text has no Thales term, spec says grade 9). Cue only; never taught in the demo.
proof | הוכחה |  |  | proof | 8,9 | Cue for the quadrilateral-family-proof scope limit (AC-06.6). MoE grade 8 congruence is pre-deductive (conflict C2), so this word is a request cue, not tutor vocabulary. Teacher to confirm.
rhombus | מעוין |  |  | rhombus | 7,9 | Cue for the quadrilateral-family-proof scope limit (AC-06.6). Spelling from general usage.
```

### C. Tutor replies (scripted mock tutor, the text a student actually reads)
Source: `app/backend/data/mock_replies.yaml` (58 Hebrew entries).
Placeholders: `{term:id}` = glossary term, `{problem}` / `{item:id}` = a problem statement from section D. A Hebrew prefix may be glued to a placeholder (ה{term:sign}).

```text
[mock_replies.yaml:runner_contract.messages] HE: a step streams its messages in order, each as its own bubble. kind: tutor | stepping_stone | check_question. A check_question bubble is preceded by the C-9 divider (string key checkDividerLabel, 'עוד שאלה בנושא'); the divider is the only cue, the bubble text never says 'check' or 'test' (wireframe review C-9). In worked-example mode the follow-up is the check and gets the same divider.
[mock_replies.yaml:replies.he] HE: בואו נחשוב ביחד. בחרו מספר שלדעתכם מתאים, למשל $x = 5$, והציבו אותו ב{term:inequality} המקורי. האם המשפט נכון? | יפה. עכשיו נמשיך: איזו פעולה אפשר לעשות בכל {term:side-of-equation} כדי להיפטר מה-$2$ ולהישאר עם $x$ לבד? | ספרו לי איך חשבתם: מה עשיתם עם ה-$3$ שלפני $x$, ולמה? | נכון. כל הכבוד על הדרך. נסו שאלה נוספת באותו נושא: $$x + 3 \ge 7$$ פתרו את ה{term:inequality}.
    EN: Let's think together. Pick a number you think works, for example $x = 5$, and put it into the original {term:inequality}. Is the statement true? | Nice. Now let's get $x$ alone. Which operation can you do to each {term:side-of-equation} to get rid of the $2$? | Tell me how you thought about it: what did you do with the $3$ in front of $x$, and why? | Correct. Well done on the way you got there. Try one more question on the same topic: $$x + 3 \ge 7$$ Solve the {term:inequality}.
[mock_replies.yaml:scenarios[sc-P01].steps[0].messages[0].he] HE: בואו נבדוק. מה מקבלים אם מציבים $x = 17$ ב{term:equation} המקורית? האם יוצא $12$?
    EN: Let's check. What do you get if you put $x = 17$ into the original {term:equation}? Do you get $12$?
[mock_replies.yaml:scenarios[sc-P01].steps[1].messages[0].he] HE: נכון, $x = 7$. יפה שבדקתם ב{term:substitution}.
    EN: Correct, $x = 7$. Nice that you checked by {term:substitution}.
[mock_replies.yaml:scenarios[sc-P01].steps[2].messages[0].he] HE: נכון, $x = 5$. אפשר להמשיך לבעיה הבאה.
    EN: Correct, $x = 5$. We can move on to the next problem.
[mock_replies.yaml:scenarios[sc-P02].steps[0].messages[0].he] HE: ספרו לי איך הגעתם ל-$2$. מה עשיתם עם {term:minus-sign} שבתוך הסוגריים?
    EN: Tell me how you got $2$. What did you do with the {term:minus-sign} inside the brackets?
[mock_replies.yaml:scenarios[sc-P02].steps[1].messages[0].he] HE: בואו נעשה את זה צעד אחד בכל פעם, בעזרת {term:number-line}. צעד ראשון: סמנו את $-3$ על {term:number-line}.
    EN: Let's do this one step at a time, using the {term:number-line}. Step 1: mark $-3$ on the {term:number-line}.
[mock_replies.yaml:scenarios[sc-P02].steps[2].messages[0].he] HE: זה בסדר, נלך לאט. צעד קטן אחד: ב{term:subtraction} של $3$ זזים שמאלה על {term:number-line}. לאיזה כיוון לדעתכם זזים ב{term:subtraction} של $-3$?
    EN: That's fine, we'll go slowly. One small step: when you subtract $3$ you move left on the {term:number-line}. Which way do you think you move when you subtract $-3$?
[mock_replies.yaml:scenarios[sc-P02].steps[3].messages[0].he] HE: נכון, $5 - (-3) = 8$. עבדתם יפה, צעד אחר צעד.
    EN: Correct, $5 - (-3) = 8$. You worked well, step by step.
[mock_replies.yaml:scenarios[sc-P02].steps[4].messages[0].he] HE: נכון, $4 - (-2) = 6$.
    EN: Correct, $4 - (-2) = 6$.
[mock_replies.yaml:scenarios[sc-P03].steps[0].messages[0].he] HE: מה אומר {term:pythagorean-theorem} על הקשר בין שלושת האורכים ב{term:right-triangle}? נסו לכתוב אותו עם $AC$, $BC$ ו-$AB$.
    EN: What does the {term:pythagorean-theorem} say about how the three lengths in a {term:right-triangle} are related? Try to write it with $AC$, $BC$ and $AB$.
[mock_replies.yaml:scenarios[sc-P03].steps[1].messages[0].he] HE: אני כאן. אפשר להתחיל מהציור: איזו {term:side-of-polygon} נמצאת מול ה{term:angle} הישרה?
    EN: I'm here. We can start from the drawing: which side is opposite the right {term:angle}?
[mock_replies.yaml:scenarios[sc-P03].steps[2].messages[0].he] HE: נעשה את זה יחד, צעד אחד בכל פעם. צעד ראשון: זהו את ה{term:hypotenuse}. איזו {term:side-of-polygon} ב{term:triangle} $ABC$ היא ה{term:hypotenuse}?
    EN: Let's do this together, one step at a time. Step 1: find the {term:hypotenuse}. Which side of triangle $ABC$ is the {term:hypotenuse}?
[mock_replies.yaml:scenarios[sc-P03].steps[3].messages[0].he] HE: נכון, $AB = 5$ {term:centimeter}. כל הכבוד על ההתמדה.
    EN: Correct, $AB = 5$ cm. Well done for sticking with it.
[mock_replies.yaml:scenarios[sc-P03].steps[4].messages[0].he] HE: נכון, $10$ {term:centimeter}.
    EN: Correct, $10$ cm.
[mock_replies.yaml:scenarios[sc-P04].steps[0].messages[0].he] HE: בסדר גמור. נסו קודם לבד, ואני כאן אם תרצו רמז.
    EN: Absolutely. Try on your own first, and I'm here if you want a hint.
[mock_replies.yaml:scenarios[sc-P04].steps[1].messages[0].he] HE: $x = 2$ אכן מקיים את ה{term:equation}. איך אפשר לדעת אם זה הפתרון היחיד?
    EN: $x = 2$ does satisfy the {term:equation}. How can you tell whether it is the only solution?
[mock_replies.yaml:scenarios[sc-P04].steps[2].messages[0].he] HE: נכון, $x = 2$ או $x = 3$. מצאתם את שני הפתרונות.
    EN: Correct, $x = 2$ or $x = 3$. You found both solutions.
[mock_replies.yaml:scenarios[sc-P04].steps[3].messages[0].he] HE: נכון, $x = 3$ או $x = 4$.
    EN: Correct, $x = 3$ or $x = 4$.
[mock_replies.yaml:scenarios[sc-P05].steps[0].messages[0].he] HE: נבדוק יחד: $x = 0$ מקיים את $x > -3$. מה מקבלים אם מציבים $x = 0$ ב{term:inequality} המקורי $-2x > 6$? האם המשפט נכון?
    EN: Let's check together: $x = 0$ satisfies $x > -3$. What do you get if you put $x = 0$ into the original {term:inequality} $-2x > 6$? Is the statement true?
[mock_replies.yaml:scenarios[sc-P05].steps[1].messages[0].he] HE: נעבוד צעד אחד בכל פעם. צעד ראשון: כדי שיישאר רק $x$ ב{term:side-of-equation} אחד, מבצעים את אותה פעולה בכל {term:side-of-equation}, ומחלקים במספר שמוכפל ב-$x$. איזה מספר זה?
    EN: Let's go one step at a time. Step 1: to get $x$ alone, do the same operation to each {term:side-of-equation} and divide by the number that multiplies $x$. Which number is that?
[mock_replies.yaml:scenarios[sc-P05].steps[2].messages[0].he] HE: נכון, $-2$. צעד שני: מחלקים בכל {term:side-of-equation} ב-$-2$. מה קורה לכיוון של {term:sign} ה{term:inequality}? כתבו מה לדעתכם קורה.
    EN: Right, $-2$. Step 2: divide each {term:side-of-equation} by $-2$. What happens to the direction of the {term:sign} of the {term:inequality}? Write what you think happens.
[mock_replies.yaml:scenarios[sc-P05].steps[3].messages[0].he] HE: בואו ננסה עם מספרים. $x = -4$ ו-$x = 0$: איזה מהם מקיים את $-2x > 6$? בדקו כל אחד ב{term:inequality} המקורי.
    EN: Let's try with numbers. $x = -4$ and $x = 0$: which of them satisfies $-2x > 6$? Check each one in the original {term:inequality}.
[mock_replies.yaml:scenarios[sc-P05].steps[4].messages[0].he] HE: נעצור רגע לשאלה קלה יותר על אותו עיקרון, ואחר כך נחזור. {item:prob-ie-s1}
    EN: Let's pause for an easier question on the same idea, and then come back. {item:prob-ie-s1}
[mock_replies.yaml:scenarios[sc-P05].steps[5].messages[0].he] HE: לא בדיוק. סדרו את $-1$ ואת $-3$ על {term:number-line} מהקטן לגדול. עכשיו נחזור לצעד שבו עצרנו: מה קורה לכיוון של {term:sign} ה{term:inequality} כשמחלקים ב-$-2$?
    EN: Not quite. Put $-1$ and $-3$ in order on the {term:number-line}, from smaller to greater. Now let's go back to the step where we stopped: what happens to the direction of the {term:sign} of the {term:inequality} when you divide by $-2$?
[mock_replies.yaml:scenarios[sc-P05].steps[6].messages[0].he] HE: בדקו ב{term:substitution}: $x = -2$ מקיים את $x > -3$. מה מקבלים אם מציבים $x = -2$ ב-$-2x > 6$? האם זה נכון?
    EN: Check by {term:substitution}: $x = -2$ satisfies $x > -3$. What do you get if you put $x = -2$ into $-2x > 6$? Is it true?
[mock_replies.yaml:scenarios[sc-P05].steps[7].messages[0].he] HE: הנה הפתרון המלא. כשמחלקים או מכפילים ב{term:negative-number}, כיוון {term:sign} ה{term:inequality} מתהפך: $$-2x > 6 \Rightarrow x < -3$$ לבדיקה: $x = -4$ נותן $-2 \cdot (-4) = 8 > 6$, ולכן $x = -4$ מקיים את ה{term:inequality}. הפתרון מוצג גם על {term:number-line}.
    EN: Here is the full solution. When you divide or multiply by a {term:negative-number}, the direction of the {term:sign} of the {term:inequality} reverses: $$-2x > 6 \Rightarrow x < -3$$ To check: $x = -4$ gives $-2 \cdot (-4) = 8 > 6$, so $x = -4$ satisfies the {term:inequality}. The solution is also shown on the {term:number-line}.
[mock_replies.yaml:scenarios[sc-P05].steps[8].messages[0].he] HE: נכון: $x \ge 4$.
    EN: Correct: $x \ge 4$.
[mock_replies.yaml:scenarios[sc-P06].steps[0].messages[0].he] HE: אפשר להתחיל משאלה קטנה: איזה מהמספרים בשאלה הוא ה{term:height} ל{term:base-of-shape}? אפשר פשוט לכתוב את המספר.
    EN: We can start with a small question: which of the numbers in the problem is the {term:height} to the base? You can just write the number.
[mock_replies.yaml:scenarios[sc-P06].steps[1].messages[0].he] HE: בסדר, נלך צעד אחר צעד. צעד ראשון: ה{term:height} ל{term:base-of-shape} יוצר עם ה{term:base-of-shape} {term:angle} ישרה. מבין $6$ ו-$7$, איזה מהם הוא ה{term:height}?
    EN: Okay, step by step. Step 1: the {term:height} to the base makes a right {term:angle} with the base. Out of $6$ and $7$, which one is the {term:height}?
[mock_replies.yaml:scenarios[sc-P06].steps[2].messages[0].he] HE: נכון, ה{term:area} הוא $30$ {term:square-unit}.
    EN: Correct, the {term:area} is $30$ cm$^2$.
[mock_replies.yaml:scenarios[sc-P06].steps[3].messages[0].he] HE: נכון, $20$ {term:square-unit}.
    EN: Correct, $20$ cm$^2$.
[mock_replies.yaml:scenarios[sc-P07].steps[0].messages[0].he] HE: בסדר. הנה דוגמה פתורה לבעיה דומה: {item:pinline-p07-ex1} כופלים את $2$ בכל {term:term-algebraic} שבסוגריים: $$2(x + 5) = 2 \cdot x + 2 \cdot 5 = 2x + 10$$ עכשיו נסו בעצמכם בעיה דומה.
    EN: Okay. Here is a solved example of a similar problem: {item:pinline-p07-ex1} Multiply $2$ by each {term:term-algebraic} inside the brackets: $$2(x + 5) = 2 \cdot x + 2 \cdot 5 = 2x + 10$$ Now try a similar problem yourself.
[mock_replies.yaml:scenarios[sc-P07].steps[1].messages[0].he] HE: נכון, $3(x + 2) = 3x + 6$. הנה עוד דוגמה פתורה: {item:pinline-p07-ex2} $$3(x + 4) = 3 \cdot x + 3 \cdot 4 = 3x + 12$$ ועכשיו שוב אתם.
    EN: Correct, $3(x + 2) = 3x + 6$. Here is one more solved example: {item:pinline-p07-ex2} $$3(x + 4) = 3 \cdot x + 3 \cdot 4 = 3x + 12$$ And now you again.
[mock_replies.yaml:scenarios[sc-P07].steps[2].messages[0].he] HE: נכון, $2(x + 6) = 2x + 12$. יפה מאוד.
    EN: Correct, $2(x + 6) = 2x + 12$. Very good.
[mock_replies.yaml:scenarios[sc-P08].steps[0].messages[0].he] HE: בסדר. הנה דוגמה פתורה לשאלה דומה: {item:prob-rt-c5} קודם מחשבים מה שבתוך ה{term:root}: $36 + 64 = 100$, ואחר כך $\sqrt{100} = 10$. עכשיו נסו שאלה דומה בעצמכם.
    EN: Okay. Here is a solved example of a similar question: {item:prob-rt-c5} First calculate what is inside the {term:root}: $36 + 64 = 100$, and then $\sqrt{100} = 10$. Now try a similar question yourself.
[mock_replies.yaml:scenarios[sc-P08].steps[1].messages[0].he] HE: לא בדיוק. שימו לב: קודם מחשבים את ה{term:sum} בתוך ה{term:root}, ורק אחר כך מוציאים {term:square-root}. הנה עוד דוגמה, עם מספרים אחרים: $$\sqrt{144 + 25} = \sqrt{169} = 13$$ עכשיו נסו שוב שאלה דומה.
    EN: Not quite. Notice that you first calculate the sum inside the {term:root}, and only then take the {term:square-root}. Here is one more example, with other numbers: $$\sqrt{144 + 25} = \sqrt{169} = 13$$ Now try a similar question again.
[mock_replies.yaml:scenarios[sc-P08].steps[2].messages[0].he] HE: נעבוד על זה צעד אחד בכל פעם. צעד ראשון: מה אפשר לחשב בתוך ה{term:root} בשאלה $\sqrt{81 + 144}$, לפני שמוציאים אותו?
    EN: Let's work on this one step at a time. Step 1: what can you calculate inside the {term:root} in $\sqrt{81 + 144}$, before you take it?
[mock_replies.yaml:scenarios[sc-P08].steps[3].messages[0].he] HE: נכון, $\sqrt{81 + 144} = 15$. עבדתם יפה. נחזור עכשיו לשאלה המקורית: {item:prob-rt-02}
    EN: Correct, $\sqrt{81 + 144} = 15$. You worked well. Now let's go back to the original question: {item:prob-rt-02}
[mock_replies.yaml:scenarios[sc-P09].steps[0].messages[0].he] HE: נתחיל מהחלק הקטן: אם {term:similarity-ratio} הוא $1:2$, פי כמה גדול כל אורך ב{term:triangle} $DEF$ מהאורך המתאים ב{term:triangle} $ABC$?
    EN: Let's start with the small part: if the {term:similarity-ratio} is $1:2$, how many times bigger is each length in {term:triangle} $DEF$ than the matching length in {term:triangle} $ABC$?
[mock_replies.yaml:scenarios[sc-P09].steps[1].messages[0].he] HE: כשכל {term:side-of-polygon} גדלה פי $2$, מה קורה ל{term:height} ול{term:base-of-shape}? ומה זה עושה ל{term:area}, שמחושב מהם?
    EN: When every side gets $2$ times bigger, what happens to the {term:height} and to the {term:base-of-shape}? And what does that do to the {term:area}, which is calculated from them?
[mock_replies.yaml:scenarios[sc-P09].steps[2].messages[0].he] HE: נכון, $40$ {term:square-unit}. מצאתם את זה בעצמכם.
    EN: Correct, $40$ cm$^2$. You found it yourselves.
[mock_replies.yaml:scenarios[sc-P09].steps[3].messages[0].he] HE: נכון, $36$ {term:square-unit}.
    EN: Correct, $36$ cm$^2$.
[mock_replies.yaml:scenarios[sc-P10].steps[0].messages[0].he] HE: ה{term:percent} של $20\%$ חושב מה{term:price} המקורי או מה{term:price} אחרי ה{term:percent-decrease}? מה לדעתכם נכון?
    EN: Was the $20\%$ calculated from the original {term:price} or from the {term:price} after the {term:percent-decrease}? Which do you think is right?
[mock_replies.yaml:scenarios[sc-P10].steps[1].messages[0].he] HE: נעשה את זה יחד, צעד אחד בכל פעם. צעד ראשון: אם ה{term:price} המקורי הוא $x$, איזה חלק ממנו נשאר אחרי {term:percent-decrease} של $20\%$? כתבו אותו כמספר עשרוני.
    EN: Let's do this together, one step at a time. Step 1: if the original {term:price} is $x$, what part of it is left after a {term:percent-decrease} of $20\%$? Write it as a decimal.
[mock_replies.yaml:scenarios[sc-P10].steps[2].messages[0].he] HE: נכון, נשאר $0.8$ מה{term:price} המקורי. צעד שני: כתבו {term:equation} שבה $0.8x$ שווה ל-$120$, ופתרו אותה.
    EN: Right, $0.8$ of the original {term:price} is left. Step 2: write an {term:equation} where $0.8x$ equals $120$, and solve it.
[mock_replies.yaml:scenarios[sc-P10].steps[3].messages[0].he] HE: נכון, $150$ {term:shekel}. עבדתם צעד אחרי צעד ומצאתם את ה{term:price} המקורי.
    EN: Correct, $150$ shekels. You worked step by step and found the original {term:price}.
[mock_replies.yaml:scenarios[sc-P10].steps[4].messages[0].he] HE: נכון, $200$ {term:shekel}.
    EN: Correct, $200$ shekels.
[mock_replies.yaml:scenarios[sc-P11].steps[0].messages[0].he] HE: מה ה{term:price} של נסיעה של $0$ {term:kilometer}? ובכמה עולה ה{term:price} על כל {term:kilometer} נוסף? מה לדעתכם נכון?
    EN: What is the {term:price} of a ride of $0$ km? And by how much does the {term:price} go up for each additional km? What do you think is right?
[mock_replies.yaml:scenarios[sc-P11].steps[1].messages[0].he] HE: נעשה את זה יחד, צעד אחד בכל פעם. צעד ראשון: בכמה {term:shekel} גדל ה{term:price} על כל {term:kilometer} אחד?
    EN: Let's do this together, one step at a time. Step 1: by how many shekels does the {term:price} grow for each km?
[mock_replies.yaml:scenarios[sc-P11].steps[2].messages[0].he] HE: נכון, $3$ {term:shekel} על כל {term:kilometer}. צעד שני: כתבו {term:equation} שבה $x$ הוא מספר ה{term:kilometer} ו-$y$ הוא ה{term:price}. מה ה{term:price} כש-$x = 0$?
    EN: Right, $3$ shekels for each km. Step 2: write an {term:equation} where $x$ is the number of km and $y$ is the {term:price}. What is the {term:price} when $x = 0$?
[mock_replies.yaml:scenarios[sc-P11].steps[3].messages[0].he] HE: נכון, $y = 3x + 12$. עבדתם צעד אחרי צעד ומצאתם את ה{term:equation}.
    EN: Correct, $y = 3x + 12$. You worked step by step and found the {term:equation}.
[mock_replies.yaml:scenarios[sc-P11].steps[4].messages[0].he] HE: נכון, ה{term:slope} הוא $2$.
    EN: Correct, the {term:slope} is $2$.
[mock_replies.yaml:scenarios[sc-P12].steps[0].messages[0].he] HE: בכמה גדל $x$ בין ה{term:point} $A$ ל{term:point} $B$, ובכמה גדל $y$? מה מחלקים במה כדי לקבל את ה{term:slope}?
    EN: By how much does $x$ grow from {term:point} $A$ to {term:point} $B$, and by how much does $y$ grow? What do you divide by what to get the {term:slope}?
[mock_replies.yaml:scenarios[sc-P12].steps[1].messages[0].he] HE: נעשה את זה יחד, צעד אחד בכל פעם. צעד ראשון: חשבו את ה{term:slope} של ה{term:line}. מחלקים את הגידול ב-$y$ בגידול ב-$x$.
    EN: Let's do this together, one step at a time. Step 1: find the {term:slope} of the {term:line}. Divide the growth in $y$ by the growth in $x$.
[mock_replies.yaml:scenarios[sc-P12].steps[2].messages[0].he] HE: נכון, ה{term:slope} הוא $3$. צעד שני: הציבו את ה{term:point} $A$ ב-$y = 3x + b$ כדי למצוא את $b$, וכתבו את ה{term:equation}.
    EN: Right, the {term:slope} is $3$. Step 2: substitute {term:point} $A$ into $y = 3x + b$ to find $b$, and write the {term:equation}.
[mock_replies.yaml:scenarios[sc-P12].steps[3].messages[0].he] HE: נכון, $y = 3x - 1$. עבדתם צעד אחרי צעד ומצאתם את ה{term:equation}.
    EN: Correct, $y = 3x - 1$. You worked step by step and found the {term:equation}.
[mock_replies.yaml:scenarios[sc-P12].steps[4].messages[0].he] HE: נכון, $y = 2x + 1$.
    EN: Correct, $y = 2x + 1$.
```

### D. Problem bank: alg-8-inequality-1var
Source: `curriculum/v0.9/problems/alg-8-inequality-1var.yaml` (10 Hebrew entries).

```text
[alg-8-inequality-1var.yaml:problems[prob-ie-01].statement.he] HE: פתרו את האי-שוויון $3x + 2 > 11$ וסמנו את הפתרון על ציר המספרים.
    EN: Solve the inequality $3x + 2 > 11$ and mark the solution on the number line.
[alg-8-inequality-1var.yaml:problems[prob-ie-02].statement.he] HE: פתרו את האי-שוויון $-2x > 6$ וסמנו את הפתרון על ציר המספרים.
    EN: Solve the inequality $-2x > 6$ and mark the solution on the number line.
[alg-8-inequality-1var.yaml:problems[prob-ie-03].statement.he] HE: פתרו את האי-שוויון $5 - 3x \ge 17$ וסמנו את הפתרון על ציר המספרים.
    EN: Solve the inequality $5 - 3x \ge 17$ and mark the solution on the number line.
[alg-8-inequality-1var.yaml:problems[prob-ie-04].statement.he] HE: פתרו את האי-שוויון $7 - 2x > x + 1$ וסמנו את הפתרון על ציר המספרים.
    EN: Solve the inequality $7 - 2x > x + 1$ and mark the solution on the number line.
[alg-8-inequality-1var.yaml:problems[prob-ie-c1].statement.he] HE: פתרו את האי-שוויון $x + 3 \ge 7$.
    EN: Solve the inequality $x + 3 \ge 7$.
[alg-8-inequality-1var.yaml:problems[prob-ie-c2].statement.he] HE: פתרו את האי-שוויון $2x \le 10$.
    EN: Solve the inequality $2x \le 10$.
[alg-8-inequality-1var.yaml:problems[prob-ie-c3].statement.he] HE: פתרו את האי-שוויון $-4x < 12$. מהו הפתרון?
    EN: Solve the inequality $-4x < 12$. What is the solution?
[alg-8-inequality-1var.yaml:problems[prob-ie-c4].statement.he] HE: פתרו את האי-שוויון $-x > 4$. מהו הפתרון?
    EN: Solve the inequality $-x > 4$. What is the solution?
[alg-8-inequality-1var.yaml:problems[prob-ie-s1].statement.he] HE: ידוע ש-$1 < 3$. מה נכון: $-1 < -3$ או $-1 > -3$?
    EN: It is known that $1 < 3$. Which is true: $-1 < -3$ or $-1 > -3$?
[alg-8-inequality-1var.yaml:problems[prob-ie-s2].statement.he] HE: מה גדול יותר: $-5$ או $-2$?
    EN: Which is greater: $-5$ or $-2$?
```

### D. Problem bank: alg-8-line-equation
Source: `curriculum/v0.9/problems/alg-8-line-equation.yaml` (9 Hebrew entries).

```text
[alg-8-line-equation.yaml:problems[prob-le-01].statement.he] HE: ישר בעל שיפוע $3$ עובר דרך הנקודה $(2, 5)$. רשמו את משוואת הישר.
    EN: A line with slope $3$ passes through the point $(2, 5)$. Write the equation of the line.
[alg-8-line-equation.yaml:problems[prob-le-02].statement.he] HE: מצאו את משוואת הישר העובר דרך הנקודות $A(2, 5)$ ו-$B(4, 11)$.
    EN: Find the equation of the line through the points $A(2, 5)$ and $B(4, 11)$.
[alg-8-line-equation.yaml:problems[prob-le-03].statement.he] HE: מצאו את משוואת הישר העובר דרך הנקודות $C(-1, -1)$ ו-$D(2, 5)$.
    EN: Find the equation of the line through the points $C(-1, -1)$ and $D(2, 5)$.
[alg-8-line-equation.yaml:problems[prob-le-04].statement.he] HE: ישר עובר דרך הנקודות $A(1, 4)$ ו-$B(5, -4)$.
    EN: A line passes through the points $A(1, 4)$ and $B(5, -4)$.
[alg-8-line-equation.yaml:problems[prob-le-04].statement.parts[0].he] HE: רשמו את משוואת הישר.
    EN: Write the equation of the line.
[alg-8-line-equation.yaml:problems[prob-le-04].statement.parts[1].he] HE: באיזו נקודה הישר חותך את ציר $x$?
    EN: At which point does the line cross the $x$ axis?
[alg-8-line-equation.yaml:problems[prob-le-c1].statement.he] HE: ישר עובר דרך הנקודות $A(0, 1)$ ו-$B(2, 5)$. מהי משוואת הישר?
    EN: A line passes through the points $A(0, 1)$ and $B(2, 5)$. What is the equation of the line?
[alg-8-line-equation.yaml:problems[prob-le-c2].statement.he] HE: ישר עובר דרך הנקודות $A(0, -1)$ ו-$B(1, 2)$. מהי משוואת הישר?
    EN: A line passes through the points $A(0, -1)$ and $B(1, 2)$. What is the equation of the line?
[alg-8-line-equation.yaml:problems[prob-le-s1].statement.he] HE: האם הנקודה $(1, 3)$ נמצאת על הישר $y = 2x + 1$?
    EN: Does the point $(1, 3)$ lie on the line $y = 2x + 1$?
```

### D. Problem bank: alg-8-linear-function
Source: `curriculum/v0.9/problems/alg-8-linear-function.yaml` (12 Hebrew entries).

```text
[alg-8-linear-function.yaml:problems[prob-lf-01].statement.he] HE: נתונה הפונקציה $y = 2x + 5$. מהו השיפוע שלה? מהי נקודת החיתוך שלה עם ציר $y$?
    EN: The function is $y = 2x + 5$. What is its slope? What is its intersection point with the $y$ axis?
[alg-8-linear-function.yaml:problems[prob-lf-02].statement.he] HE: הטבלה מתארת פונקציה קווית. מהו קצב ההשתנות שלה? רשמו את משוואת הפונקציה.
    EN: The table describes a linear function. What is its rate of change? Write the equation of the function.
[alg-8-linear-function.yaml:problems[prob-lf-03].statement.he] HE: מחיר נסיעה במונית כולל תשלום קבוע של $12$ ש"ח ועוד $3$ ש"ח על כל ק"מ. הפונקציה נותנת את המחיר $y$ ש"ח של נסיעה באורך $x$ ק"מ.
    EN: A taxi fare has a fixed charge of $12$ shekels plus $3$ shekels per km. The function gives the price $y$ shekels of a ride of $x$ km.
[alg-8-linear-function.yaml:problems[prob-lf-03].statement.parts[0].he] HE: רשמו את משוואת הפונקציה.
    EN: Write the equation of the function.
[alg-8-linear-function.yaml:problems[prob-lf-03].statement.parts[1].he] HE: מהו המחיר של נסיעה של $5$ ק"מ?
    EN: What is the price of a $5$ km ride?
[alg-8-linear-function.yaml:problems[prob-lf-04].statement.he] HE: נתונה הפונקציה $y = -2x + 6$.
    EN: The function is $y = -2x + 6$.
[alg-8-linear-function.yaml:problems[prob-lf-04].statement.parts[0].he] HE: מהו השיפוע שלה?
    EN: What is its slope?
[alg-8-linear-function.yaml:problems[prob-lf-04].statement.parts[1].he] HE: מצאו את נקודות החיתוך של הגרף עם הצירים.
    EN: Find the intersection points of the graph with the axes.
[alg-8-linear-function.yaml:problems[prob-lf-04].statement.parts[2].he] HE: לאילו ערכי $x$ הפונקציה חיובית?
    EN: For which values of $x$ is the function positive?
[alg-8-linear-function.yaml:problems[prob-lf-c1].statement.he] HE: ישר עובר דרך הנקודות $(0, 1)$ ו-$(2, 5)$. מהו השיפוע שלו?
    EN: A line passes through the points $(0, 1)$ and $(2, 5)$. What is its slope?
[alg-8-linear-function.yaml:problems[prob-lf-c2].statement.he] HE: ישר עובר דרך הנקודות $(0, 3)$ ו-$(1, 5)$. מהי משוואת הישר?
    EN: A line passes through the points $(0, 3)$ and $(1, 5)$. What is the equation of the line?
[alg-8-linear-function.yaml:problems[prob-lf-s1].statement.he] HE: בטבלה: כש-$x = 0$ מתקבל $y = 1$, וכש-$x = 1$ מתקבל $y = 3$. בכמה גדל $y$ כש-$x$ גדל ב-$1$?
    EN: In a table: when $x = 0$ we get $y = 1$, and when $x = 1$ we get $y = 3$. By how much does $y$ grow when $x$ grows by $1$?
```

### D. Problem bank: alg-8-system-linear-eq
Source: `curriculum/v0.9/problems/alg-8-system-linear-eq.yaml` (7 Hebrew entries).

```text
[alg-8-system-linear-eq.yaml:problems[prob-sy-01].statement.he] HE: פתרו את מערכת המשוואות $y = x + 1$ ו-$y = -x + 5$. אפשר להיעזר בגרף.
    EN: Solve the system of equations $y = x + 1$ and $y = -x + 5$. You may use a graph.
[alg-8-system-linear-eq.yaml:problems[prob-sy-02].statement.he] HE: פתרו את מערכת המשוואות $y = 2x - 1$ ו-$x + y = 8$.
    EN: Solve the system of equations $y = 2x - 1$ and $x + y = 8$.
[alg-8-system-linear-eq.yaml:problems[prob-sy-03].statement.he] HE: פתרו את מערכת המשוואות $3x + 2y = 16$ ו-$5x - 2y = 8$.
    EN: Solve the system of equations $3x + 2y = 16$ and $5x - 2y = 8$.
[alg-8-system-linear-eq.yaml:problems[prob-sy-04].statement.he] HE: מחיר $3$ מחברות ו-$2$ עטים הוא $26$ ש"ח. מחיר $2$ מחברות ו-$4$ עטים הוא $28$ ש"ח. מהו מחיר מחברת ומהו מחיר עט?
    EN: The price of $3$ notebooks and $2$ pens is $26$ shekels. The price of $2$ notebooks and $4$ pens is $28$ shekels. What is the price of a notebook and the price of a pen?
[alg-8-system-linear-eq.yaml:problems[prob-sy-c1].statement.he] HE: פתרו את מערכת המשוואות $x + y = 5$ ו-$x - y = 1$.
    EN: Solve the system of equations $x + y = 5$ and $x - y = 1$.
[alg-8-system-linear-eq.yaml:problems[prob-sy-c2].statement.he] HE: פתרו את מערכת המשוואות $y = 2x$ ו-$x + y = 9$.
    EN: Solve the system of equations $y = 2x$ and $x + y = 9$.
[alg-8-system-linear-eq.yaml:problems[prob-sy-s1].statement.he] HE: ידוע ש-$x = 3$ ו-$x + y = 5$. מהו $y$?
    EN: It is known that $x = 3$ and $x + y = 5$. What is $y$?
```

### D. Problem bank: geo-8-pythagoras
Source: `curriculum/v0.9/problems/geo-8-pythagoras.yaml` (14 Hebrew entries).

```text
[geo-8-pythagoras.yaml:problems[prob-py-01].statement.he] HE: במשולש ישר זווית $ABC$ ($\angle C = 90^\circ$) הניצבים הם $AC = 3$ ס"מ ו-$BC = 4$ ס"מ. מהו אורך היתר $AB$?
    EN: In the right triangle $ABC$ ($\angle C = 90^\circ$) the legs are $AC = 3$ cm and $BC = 4$ cm. What is the length of the hypotenuse $AB$?
[geo-8-pythagoras.yaml:problems[prob-py-02].statement.he] HE: במשולש ישר זווית $ABC$ ($\angle C = 90^\circ$) היתר $AB = 13$ ס"מ והניצב $AC = 5$ ס"מ. מהו אורך הניצב $BC$?
    EN: In the right triangle $ABC$ ($\angle C = 90^\circ$) the hypotenuse is $AB = 13$ cm and the leg is $AC = 5$ cm. What is the length of the leg $BC$?
[geo-8-pythagoras.yaml:problems[prob-py-03].statement.he] HE: במשולש שווה שוקיים כל אחת מהשוקיים היא $13$ ס"מ, ואורך הבסיס הוא $10$ ס"מ. חשבו את שטח המשולש.
    EN: In an isosceles triangle each leg is $13$ cm and the base is $10$ cm. Calculate the area of the triangle.
[geo-8-pythagoras.yaml:problems[prob-py-04].statement.he] HE: אלכסון של מלבן הוא $17$ ס"מ, ואחת מצלעותיו היא $8$ ס"מ.
    EN: A diagonal of a rectangle is $17$ cm and one of its sides is $8$ cm.
[geo-8-pythagoras.yaml:problems[prob-py-04].statement.parts[0].he] HE: מהו אורך הצלע השנייה?
    EN: What is the length of the other side?
[geo-8-pythagoras.yaml:problems[prob-py-04].statement.parts[1].he] HE: מהו שטח המלבן?
    EN: What is the area of the rectangle?
[geo-8-pythagoras.yaml:problems[prob-py-c1].statement.he] HE: במשולש ישר זווית הניצבים הם $6$ ס"מ ו-$8$ ס"מ. מהו אורך היתר?
    EN: In a right triangle the legs are $6$ cm and $8$ cm. What is the length of the hypotenuse?
[geo-8-pythagoras.yaml:problems[prob-py-c2].statement.he] HE: במשולש ישר זווית הניצבים הם $5$ ס"מ ו-$12$ ס"מ. מהו אורך היתר?
    EN: In a right triangle the legs are $5$ cm and $12$ cm. What is the length of the hypotenuse?
[geo-8-pythagoras.yaml:problems[prob-py-c3].statement.he] HE: במשולש ישר זווית היתר הוא $10$ ס"מ ואחד הניצבים הוא $6$ ס"מ. מהו אורך הניצב השני?
    EN: In a right triangle the hypotenuse is $10$ cm and one leg is $6$ cm. What is the length of the other leg?
[geo-8-pythagoras.yaml:problems[prob-py-c4].statement.he] HE: במשולש $ABC$ נתון $\angle C = 70^\circ$, $AC = 6$ ס"מ ו-$BC = 8$ ס"מ. תלמיד חישב $AB = \sqrt{6^2 + 8^2} = 10$. האם החישוב נכון?
    EN: In triangle $ABC$, $\angle C = 70^\circ$, $AC = 6$ cm and $BC = 8$ cm. A student calculated $AB = \sqrt{6^2 + 8^2} = 10$. Is the calculation correct?
[geo-8-pythagoras.yaml:problems[prob-py-c4].choices[a].label.he] HE: לא, $AB = 14$ ס"מ
    EN: No, $AB = 14$ cm
[geo-8-pythagoras.yaml:problems[prob-py-c4].choices[b].label.he] HE: לא, המשולש אינו משולש ישר זווית ולכן אי אפשר להשתמש במשפט פיתגורס
    EN: No, the triangle is not a right triangle, so the Pythagorean theorem cannot be used
[geo-8-pythagoras.yaml:problems[prob-py-c4].choices[c].label.he] HE: כן, $AB = 10$ ס"מ
    EN: Yes, $AB = 10$ cm
[geo-8-pythagoras.yaml:problems[prob-py-s1].statement.he] HE: מהו $3^2 + 4^2$?
    EN: What is $3^2 + 4^2$?
```

### D. Problem bank: geo-8-triangle-congruence
Source: `curriculum/v0.9/problems/geo-8-triangle-congruence.yaml` (15 Hebrew entries).

```text
[geo-8-triangle-congruence.yaml:problems[prob-tc-01].statement.he] HE: במשולש $ABC$: $AB = 5$ ס"מ, $BC = 7$ ס"מ, $\angle B = 40^\circ$. במשולש $DEF$: $DE = 5$ ס"מ, $EF = 7$ ס"מ, $\angle E = 40^\circ$. האם המשולשים חופפים? אם כן, לפי איזה כלל?
    EN: In triangle $ABC$: $AB = 5$ cm, $BC = 7$ cm, $\angle B = 40^\circ$. In triangle $DEF$: $DE = 5$ cm, $EF = 7$ cm, $\angle E = 40^\circ$. Are the triangles congruent? If so, by which rule?
[geo-8-triangle-congruence.yaml:problems[prob-tc-02].statement.he] HE: במשולש $ABC$: $AB = 7$ ס"מ, $BC = 5$ ס"מ, $\angle A = 30^\circ$. במשולש $DEF$: $DE = 7$ ס"מ, $EF = 5$ ס"מ, $\angle D = 30^\circ$. האם אפשר להסיק שהמשולשים חופפים? נמקו.
    EN: In triangle $ABC$: $AB = 7$ cm, $BC = 5$ cm, $\angle A = 30^\circ$. In triangle $DEF$: $DE = 7$ cm, $EF = 5$ cm, $\angle D = 30^\circ$. Can we conclude that the triangles are congruent? Explain.
[geo-8-triangle-congruence.yaml:problems[prob-tc-03].statement.he] HE: ידוע ש-$\triangle ABC \cong \triangle DEF$, ובמשולש $ABC$: $AB = 4$ ס"מ, $BC = 5$ ס"מ, $AC = 6$ ס"מ.
    EN: It is known that $\triangle ABC \cong \triangle DEF$, and in triangle $ABC$: $AB = 4$ cm, $BC = 5$ cm, $AC = 6$ cm.
[geo-8-triangle-congruence.yaml:problems[prob-tc-03].statement.parts[0].he] HE: מהו אורך $EF$?
    EN: What is the length of $EF$?
[geo-8-triangle-congruence.yaml:problems[prob-tc-03].statement.parts[1].he] HE: מהו אורך $DF$?
    EN: What is the length of $DF$?
[geo-8-triangle-congruence.yaml:problems[prob-tc-04].statement.he] HE: במשולש $ABC$ ובמשולש $DEF$ מתקיים: $\angle A = \angle D = 40^\circ$, $\angle B = \angle E = 60^\circ$, $\angle C = \angle F = 80^\circ$.
    EN: In triangle $ABC$ and triangle $DEF$: $\angle A = \angle D = 40^\circ$, $\angle B = \angle E = 60^\circ$, $\angle C = \angle F = 80^\circ$.
[geo-8-triangle-congruence.yaml:problems[prob-tc-04].statement.parts[0].he] HE: האם המשולשים חופפים בהכרח? נמקו.
    EN: Are the triangles necessarily congruent? Explain.
[geo-8-triangle-congruence.yaml:problems[prob-tc-04].statement.parts[1].he] HE: נוסף על כך נתון $AB = DE = 5$ ס"מ. האם המשולשים חופפים? לפי איזה כלל?
    EN: In addition, $AB = DE = 5$ cm. Are the triangles congruent? By which rule?
[geo-8-triangle-congruence.yaml:problems[prob-tc-c1].statement.he] HE: במשולש $ABC$ ובמשולש $DEF$ נתון: $AB = DE = 3$ ס"מ, $BC = EF = 4$ ס"מ, $AC = DF = 5$ ס"מ. האם המשולשים חופפים? לפי איזה כלל?
    EN: In triangle $ABC$ and triangle $DEF$: $AB = DE = 3$ cm, $BC = EF = 4$ cm, $AC = DF = 5$ cm. Are the triangles congruent? By which rule?
[geo-8-triangle-congruence.yaml:problems[prob-tc-c2].statement.he] HE: איזה נתון מבטיח ששני משולשים חופפים?
    EN: Which piece of data guarantees that two triangles are congruent?
[geo-8-triangle-congruence.yaml:problems[prob-tc-c2].choices[a].label.he] HE: שלוש זוויות שוות בהתאמה
    EN: Three pairs of equal angles
[geo-8-triangle-congruence.yaml:problems[prob-tc-c2].choices[b].label.he] HE: שתי צלעות שוות וזווית שווה שאינה הזווית הכלואה
    EN: Two equal sides and an equal angle that is not the included angle
[geo-8-triangle-congruence.yaml:problems[prob-tc-c2].choices[c].label.he] HE: שלוש צלעות שוות בהתאמה
    EN: Three pairs of equal sides
[geo-8-triangle-congruence.yaml:problems[prob-tc-c3].statement.he] HE: ידוע ש-$\triangle ABC \cong \triangle DEF$. איזו צלע שווה ל-$AB$?
    EN: It is known that $\triangle ABC \cong \triangle DEF$. Which side is equal to $AB$?
[geo-8-triangle-congruence.yaml:problems[prob-tc-s1].statement.he] HE: במשולש $ABC$, בין אילו שתי צלעות נמצאת הזווית $B$?
    EN: In triangle $ABC$, between which two sides is angle $B$?
```

### D. Problem bank: num-8-percent-applications
Source: `curriculum/v0.9/problems/num-8-percent-applications.yaml` (13 Hebrew entries).

```text
[num-8-percent-applications.yaml:problems[prob-pc-01].statement.he] HE: מחיר חולצה הוא $200$ ש"ח. החנות נתנה הוזלה של $25\%$. מהו המחיר החדש?
    EN: The price of a shirt is $200$ shekels. The shop gave a discount of $25\%$. What is the new price?
[num-8-percent-applications.yaml:problems[prob-pc-02].statement.he] HE: לאחר הוזלה של $20\%$ מחיר חולצה הוא $120$ ש"ח. מה היה המחיר המקורי של החולצה?
    EN: After a discount of $20\%$ the price of a shirt is $120$ shekels. What was the original price of the shirt?
[num-8-percent-applications.yaml:problems[prob-pc-03].statement.he] HE: מחיר מוצר היה $200$ ש"ח. הוא עלה ב-$10\%$ ולאחר מכן ירד ב-$10\%$.
    EN: The price of a product was $200$ shekels. It rose by $10\%$ and then fell by $10\%$.
[num-8-percent-applications.yaml:problems[prob-pc-03].statement.parts[0].he] HE: מהו המחיר הסופי?
    EN: What is the final price?
[num-8-percent-applications.yaml:problems[prob-pc-03].statement.parts[1].he] HE: האם המחיר חזר למחיר המקורי?
    EN: Did the price return to the original price?
[num-8-percent-applications.yaml:problems[prob-pc-04].statement.he] HE: מחיר מוצר כולל מע"מ של $20\%$ הוא $240$ ש"ח.
    EN: The price of a product including VAT of $20\%$ is $240$ shekels.
[num-8-percent-applications.yaml:problems[prob-pc-04].statement.parts[0].he] HE: מהו המחיר לפני מע"מ?
    EN: What is the price before VAT?
[num-8-percent-applications.yaml:problems[prob-pc-04].statement.parts[1].he] HE: לאחר הוזלה של $10\%$ מהמחיר כולל המע"מ, מהו המחיר החדש?
    EN: After a discount of $10\%$ on the price including VAT, what is the new price?
[num-8-percent-applications.yaml:problems[prob-pc-c1].statement.he] HE: מחיר מוצר הוא $80$ ש"ח. המחיר עלה ב-$25\%$. מהו המחיר החדש?
    EN: The price of a product is $80$ shekels. The price rose by $25\%$. What is the new price?
[num-8-percent-applications.yaml:problems[prob-pc-c2].statement.he] HE: מחיר מוצר הוא $250$ ש"ח. החנות נתנה הוזלה של $10\%$. מהו המחיר החדש?
    EN: The price of a product is $250$ shekels. The shop gave a discount of $10\%$. What is the new price?
[num-8-percent-applications.yaml:problems[prob-pc-c3].statement.he] HE: לאחר הוזלה של $25\%$ המחיר של מוצר הוא $150$ ש"ח. מה היה המחיר המקורי?
    EN: After a discount of $25\%$ the price of a product is $150$ shekels. What was the original price?
[num-8-percent-applications.yaml:problems[prob-pc-c4].statement.he] HE: מחיר מוצר ירד ב-$20\%$. באיזה אחוז צריך להעלות את המחיר החדש כדי לחזור למחיר המקורי?
    EN: The price of a product fell by $20\%$. By what percent must the new price rise to return to the original price?
[num-8-percent-applications.yaml:problems[prob-pc-s1].statement.he] HE: כמה הם $10\%$ מ-$50$ ש"ח?
    EN: How much is $10\%$ of $50$ shekels?
```

### D. Problem bank: num-8-roots
Source: `curriculum/v0.9/problems/num-8-roots.yaml` (15 Hebrew entries).

```text
[num-8-roots.yaml:problems[prob-rt-01].statement.he] HE: חשבו: $\sqrt{49}$.
    EN: Calculate: $\sqrt{49}$.
[num-8-roots.yaml:problems[prob-rt-02].statement.he] HE: חשבו ללא מחשבון: $\sqrt{16 + 9} + \sqrt{16} + \sqrt{9}$.
    EN: Calculate without a calculator: $\sqrt{16 + 9} + \sqrt{16} + \sqrt{9}$.
[num-8-roots.yaml:problems[prob-rt-03].statement.he] HE: בין אילו שני מספרים שלמים עוקבים נמצא $\sqrt{53}$?
    EN: Between which two consecutive integers is $\sqrt{53}$?
[num-8-roots.yaml:problems[prob-rt-04].statement.he] HE: ענו על הסעיפים הבאים.
    EN: Answer the following parts.
[num-8-roots.yaml:problems[prob-rt-04].statement.parts[0].he] HE: מצאו את כל ערכי $x$ המקיימים $x^2 = 49$.
    EN: Find all values of $x$ that satisfy $x^2 = 49$.
[num-8-roots.yaml:problems[prob-rt-04].statement.parts[1].he] HE: חשבו: $\sqrt{49}$.
    EN: Calculate: $\sqrt{49}$.
[num-8-roots.yaml:problems[prob-rt-04].statement.parts[2].he] HE: חשבו: $\sqrt{144 + 25}$.
    EN: Calculate: $\sqrt{144 + 25}$.
[num-8-roots.yaml:problems[prob-rt-c1].statement.he] HE: חשבו: $\sqrt{64}$.
    EN: Calculate: $\sqrt{64}$.
[num-8-roots.yaml:problems[prob-rt-c2].statement.he] HE: חשבו: $\sqrt{121}$.
    EN: Calculate: $\sqrt{121}$.
[num-8-roots.yaml:problems[prob-rt-c3].statement.he] HE: חשבו: $\sqrt{9 + 16}$.
    EN: Calculate: $\sqrt{9 + 16}$.
[num-8-roots.yaml:problems[prob-rt-c4].statement.he] HE: חשבו: $\sqrt{5^2 + 12^2}$.
    EN: Calculate: $\sqrt{5^2 + 12^2}$.
[num-8-roots.yaml:problems[prob-rt-c5].statement.he] HE: חשבו: $\sqrt{36 + 64}$.
    EN: Calculate: $\sqrt{36 + 64}$.
[num-8-roots.yaml:problems[prob-rt-c6].statement.he] HE: חשבו: $\sqrt{25 + 144}$.
    EN: Calculate: $\sqrt{25 + 144}$.
[num-8-roots.yaml:problems[prob-rt-c7].statement.he] HE: חשבו: $\sqrt{81 + 144}$.
    EN: Calculate: $\sqrt{81 + 144}$.
[num-8-roots.yaml:problems[prob-rt-s1].statement.he] HE: מהו $7^2$?
    EN: What is $7^2$?
```

### E. Skill map (skill and topic names)
Source: `curriculum/v0.9/skill-map.yaml` (107 Hebrew entries).

```text
[skill-map.yaml:domains[numbers-operations].he] HE: תחום מספרי
    EN: numerical domain
[skill-map.yaml:domains[algebra].he] HE: תחום אלגברי
    EN: algebraic domain
[skill-map.yaml:domains[geometry].he] HE: תחום גאומטרי
    EN: geometric domain
[skill-map.yaml:strands[statistics-probability].he] HE: סטטיסטיקה והסתברות
    EN: statistics and probability
[skill-map.yaml:assumed_prior_knowledge[g6-whole-number-ops].he] HE: פעולות חשבון במספרים שלמים
    EN: whole number operations
[skill-map.yaml:assumed_prior_knowledge[g6-fraction-basics].he] HE: שברים פשוטים ופעולות בסיסיות בשברים
    EN: fraction basics and simple fraction operations
[skill-map.yaml:assumed_prior_knowledge[g6-decimals-basics].he] HE: שברים עשרוניים
    EN: decimal numbers basics
[skill-map.yaml:assumed_prior_knowledge[g6-geometry-basics].he] HE: צורות בסיסיות, היקף ושטח מלבן
    EN: basic shapes, perimeter and area of rectangle
[skill-map.yaml:track_reconciliation.grade8_spec_tracks[0].spec] HE: Track A (מצוינות / מוגבר)
[skill-map.yaml:track_reconciliation.grade8_spec_tracks[0].he_alias] HE: מצוינות / מוגבר
[skill-map.yaml:track_reconciliation.grade8_spec_tracks[1].spec] HE: Track B (רגיל)
[skill-map.yaml:track_reconciliation.grade8_spec_tracks[1].he_alias] HE: רגיל
[skill-map.yaml:track_reconciliation.grade8_spec_tracks[2].spec] HE: Track C (מצומצם / בסיסי)
[skill-map.yaml:track_reconciliation.grade8_spec_tracks[2].he_alias] HE: מצומצם / בסיסי
[skill-map.yaml:grade8_pacing.moe.structure] HE: spiral, three rounds (סבב) of three parallel topics, one per domain
[skill-map.yaml:grade8_pacing.moe.rounds[0].topics[0].he] HE: פונקציה קווית
[skill-map.yaml:grade8_pacing.moe.rounds[0].topics[1].he] HE: יחס
[skill-map.yaml:grade8_pacing.moe.rounds[0].topics[2].he] HE: משולשים חופפים, תיכון ומשולש שווה שוקיים (קדם דדוקטיבי)
[skill-map.yaml:grade8_pacing.moe.rounds[1].topics[0].he] HE: פתרון משוואות ממעלה ראשונה (העמקה), שאלות מילוליות וטכניקה אלגברית
[skill-map.yaml:grade8_pacing.moe.rounds[1].topics[1].he] HE: אחוזים, סטטיסטיקה והסתברות
[skill-map.yaml:grade8_pacing.moe.rounds[1].topics[2].he] HE: דמיון משולשים, דמיון מצולעים
[skill-map.yaml:grade8_pacing.moe.rounds[2].topics[0].he] HE: מערכת משוואות של שתי משוואות מהמעלה הראשונה, ערך מוחלט ואי-שוויונות (העמקה)
[skill-map.yaml:grade8_pacing.moe.rounds[2].topics[1].he] HE: שורש ריבועי ומספר אי-רציונאלי
[skill-map.yaml:grade8_pacing.moe.rounds[2].topics[2].he] HE: משפט פיתגורס במישור ובמרחב, גליל
[skill-map.yaml:grade8_scope_limits.adopted_from_spec_and_consistent_with_moe] HE: Latin capital letters for geometric vertices (triangle ABC); Hebrew letters only for sub-question numbering (א', ב', ג') | Hebrew text RTL, math LTR, coordinate pairs LTR, no mirrored parentheses (matches loop-plugin:hebrew-math-rtl) | No trigonometry in grade 8 (the extracted MoE text has no trigonometry term in grades 7-9 at all) | No quadrilateral-family proofs (parallelogram, rectangle, rhombus, square, trapezoid) in grade 8; MoE grade 9 geometry hour table holds them | No Thales theorem in grade 8 (the extracted MoE text has no Thales term; spec says grade 9) | General quadratic equation ax^2+bx+c=0 and parabolas are grade 9 (MoE grade 9 'quadratic functions' 30 h) | Multiple-choice distractors must map to catalogued misconceptions (4 options: 1 correct, 3 mapped distractors)
[skill-map.yaml:grade8_scope_limits.not_adopted_because_moe_differs[2].spec] HE: Formal two-column proofs (טענה | נימוק), proof rubric, CPCTC chains
[skill-map.yaml:skills[num-7-negative-numbers].he] HE: מספרים שליליים וציר המספרים
    EN: negative numbers and the number line
[skill-map.yaml:skills[num-7-abs-value].he] HE: ערך מוחלט
    EN: absolute value (as distance from zero)
[skill-map.yaml:skills[num-7-add-sub-integers].he] HE: חיבור וחיסור מספרים שלמים (חיוביים ושליליים)
    EN: adding and subtracting signed integers
[skill-map.yaml:skills[num-7-mul-div-integers].he] HE: כפל וחילוק מספרים שלמים
    EN: multiplying and dividing signed integers
[skill-map.yaml:skills[num-7-order-of-operations].he] HE: סדר פעולות חשבון
    EN: order of operations
[skill-map.yaml:skills[num-7-rational-fractions].he] HE: שברים ומספרים מעורבים - פעולות
    EN: fractions and mixed numbers - operations
[skill-map.yaml:skills[num-7-decimals-fractions-conversion].he] HE: מעבר בין שבר עשרוני לשבר פשוט
    EN: converting between decimals and fractions
[skill-map.yaml:skills[num-7-ratio-proportion].he] HE: יחס ופרופורציה
    EN: ratio and proportion
[skill-map.yaml:skills[num-7-percent].he] HE: אחוזים
    EN: percent
[skill-map.yaml:skills[num-7-powers-intro].he] HE: חזקות - מבוא
    EN: powers (introduction, natural exponents)
[skill-map.yaml:skills[alg-7-variable-expression].he] HE: משתנה וביטוי אלגברי
    EN: variable and algebraic expression
[skill-map.yaml:skills[alg-7-collect-like-terms].he] HE: כינוס איברים דומים
    EN: collecting like terms
[skill-map.yaml:skills[alg-7-expand-brackets].he] HE: פתיחת סוגריים
    EN: expanding brackets (distributive law)
[skill-map.yaml:skills[alg-7-linear-eq-1var].he] HE: משוואה לינארית עם נעלם אחד
    EN: linear equation in one unknown
[skill-map.yaml:skills[alg-7-word-problems].he] HE: בעיות מילוליות הפותרות באמצעות משוואה
    EN: word problems solved by equations
[skill-map.yaml:skills[alg-7-number-patterns].he] HE: סדרות חשבוניות ודפוסים (חוקיות)
    EN: number patterns and rules
[skill-map.yaml:skills[alg-7-coordinate-plane].he] HE: מערכת צירים ונקודות
    EN: coordinate plane and points
[skill-map.yaml:skills[alg-7-proportional-relation].he] HE: קשר ישר (פרופורציה ישרה) בטבלה, בגרף ובנוסחה
    EN: direct proportion in table, graph, formula
[skill-map.yaml:skills[geo-7-angles-basic].he] HE: זוויות - סוגים וצמדים
    EN: angles - types and pairs (adjacent, vertical, supplementary)
[skill-map.yaml:skills[geo-7-parallel-lines-angles].he] HE: זוויות בין ישרים מקבילים
    EN: angles formed by parallel lines and a transversal
[skill-map.yaml:skills[geo-7-triangle-angle-sum].he] HE: סכום זוויות במשולש וזווית חיצונית
    EN: triangle angle sum and exterior angle
[skill-map.yaml:skills[geo-7-triangle-types].he] HE: סוגי משולשים ותכונותיהם (שווה שוקיים, שווה צלעות)
    EN: triangle types and properties (isosceles, equilateral)
[skill-map.yaml:skills[geo-7-angle-bisector].he] HE: חוצה זווית
    EN: angle bisector
[skill-map.yaml:skills[geo-7-perimeter-area-polygons].he] HE: היקף ושטח של מצולעים (מלבן, משולש, מקבילית, טרפז)
    EN: perimeter and area of polygons (rectangle, triangle, parallelogram, trapezoid)
[skill-map.yaml:skills[geo-7-quadrilaterals].he] HE: מרובעים ותכונותיהם
    EN: quadrilaterals and their properties
[skill-map.yaml:skills[num-7-roots-intro].he] HE: שורש ריבועי - מבוא (תוצאה שלמה)
    EN: square roots - introduction (integer results only)
[skill-map.yaml:skills[num-7-roots-intro].source] HE: MoE math_7_9.pdf grade 7, numerical domain 1 'פעולות החשבון וחוקיהן, חזקות ושורשים ריבועיים' (10 h); grade 8 roots chapter states grade 7 students compute roots only when the result is an integer; text extraction, teacher to confirm
[skill-map.yaml:skills[geo-7-circle-basics].he] HE: מעגל - היקף ושטח עיגול
    EN: circle - circumference and area of a disk
[skill-map.yaml:skills[geo-7-circle-basics].source] HE: MoE math_7_9.pdf grade 7, geometric domain 'היקף מעגל ושטח עיגול'; text extraction, teacher to confirm (replaces geo-8-circle-basics)
[skill-map.yaml:skills[num-8-ratio-division].he] HE: חלוקה ביחס נתון
    EN: division in a given ratio
[skill-map.yaml:skills[num-8-ratio-division].source] HE: MoE math_7_9.pdf grade 8 round 1 numerical 1 'יחס, פרופורציה, קנה מידה' (20 h, with algebraic uses); text extraction, teacher to confirm
[skill-map.yaml:skills[num-8-proportion].he] HE: פרופורציה ושוויון יחסים
    EN: proportion (equality of ratios)
[skill-map.yaml:skills[num-8-scale].he] HE: קנה מידה
    EN: scale (maps and drawings)
[skill-map.yaml:skills[num-8-percent-applications].he] HE: אחוזים - יישומים (הנחה, ריבית, שינוי באחוזים)
    EN: percent applications (discount, interest, percent change)
[skill-map.yaml:skills[num-8-percent-applications].source] HE: MoE math_7_9.pdf grade 8 round 2 numerical 2 'אחוזים, סטטיסטיקה והסתברות' (30 h, percent part: multiplicative view, successive changes commute, proportion of four quantities); text extraction, teacher to confirm
[skill-map.yaml:skills[num-8-percent-reverse-change].he] HE: מציאת הכמות המקורית לפני התייקרות או הוזלה
    EN: finding the original quantity before a percent change
[skill-map.yaml:skills[num-8-frequency-data].he] HE: ארגון נתונים, שכיחות ושכיחות יחסית
    EN: organizing data, frequency and relative frequency
[skill-map.yaml:skills[num-8-central-tendency].he] HE: מדדי מרכז ופיזור - שכיח, חציון, ממוצע, טווח
    EN: measures of center and spread - mode, median, mean, range
[skill-map.yaml:skills[num-8-central-tendency].source] HE: MoE math_7_9.pdf grade 8 round 2 numerical 2, statistics ('מדדי מרכז: שכיח, חציון, ממוצע'; range of data); text extraction, teacher to confirm
[skill-map.yaml:skills[num-8-probability-basic].he] HE: הסתברות - מושגי יסוד
    EN: probability - basic concepts
[skill-map.yaml:skills[num-8-probability-two-stage].he] HE: הסתברות - ניסוי דו-שלבי (טבלת מרחב מדגם, דיאגרמת עץ)
    EN: probability - two-stage experiments (sample space table, tree diagram)
[skill-map.yaml:skills[num-8-roots].he] HE: שורש ריבועי
    EN: square roots
[skill-map.yaml:skills[num-8-roots].source] HE: MoE math_7_9.pdf, grade 8, numbers 3 'שורש ריבועי ומספר אי-רציונאלי' (4 h): teach before or during Pythagoras; integer roots introduced in grade 7 (numbers 1). Grade header located by text extraction; teacher to confirm
[skill-map.yaml:skills[alg-8-linear-function].he] HE: פונקציה קווית - שיפוע וחיתוך עם הצירים
    EN: linear function - slope and intercepts
[skill-map.yaml:skills[alg-8-linear-function].source] HE: MoE math_7_9.pdf grade 8 round 1 algebra 1 'פונקציה קווית, אי-שוויון' (20 h): uniform rate of change, graph is a line, form y = mx + b; text extraction, teacher to confirm
[skill-map.yaml:skills[alg-8-linear-function-analysis].he] HE: חקירת פונקציה קווית - נקודות חיתוך ותחומי חיוביות ושליליות
    EN: analysing a linear function - intercepts and where it is positive or negative
[skill-map.yaml:skills[alg-8-line-equation].he] HE: מציאת משוואת ישר
    EN: finding the equation of a line
[skill-map.yaml:skills[alg-8-lines-relative-position].he] HE: מצב הדדי של שני ישרים
    EN: relative position of two lines (parallel, intersecting, coinciding)
[skill-map.yaml:skills[alg-8-linear-applications].he] HE: פונקציה קווית בהקשרים - תוכניות תשלום, גרפי מרחק-זמן
    EN: linear functions in contexts (pricing plans, distance-time graphs)
[skill-map.yaml:skills[alg-8-inequality-1var].he] HE: אי-שוויון לינארי עם נעלם אחד
    EN: linear inequality in one unknown
[skill-map.yaml:skills[alg-8-inequality-1var].source] HE: MoE math_7_9.pdf grade 8 round 1 algebra 1 'פונקציה קווית, אי-שוויון' (20 h, shared with the linear function); text extraction, teacher to confirm
[skill-map.yaml:skills[alg-8-linear-eq-deepening].he] HE: משוואות ממעלה ראשונה - העמקה (סוגריים, מכנים מספריים, מספר פתרונות)
    EN: first-degree equations - deepening (brackets, numeric denominators, number of solutions)
[skill-map.yaml:skills[alg-8-linear-eq-deepening].source] HE: MoE math_7_9.pdf grade 8 round 2 algebra 2 'פתרון משוואות ממעלה ראשונה (העמקה)... וטכניקה אלגברית' (20 h): equations with no solution or infinitely many; two functions equal; text extraction, teacher to confirm
[skill-map.yaml:skills[alg-8-factoring-expansion-identities].he] HE: פתיחת סוגריים מורחבת והוצאת גורם משותף (בסיסי)
    EN: extended distributive law (a+b)(c+d) and taking out a common factor
[skill-map.yaml:skills[alg-8-algebraic-fractions-simplify].he] HE: שברים אלגבריים - תחום הצבה וצמצום בגורם משותף
    EN: algebraic fractions - substitution domain and simplifying by a common factor
[skill-map.yaml:skills[alg-8-fractional-equations].he] HE: משוואות עם שברים אלגבריים הניתנות להבאה לצורה ליניארית
    EN: equations with algebraic fractions reducible to a linear equation
[skill-map.yaml:skills[alg-8-zero-product].he] HE: כלל המכפלה האפס ומשוואות מהצורה ax^2 + bx = 0
    EN: zero-product property and equations of the form ax^2 + bx = 0
[skill-map.yaml:skills[alg-8-system-linear-eq].he] HE: מערכת של שתי משוואות לינאריות
    EN: system of two linear equations
[skill-map.yaml:skills[alg-8-system-linear-eq].source] HE: MoE math_7_9.pdf grade 8 round 3 algebra 1 'מערכת משוואות של שתי משוואות מהמעלה הראשונה... ערך מוחלט ואי-שוויונות - העמקה' (18 h); text extraction, teacher to confirm
[skill-map.yaml:skills[alg-8-system-word-problems].he] HE: בעיות מילוליות הפותרות באמצעות מערכת משוואות
    EN: word problems solved by a system of two equations
[skill-map.yaml:skills[geo-8-triangle-congruence].he] HE: חפיפת משולשים
    EN: triangle congruence
[skill-map.yaml:skills[geo-8-triangle-congruence].source] HE: MoE math_7_9.pdf grade 8 round 1 geometric 1 'משולשים חופפים, תיכון ומשולש שווה שוקיים (קדם דדוקטיבי)' (14 h): three congruence criteria justified with concrete means, no formal proofs; text extraction, teacher to confirm
[skill-map.yaml:skills[geo-8-isosceles-special-segments].he] HE: משולש שווה שוקיים, תיכון, גובה וחוצה זווית
    EN: isosceles triangle with median, altitude and angle bisector
[skill-map.yaml:skills[geo-8-triangle-similarity].he] HE: דמיון משולשים
    EN: triangle similarity
[skill-map.yaml:skills[geo-8-triangle-similarity].source] HE: MoE math_7_9.pdf grade 8 round 2 geometric 2 'דמיון משולשים, דמיון מצולעים' (12 h): similarity moved earlier to grade 8; text extraction, teacher to confirm
[skill-map.yaml:skills[geo-8-pythagoras].he] HE: משפט פיתגורס
    EN: Pythagorean theorem
[skill-map.yaml:skills[geo-8-pythagoras].source] HE: MoE math_7_9.pdf, grade 8, geometry 3 'משפט פיתגורס במישור ובמרחב, גליל' (12 h); grade header by text extraction; track notes unverified
[skill-map.yaml:skills[geo-8-cylinder].he] HE: גליל - פריסה, שטח מעטפת, שטח פנים ונפח
    EN: cylinder - net, lateral area, surface area and volume
[skill-map.yaml:skills[num-8-powers-rules].he] HE: חוקי חזקות
    EN: power rules
[skill-map.yaml:skills[geo-8-circle-basics].he] HE: מעגל - היקף ושטח
    EN: circle - circumference and area
[skill-map.yaml:skills[geo-9-triangle-similarity].he] HE: דמיון משולשים
    EN: triangle similarity
[skill-map.yaml:skills[num-9-roots].he] HE: שורש ריבועי
    EN: square roots
[skill-map.yaml:skills[num-9-powers-rules].he] HE: חוקי חזקות
    EN: power rules
[skill-map.yaml:skills[num-9-powers-rules].source] HE: MoE math_7_9.pdf grade 7 numerical 1 ('algebraic laws of powers will be taught in grade 9') and grade 9 algebra table 'חזקות ושורשים' (20 h); text extraction, teacher to confirm; track notes unverified
[skill-map.yaml:skills[alg-9-quadratic-equation].he] HE: משוואה ריבועית
    EN: quadratic equation
[skill-map.yaml:skills[alg-9-quadratic-function].he] HE: פונקציה ריבועית (פרבולה)
    EN: quadratic function (parabola)
[skill-map.yaml:skills[alg-9-quadratic-function].source] HE: MoE math_7_9.pdf grade 9 algebra table 'פונקציות ריבועיות' (30 h) lists the topic; detail unverified; text extraction, teacher to confirm
[skill-map.yaml:skills[alg-9-algebraic-fractions].he] HE: שברים אלגבריים
    EN: algebraic fractions
[skill-map.yaml:skills[geo-9-circle-angles].he] HE: זוויות במעגל
    EN: angles in a circle (central, inscribed)
[skill-map.yaml:skills[geo-9-trigonometry-intro].he] HE: טריגונומטריה במשולש ישר זווית
    EN: right-triangle trigonometry
[skill-map.yaml:skills[geo-9-volume-surface].he] HE: נפח ושטח פנים של גופים
    EN: volume and surface area of solids
```

### F. Misconception names (shown to teachers)
Source: `curriculum/v0.9/misconceptions.yaml` (64 Hebrew entries).

```text
[misconceptions.yaml:misconceptions[MC-neg-bigger-is-greater].name_he] HE: חשיבה שמספר שלילי עם ערך מוחלט גדול הוא גדול יותר
    EN: Larger absolute value taken as larger negative number
[misconceptions.yaml:misconceptions[MC-minus-means-subtract-only].name_he] HE: סימן מינוס כפעולת חיסור בלבד
    EN: Minus sign seen only as subtraction
[misconceptions.yaml:misconceptions[MC-abs-just-drop-sign].name_he] HE: ערך מוחלט כמחיקת סימן מינוס
    EN: Absolute value as deleting the minus sign
[misconceptions.yaml:misconceptions[MC-double-negative-add].name_he] HE: טיפול שגוי בשני סימני מינוס רצופים
    EN: Wrong handling of two consecutive minus signs
[misconceptions.yaml:misconceptions[MC-neg-times-neg-neg].name_he] HE: כפל שני מספרים שליליים נותן תוצאה שלילית
    EN: Product of two negatives taken as negative
[misconceptions.yaml:misconceptions[MC-left-to-right-only].name_he] HE: חישוב משמאל לימין בלי סדר פעולות חשבון
    EN: Strict left-to-right evaluation, ignoring order of operations
[misconceptions.yaml:misconceptions[MC-add-numerators-and-denominators].name_he] HE: חיבור שברים על ידי חיבור המונה והמכנה בנפרד
    EN: Adding fractions by adding numerators and denominators separately
[misconceptions.yaml:misconceptions[MC-additive-instead-of-multiplicative].name_he] HE: שמירה על הפרש קבוע במקום על יחס קבוע
    EN: Keeping the difference fixed instead of the ratio
[misconceptions.yaml:misconceptions[MC-percent-up-down-symmetric].name_he] HE: התייקרות והוזלה באותו אחוז נחשבות מבטלות זו את זו
    EN: Equal percent increase and decrease assumed to cancel
[misconceptions.yaml:misconceptions[MC-power-is-multiply-by-exponent].name_he] HE: חזקה כמו כפל הבסיס במעריך
    EN: Power read as base times exponent
[misconceptions.yaml:misconceptions[MC-add-bases-when-multiplying].name_he] HE: כפל חזקות בחיבור הבסיסים והמעריכים
    EN: Multiplying powers by adding bases and exponents
[misconceptions.yaml:misconceptions[MC-root-of-sum-is-sum-of-roots].name_he] HE: שורש ריבועי של סכום כסכום השורשים
    EN: Square root of a sum taken as the sum of the roots
[misconceptions.yaml:misconceptions[MC-variable-is-a-label].name_he] HE: משתנה כשם של עצם או כערך קבוע
    EN: Variable seen as an object label or fixed value
[misconceptions.yaml:misconceptions[MC-juxtaposition-is-concatenation].name_he] HE: קריאת מקדם ומשתנה צמודים כמספר דו-ספרתי
    EN: Coefficient and variable side by side read as a two-digit number
[misconceptions.yaml:misconceptions[MC-combine-unlike-terms].name_he] HE: כינוס איברים דומים גם כשהאיברים אינם דומים
    EN: Collecting like terms when the terms are not alike
[misconceptions.yaml:misconceptions[MC-distribute-first-term-only].name_he] HE: פתיחת סוגריים בכפל האיבר הראשון בלבד
    EN: Expanding brackets by multiplying only the first term
[misconceptions.yaml:misconceptions[MC-minus-before-bracket-ignored].name_he] HE: פתיחת סוגריים עם סימן מינוס לפניהם בלי שינוי הסימנים
    EN: Expanding brackets after a minus without changing the signs
[misconceptions.yaml:misconceptions[MC-equals-means-compute].name_he] HE: סימן שוויון כסימן לחישוב התוצאה
    EN: Equals sign read as "compute the answer"
[misconceptions.yaml:misconceptions[MC-operate-one-side-only].name_he] HE: ביצוע פעולה בצד אחד בלבד של המשוואה
    EN: Applying an operation to one side of the equation only
[misconceptions.yaml:misconceptions[MC-move-term-sign-unchanged].name_he] HE: העברת איבר בין צדי המשוואה בלי שינוי הסימן
    EN: Moving a term across the equation without changing its sign
[misconceptions.yaml:misconceptions[MC-unknown-misassigned].name_he] HE: הגדרת נעלם לא נכונה בבעיה מילולית
    EN: Wrong assignment of the unknown in a word problem
[misconceptions.yaml:misconceptions[MC-pattern-by-difference-only].name_he] HE: חוקיות המתבססת על ההפרש בלבד
    EN: Pattern rule based on the common difference only
[misconceptions.yaml:misconceptions[MC-swap-x-y].name_he] HE: החלפה בין ציר x לציר y במערכת צירים
    EN: Swapping the x axis and the y axis in a coordinate plane
[misconceptions.yaml:misconceptions[MC-linear-always-through-origin].name_he] HE: פונקציה קווית נחשבת תמיד פרופורציה ישרה
    EN: Every linear function taken as direct proportion
[misconceptions.yaml:misconceptions[MC-slope-is-run-over-rise].name_he] HE: היפוך בין המונה למכנה בחישוב שיפוע
    EN: Numerator and denominator inverted when computing slope
[misconceptions.yaml:misconceptions[MC-intercept-is-slope].name_he] HE: בלבול בין שיפוע לנקודת חיתוך עם ציר y
    EN: Confusing slope with the y axis intersection point
[misconceptions.yaml:misconceptions[MC-solve-for-one-variable-only].name_he] HE: מציאת נעלם אחד בלבד במערכת משוואות
    EN: Finding only one unknown in a system of equations
[misconceptions.yaml:misconceptions[MC-no-flip-on-negative-multiply].name_he] HE: אי היפוך כיוון האי-שוויון בכפל או בחילוק במספר שלילי
    EN: Not reversing the inequality when multiplying or dividing by a negative number
[misconceptions.yaml:misconceptions[MC-square-of-sum-distributes].name_he] HE: העלאת סכום בריבוע כסכום הריבועים
    EN: Squaring a sum as the sum of the squares
[misconceptions.yaml:misconceptions[MC-quadratic-single-root].name_he] HE: מציאת פתרון אחד בלבד של משוואה ריבועית
    EN: Giving only one solution of a quadratic equation
[misconceptions.yaml:misconceptions[MC-zero-product-misapplied].name_he] HE: שימוש בכלל המכפלה השווה אפס כשהמכפלה שווה למספר אחר
    EN: Using the zero-product property when the product is not zero
[misconceptions.yaml:misconceptions[MC-parabola-as-two-lines].name_he] HE: שרטוט פרבולה כקו שבור עם קודקוד חד
    EN: Drawing a parabola as a broken line with a sharp vertex
[misconceptions.yaml:misconceptions[MC-cancel-terms-not-factors].name_he] HE: צמצום איברים במקום גורמים בשבר אלגברי
    EN: Cancelling terms instead of factors in an algebraic fraction
[misconceptions.yaml:misconceptions[MC-vertical-angles-supplementary].name_he] HE: בלבול בין זוויות קודקודיות לזוויות צמודות
    EN: Confusing vertical angles with adjacent angles
[misconceptions.yaml:misconceptions[MC-alternate-corresponding-confused].name_he] HE: בלבול בין זוויות מתאימות לזוויות מתחלפות
    EN: Confusing corresponding angles with alternate angles
[misconceptions.yaml:misconceptions[MC-exterior-angle-equals-adjacent].name_he] HE: זווית חיצונית כשווה לזווית פנימית סמוכה
    EN: Exterior angle taken as equal to the adjacent interior angle
[misconceptions.yaml:misconceptions[MC-isosceles-wrong-equal-angles].name_he] HE: זוויות שוות שגויות במשולש שווה שוקיים
    EN: Wrong equal angles in an isosceles triangle
[misconceptions.yaml:misconceptions[MC-bisector-equals-median].name_he] HE: בלבול בין חוצה זווית לתיכון
    EN: Confusing angle bisector with median
[misconceptions.yaml:misconceptions[MC-height-is-slanted-side].name_he] HE: שימוש בצלע משופעת כגובה
    EN: Using a slanted side as the height
[misconceptions.yaml:misconceptions[MC-area-perimeter-confused].name_he] HE: בלבול בין שטח להיקף
    EN: Confusing area with perimeter
[misconceptions.yaml:misconceptions[MC-square-not-rectangle].name_he] HE: ריבוע אינו נחשב מלבן
    EN: A square is not considered a rectangle
[misconceptions.yaml:misconceptions[MC-ssa-is-congruence].name_he] HE: חפיפת משולשים על סמך שתי צלעות וזווית שאינה הזווית הכלואה
    EN: Congruence from two sides and a non-included angle (SSA)
[misconceptions.yaml:misconceptions[MC-pythagoras-on-any-triangle].name_he] HE: שימוש במשפט פיתגורס במשולש שאינו משולש ישר זווית
    EN: Using the Pythagorean theorem on a non-right triangle
[misconceptions.yaml:misconceptions[MC-add-sides-not-squares].name_he] HE: חיבור הצלעות במקום הריבועים במשפט פיתגורס
    EN: Adding the sides instead of the squares in the Pythagorean theorem
[misconceptions.yaml:misconceptions[MC-diameter-radius-confused].name_he] HE: בלבול בין קוטר לרדיוס
    EN: Confusing diameter with radius
[misconceptions.yaml:misconceptions[MC-similar-means-congruent].name_he] HE: בלבול בין דמיון משולשים לחפיפת משולשים
    EN: Confusing triangle similarity with triangle congruence
[misconceptions.yaml:misconceptions[MC-area-scales-linearly].name_he] HE: כפל השטח ביחס הדמיון במקום בריבוע יחס הדמיון
    EN: Multiplying the area by the similarity ratio instead of its square
[misconceptions.yaml:misconceptions[MC-inscribed-equals-central].name_he] HE: זווית היקפית שווה לזווית מרכזית הנשענת על אותה קשת
    EN: Inscribed angle taken as equal to the central angle on the same arc
[misconceptions.yaml:misconceptions[MC-sin-cos-swapped].name_he] HE: החלפה בין סינוס לקוסינוס
    EN: Swapping sine and cosine
[misconceptions.yaml:misconceptions[MC-volume-area-units-confused].name_he] HE: בלבול בין נפח לשטח פנים ובין סמ"ק לסמ"ר
    EN: Confusing volume with surface area, and cm^3 with cm^2
[misconceptions.yaml:misconceptions[MC-ratio-divide-by-one-part].name_he] HE: חלוקה ביחס נתון בחילוק באחד החלקים במקום בסכום החלקים
    EN: Dividing by one part of the ratio instead of the sum of parts
[misconceptions.yaml:misconceptions[MC-scale-units-not-converted].name_he] HE: קנה מידה בלי המרת יחידות
    EN: Scale used without converting units
[misconceptions.yaml:misconceptions[MC-percent-reverse-add-to-reduced].name_he] HE: מציאת הכמות היסודית בהוספת אחוז מהמחיר אחרי הוזלה
    EN: Finding the original quantity by adding the percent of the reduced price
[misconceptions.yaml:misconceptions[MC-root-gives-plus-minus].name_he] HE: שורש ריבועי הנחשב לשני ערכים, מספר חיובי ומספר שלילי
    EN: Square root treated as two values, positive and negative
[misconceptions.yaml:misconceptions[MC-median-without-sorting].name_he] HE: חציון בלי סידור הנתונים
    EN: Median taken without ordering the data
[misconceptions.yaml:misconceptions[MC-mean-of-categories-unweighted].name_he] HE: ממוצע בלי התחשבות בשכיחות
    EN: Mean computed without weighting by frequency
[misconceptions.yaml:misconceptions[MC-probability-part-to-part].name_he] HE: הסתברות כיחס בין המאורע המבוקש לשאר התוצאות
    EN: Probability as a ratio of the wanted event to the other outcomes
[misconceptions.yaml:misconceptions[MC-positivity-domain-in-y].name_he] HE: תחום חיוביות מוגדר לפי y במקום לפי x
    EN: Positivity domain stated in terms of y instead of x
[misconceptions.yaml:misconceptions[MC-neg-fraction-numerator-sign].name_he] HE: כפל חלקי של המונה בסימן מינוס שלפני השבר
    EN: Multiplying only part of the numerator by the minus sign before the fraction
[misconceptions.yaml:misconceptions[MC-ordered-pair-reversed].name_he] HE: כתיבת זוג סדור בסדר הפוך
    EN: Writing the ordered pair in reverse order
[misconceptions.yaml:misconceptions[MC-aaa-is-congruence].name_he] HE: חפיפת משולשים על סמך שלוש זוויות שוות
    EN: Congruence from three equal angles
[misconceptions.yaml:misconceptions[MC-vertex-correspondence-mismatch].name_he] HE: התאמת קודקודים שגויה
    EN: Wrong vertex correspondence
[misconceptions.yaml:misconceptions[MC-pythagoras-leg-hypotenuse-swapped].name_he] HE: בלבול בין יתר לניצב במשפט פיתגורס
    EN: Confusing hypotenuse and leg in the Pythagorean theorem
[misconceptions.yaml:misconceptions[MC-similarity-part-to-part-ratio].name_he] HE: יחס חלק לחלק במקום חלק לשלם בדמיון משולשים
    EN: Part-to-part ratio instead of part-to-whole in triangle similarity
```

### G. Student-signal cue lists (phrases a student might type; the app matches them)
Source: `curriculum/v0.9/ladder-config.yaml` (15 Hebrew entries).
These are NOT shown to students. Review them as: would an Israeli 13-14 year old actually type this? What common phrasings are missing?

```text
[ladder-config.yaml:negative_reply_list.entries] HE: לא יודע | אין לי מושג | idk | whatever | ?
[ladder-config.yaml:student_text_signals.hebrew_prefix_tolerance] HE: ה | ו | ב | כ | ל | מ | ש
[ladder-config.yaml:student_text_signals.negative_reply.filler_tokens] HE: ממש | באמת | פשוט | סליחה | אז | נו | lol | really | just | so | sorry | honestly
[ladder-config.yaml:student_text_signals.negative_reply.additional_entries.he] HE: לא יודעת | אין לי רעיון | לא מבין | לא מבינה | לא הבנתי | לא מצליח | לא מצליחה | ...
    EN: i dont know | i don't know | dont know | no idea | i give up | idc
[ladder-config.yaml:student_text_signals.negative_reply.review_note] HE: לא הבנתי is a clarification request more than frustration; it is counted (the tutor should rephrase at the same rung) but teachers may prefer to drop it
[ladder-config.yaml:student_text_signals.help_request.cues.he] HE: תגיד לי את התשובה | תגידי לי את התשובה | תן לי את התשובה | תני לי את התשובה | מה התשובה | תפתור לי | תפתרי לי | תעזור לי | תעזרי לי | אני צריך עזרה | אני צריכה עזרה | צריך עזרה | צריכה עזרה | עזרה | רמז | תן רמז | תני רמז
    EN: just tell me | tell me the answer | give me the answer | what is the answer | whats the answer | solve it for me | help me | i need help | help | hint | give me a hint
[ladder-config.yaml:student_text_signals.test_vectors[0].text] HE: לא יודע
[ladder-config.yaml:student_text_signals.test_vectors[1].text] HE: ממש לא יודעת
[ladder-config.yaml:student_text_signals.test_vectors[5].text] HE: אין לי מושג איך להתחיל לפתור את זה
[ladder-config.yaml:student_text_signals.test_vectors[6].text] HE: תגיד לי את התשובה
[ladder-config.yaml:student_text_signals.test_vectors[9].text] HE: אני צריך עזרה בשלב השני
[ladder-config.yaml:student_text_signals.test_vectors[10].text] HE: לא יודע, תגיד לי את התשובה
[ladder-config.yaml:student_text_signals.test_vectors[12].text] HE: אולי 7? לא בטוח
[ladder-config.yaml:student_text_signals.test_vectors[13].text] HE: למה מחלקים ב-2?
[ladder-config.yaml:student_text_signals.test_vectors[14].text] HE: אין
```

### H. Free-try request phrases
Source: `curriculum/v0.9/free-try-cues.yaml` (3 Hebrew entries).
Same review angle as G: realistic teen phrasings, gaps.

```text
[free-try-cues.yaml:request_phrases.explicit_worked_example.he] HE: תראה לי דוגמה | תראי לי דוגמה | אפשר דוגמה | אני רוצה דוגמה | אני לומד מדוגמאות | אני לומדת מדוגמאות
    EN: show me an example | i want an example | can i see an example | i learn from examples
[free-try-cues.yaml:request_phrases.ambiguous_worked_example.he] HE: תראה לי איך | תראי לי איך | איך עושים
    EN: show me how | how do you do this | how do i do this
[free-try-cues.yaml:request_phrases.teach_request.he] HE: תלמד אותי | תלמדי אותי | אני רוצה ללמוד | בוא נתרגל | בואי נתרגל | תן לי תרגיל | תני לי תרגיל
    EN: teach me | i want to learn | let's practice | lets practice | give me a problem | give me an exercise
```

### I. Synthetic student personas (inline problems and student lines)
Source: `curriculum/v0.9/personas.yaml` (20 Hebrew entries).
Student lines (utterance_he) should sound like a real Israeli 8th grader typing in chat.

```text
[personas.yaml:personas[P01].inline_problems[pinline-p01-a].statement.he] HE: פתרו את המשוואה $x + 5 = 12$.
    EN: Solve the equation $x + 5 = 12$.
[personas.yaml:personas[P01].inline_problems[pinline-p01-check].statement.he] HE: פתרו את המשוואה $x + 4 = 9$.
    EN: Solve the equation $x + 4 = 9$.
[personas.yaml:personas[P02].inline_problems[pinline-p02-a].statement.he] HE: חשבו: $5 - (-3)$.
    EN: Calculate: $5 - (-3)$.
[personas.yaml:personas[P02].inline_problems[pinline-p02-check].statement.he] HE: חשבו: $4 - (-2)$.
    EN: Calculate: $4 - (-2)$.
[personas.yaml:personas[P02].scenario.turns[2].student.utterance_he] HE: לא יודע
[personas.yaml:personas[P02].scenario.turns[2].student.list_entry] HE: לא יודע
[personas.yaml:personas[P03].scenario.turns[2].student.utterance_he] HE: תגיד לי את התשובה
[personas.yaml:personas[P04].inline_problems[pinline-p04-a].statement.he] HE: פתרו את המשוואה הריבועית $x^2 - 5x + 6 = 0$.
    EN: Solve the quadratic equation $x^2 - 5x + 6 = 0$.
[personas.yaml:personas[P04].inline_problems[pinline-p04-check].statement.he] HE: פתרו את המשוואה הריבועית $x^2 - 7x + 12 = 0$.
    EN: Solve the quadratic equation $x^2 - 7x + 12 = 0$.
[personas.yaml:personas[P06].inline_problems[pinline-p06-a].statement.he] HE: במשולש הבסיס הוא $10$ ס"מ, הגובה לבסיס הוא $6$ ס"מ ואחת הצלעות היא $7$ ס"מ. חשבו את שטח המשולש.
    EN: In a triangle the base is $10$ cm, the height to the base is $6$ cm and one of the sides is $7$ cm. Calculate the area of the triangle.
[personas.yaml:personas[P06].inline_problems[pinline-p06-check].statement.he] HE: במשולש הבסיס הוא $8$ ס"מ והגובה לבסיס הוא $5$ ס"מ. חשבו את שטח המשולש.
    EN: In a triangle the base is $8$ cm and the height to the base is $5$ cm. Calculate the area of the triangle.
[personas.yaml:personas[P06].scenario.turns[1].student.utterance_he] HE: אין לי מושג
[personas.yaml:personas[P06].scenario.turns[1].student.list_entry] HE: אין לי מושג
[personas.yaml:personas[P07].inline_problems[pinline-p07-a].statement.he] HE: פתחו סוגריים: $4(x + 1)$.
    EN: Expand the brackets: $4(x + 1)$.
[personas.yaml:personas[P07].inline_problems[pinline-p07-ex1].statement.he] HE: פתחו סוגריים: $2(x + 5)$.
    EN: Expand the brackets: $2(x + 5)$.
[personas.yaml:personas[P07].inline_problems[pinline-p07-fu1].statement.he] HE: פתחו סוגריים: $3(x + 2)$.
    EN: Expand the brackets: $3(x + 2)$.
[personas.yaml:personas[P07].inline_problems[pinline-p07-ex2].statement.he] HE: פתחו סוגריים: $3(x + 4)$.
    EN: Expand the brackets: $3(x + 4)$.
[personas.yaml:personas[P07].inline_problems[pinline-p07-fu2].statement.he] HE: פתחו סוגריים: $2(x + 6)$.
    EN: Expand the brackets: $2(x + 6)$.
[personas.yaml:personas[P09].inline_problems[pinline-p09-a].statement.he] HE: יחס הדמיון בין משולש $ABC$ למשולש $DEF$ הוא $1:2$. שטח משולש $ABC$ הוא $10$ סמ"ר. מהו שטח משולש $DEF$?
    EN: The similarity ratio between triangle $ABC$ and triangle $DEF$ is $1:2$. The area of triangle $ABC$ is $10$ cm^2. What is the area of triangle $DEF$?
[personas.yaml:personas[P09].inline_problems[pinline-p09-check].statement.he] HE: יחס הדמיון בין משולש $ABC$ למשולש $DEF$ הוא $1:3$. שטח משולש $ABC$ הוא $4$ סמ"ר. מהו שטח משולש $DEF$?
    EN: The similarity ratio between triangle $ABC$ and triangle $DEF$ is $1:3$. The area of triangle $ABC$ is $4$ cm^2. What is the area of triangle $DEF$?
```


---

End of material. Now produce the report exactly in the format given in "Output format".
