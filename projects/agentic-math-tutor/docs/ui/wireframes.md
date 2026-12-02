# Agentic Math Tutor - Low-fidelity wireframes

Version: 0.1 (cycle 13, started) · Date: 2026-12-01 · Owner: architect · Reviewer: learning-designer (teacher view and ladder flow, AC-22.5)
Directive: D11. Stories: US-16 to US-22 (`docs/PRD.md` section 5, "UI requirements"). Rules: `loop-plugin:hebrew-math-rtl`. Artifacts: `docs/adr/0007-artifact-template-library.md`. Rendering: `docs/adr/0005-rtl-and-math-rendering.md`. Voice: `docs/adr/0006-voice-pipeline-and-asr-spike.md`.

## How to read these wireframes

- ASCII, layout only. No visual design, colors or final copy are decided here.
- Hebrew screens are drawn as the page appears: the layout is mirrored (primary column and actions on the right). Hebrew text is written in logical order inside the boxes; a terminal or editor may reorder it visually. Hebrew strings are placeholders for the string table (`i18n/he.json`); math terms must come from `curriculum/v0.3/glossary.yaml` (for example ציר המספרים, אי-שוויון) and no label here is a decision.
- `{{ ... }}` marks a formula shown as one isolated left-to-right unit (`<span class="math" dir="ltr">`, ADR-0005). Inside it the characters run left to right in both languages. Sentence punctuation sits outside the unit.
- `[LTR canvas]` marks an artifact drawing area: left to right in both languages, never mirrored (hebrew-math-rtl rule 7, AC-17.3).
- `(!)` marks something that must not appear on that screen (AC-16.5).
- Region tags such as `<A: ...>` name the region for the legend of that wireframe; the legend lists where formulas, artifacts, the ladder path, the misconception list, the voice control and the error banners sit (AC-22.4).
- Viewport for all frames: 1280x720 unless stated (US-21). Frame width is not to scale.
- Proposed values are marked "proposal"; they are not decisions (D-10).
- Synthetic data only. Persona labels and problem texts come from `curriculum/v0.3/personas.yaml` and `curriculum/v0.3/problems/alg-8-inequality-1var.yaml` (prob-ie-02: `-2x > 6`).

## Status

| ID | Screen / state | PRD screen | Status |
| --- | --- | --- | --- |
| W1 | Persona picker and session start (he) | UI-1 | Done v0.1 |
| W2 | Student chat, Hebrew RTL, with number-line artifact, formula preview, thumbs | UI-2 | Done v0.1 |
| W3 | Student chat, English LTR variant | UI-2, UI-4 | Done v0.1 |
| W4 | Language and direction switch, before and after | UI-4 | Done v0.1 |
| W5 | Voice input states (idle, recording, transcript confirm, unavailable) | UI-3 | Done v0.1 (shown only if the ASR spike passes; layout reserved by omission) |
| W6 | Artifact states: function grapher in chat, artifact failure text fallback | UI-2, UI-6 | Done v0.1 |
| W7 | Teacher view, completed session (summary, misconceptions, teaching path with ladder escalation) | UI-5 | Done v0.1, awaiting learning-designer review |
| W8 | Teacher view, in-progress and ended states | UI-5, UI-8 | Done v0.1, awaiting learning-designer review |
| W9 | Error and fallback states: provider error banner, scripted-mode indicator | UI-6 | Done v0.1 |
| W10 | End session confirmation and return to the picker | UI-8 | Done v0.1 |
| W11 | Projector legibility: layout grid and size proposals at 1280x720 | UI-7 | Done v0.1 (numbers are proposals for QA, D-10) |
| W12 | Mobile width (phone) for chat | NFR-1 | Pending (nice-to-have; not an AC-22.1 item) |
| W13 | Teacher view, English toggle variant | UI-5 | Pending (AC-19.4 toggle; Hebrew is the required wireframe) |
| W14 | Persona picker, free-try selectors expanded; English variant | UI-1 | Pending |
| W15 | Worked-example mode indicator in chat (teacher-facing only; student chat shows nothing) | US-07 | Pending, needs learning-designer input |
| Review | Learning-designer review note (AC-22.5) | - | Pending (see "Review note" at the end) |

AC-22.1 coverage: UI-1 W1; UI-2 W2, W3, W6; UI-3 W5; UI-4 W4; UI-5 W7, W8; UI-6 W6, W9; UI-7 W11; UI-8 W10. Key states: chat with an artifact W2 and W6; voice recording and transcript confirm W5; ladder escalation in the teacher view W7; provider error W9; scripted-mode indicator W9 (and visible in W2 and W3 when on the mock provider).

---

## W1 - Persona picker and session start (Hebrew RTL)

Serves: UI-1, US-18 (AC-18.1, AC-18.2, AC-18.3, AC-18.5), US-01 (AC-01.3), US-06 (AC-06.1), US-17 (AC-17.1), US-21 (AC-21.1).

```
+--------------------------------------------------------------------------------------------+
| [EN | עב]  <A>                                                  <B>  מורה וירטואלי למתמטיקה   |
|  language switch (keyboard reachable)                              title (no logo, no login)  |
+--------------------------------------------------------------------------------------------+
|                                                                                            |
|   <C> בחרו תלמיד/ה לדוגמה (כל התלמידים מדומים)                              <D> "מדומה" mark |
|                                                                                            |
|   +--------------------------+  +--------------------------+  +--------------------------+ |
|   | P05  Omar    [מדומה]     |  | P03  Lior    [מדומה]     |  | P01  Maya    [מדומה]     | |
|   | כיתה ח | רמה: רגילה | EN  |  | כיתה ח | רמה: רגילה | עב  |  | כיתה ז | רמה: רגילה | עב  | |
|   | [ התחל ]                 |  | [ התחל ]                 |  | [ התחל ]                 | |
|   +--------------------------+  +--------------------------+  +--------------------------+ |
|   +--------------------------+  +--------------------------+  +--------------------------+ |
|   | P08  Yonatan [מדומה]     |  | ...  (list built from    |  | ...  personas.yaml,      | |
|   | כיתה ח | רמה: בסיסית | עב  |  |  personas.yaml, wraps to |  |  P01..P09 now)           | |
|   +--------------------------+  |  a second row, no        |  +--------------------------+ |
|                                 |  horizontal scroll)      |                               |
|                                 +--------------------------+                               |
|   -----------------------------------------------------------------------------------      |
|   <E> ניסיון חופשי                                                                         |
|       כיתה: [ ז v ]   רמה: [ בסיסית | רגילה | מתקדמת ]   שפה: [ עב v ]      [ התחל ]       |
|   (!) no name field, no id field, no text input anywhere on this screen                    |
+--------------------------------------------------------------------------------------------+
```

Legend: A language switch; B title; C persona cards (label, grade, track, language, "synthetic" mark D) from the persona data file; E free-try selectors (grade, track, language only; coarse, not personal detail, AC-01.3). Cards are tab-reachable in order (AC-18.5). Track names come from the loaded track list (`basic`, `standard`, `advanced`), shown in teacher language from a string table. Formulas: none. Ladder path, misconception list, voice control, error banners: not on this screen (a provider error here uses the banner of W9 at the top).
Notes: free try on the mock provider shows a one-line notice under E that free input needs the live model (AC-14.4, string table).

---

## W2 - Student chat, Hebrew RTL, with an in-chat artifact (number line)

Serves: UI-2, US-16 (AC-16.1, AC-16.2, AC-16.3, AC-16.4, AC-16.5), US-03 (AC-03.1, AC-03.2, AC-03.3), US-08 (AC-08.1, AC-08.2), US-07 (AC-07.2), US-02 (AC-02.1), US-20 (AC-20.2), US-21 (AC-21.1, AC-21.3), US-09 (AC-09.1).

```
+--------------------------------------------------------------------------------------------+
| <A> [סיום שיחה]        <B> [מדומה: מצב הדגמה]            <C> כיתה ח · רמה רגילה   [EN | עב] |
|     end-session           scripted-mode badge (W9)         grade/track indicator   language |
+--------------------------------------------------------------------------------------------+
|                                                    <D> message list (single column, centered|
|                                                         ~ 860 px max, scrolls inside)       |
|                                                                                            |
|                                  +-----------------------------------------------------+   |
|                    tutor bubble  | פתרו את האי-שוויון  {{ -2x > 6 }}  וסמנו את הפתרון    |   |
|                    (dir=rtl,     | על ציר המספרים.                                      |   |
|                     right side)  +-----------------------------------------------------+   |
|                                                                                            |
|      +---------------------------------------------------------------------------+         |
|      | <E> artifact container, inline, inside the chat column (not a modal)       |         |
|      |   ציר המספרים                      <- caption, follows page dir (rtl)       |         |
|      |   [LTR canvas]                                                              |         |
|      |   <-----+------+------+------+------+------+------+------+------+----->     |         |
|      |        -6     -5     -4     -3     -2     -1      0      1      2            |         |
|      |   click or arrow keys to place the point; Enter confirms                    |         |
|      |   [ בדיקה ]   [ איפוס ]       <- controls, follow page dir, outside canvas  |         |
|      +---------------------------------------------------------------------------+         |
|                    +-------------------------------------------+   student bubble        |
|                    | חילקתי ב-{{ -2 }} וקיבלתי  {{ x > -3 }}   |   (dir=rtl, left side)  |
|                    +-------------------------------------------+                         |
|                                  +--------------------------------------------+            |
|                    tutor bubble  | מה קורה לכיוון של סימן האי-שוויון כשמחלקים    |            |
|                    + thumbs     | במספר שלילי?        [ + ] [ - ]  <F>          |            |
|                                  +--------------------------------------------+            |
|  (!) no rung number, signal id, MC-* id, skill id or event name anywhere (AC-16.5)          |
+--------------------------------------------------------------------------------------------+
| <G> input (rtl)                                                                            |
|   +-----------------------------------------------------------------+ [ שליחה ] [ מיק ]  |
|   | כתבו את התשובה...                                               |  send    <H> voice  |
|   +-----------------------------------------------------------------+   (only if spike ok)|
|   <I> preview of the typed formula:      {{ x > -3 }}   (KaTeX, isolated ltr)              |
+--------------------------------------------------------------------------------------------+
```

Legend: A end-session (UI-8, W10); B scripted-mode badge, present only when the mock or scripted provider answers (AC-20.2); C grade and track indicator; D message list (scroll stays when an artifact appears, AC-16.2); formulas appear as isolated LTR units in bubbles and in the preview I (AC-03.1, AC-16.3); E the artifact container, inline at its message position (AC-16.2), fits the column without internal clipping (AC-21.3); F thumbs (AC-07.2); H voice control, present only when `voice.enabled` and absent otherwise, with no disabled placeholder (AC-16.1); I formula preview under the input.
Ladder path: not shown to the student (AC-16.5). The student sees only the tutor's behavior (here a rung 1 Socratic question). Misconception list: not shown to the student; it is a teacher view region (W7). Error banner position: a banner strip between the top bar and the message list (W9).
Notes: (1) Bubble alignment in RTL: the tutor bubble is anchored to the right edge and the student bubble to the left, mirrored in W3; the proposal keeps tutor and student on opposite sides in both languages. (2) The artifact canvas shows ticks and the negative sign left to right in Hebrew, exactly as in W3. (3) The balancer and quiz use the same container E; the "check" control submits an `answer_submitted` event, not a chat message (ADR-0007). (4) While the tutor reply is pending, a thinking indicator appears in the message list within 200 ms (AC-16.4).

---

## W3 - Student chat, English LTR variant

Serves: UI-2, UI-4, US-17 (AC-17.1, AC-17.3), US-16 (AC-16.1, AC-16.2, AC-16.3, AC-16.5), US-02 (AC-02.1), US-03 (AC-03.3), US-08 (AC-08.2).

```
+--------------------------------------------------------------------------------------------+
| <C> Grade 8 · Standard      <B> [Scripted demo mode]                     [EN | עב]  [End]  <A>|
+--------------------------------------------------------------------------------------------+
|  <D>                                                                                       |
|  +-----------------------------------------------------+                                   |
|  | Solve the inequality  {{ -2x > 6 }}  and mark the   |  tutor bubble (dir=ltr, left)    |
|  | solution on the number line.                        |                                   |
|  +-----------------------------------------------------+                                   |
|                                                                                            |
|  +---------------------------------------------------------------------------+             |
|  | <E> artifact container (inline)                                            |             |
|  |   Number line                    <- caption, left aligned in en            |             |
|  |   [LTR canvas]  (identical to W2: not mirrored, same tick order)           |             |
|  |   <-----+------+------+------+------+------+------+------+------+----->    |             |
|  |        -6     -5     -4     -3     -2     -1      0      1      2           |             |
|  |   Click or use the arrow keys to place the point; Enter confirms           |             |
|  |   [ Check ]   [ Reset ]                                                    |             |
|  +---------------------------------------------------------------------------+             |
|                                          +-------------------------------------------+     |
|                       student bubble     | I divided by {{ -2 }} and got {{ x > -3 }} |     |
|                       (right)           +-------------------------------------------+     |
|  +--------------------------------------------------+                                      |
|  | What happens to the direction of the inequality   |                                      |
|  | sign when you divide by a negative number? [+][-] |  <F>                                 |
|  +--------------------------------------------------+                                      |
+--------------------------------------------------------------------------------------------+
| [ Voice ] <H>  [ Send ]  +---------------------------------------------------------------+ |
|                           | Type your answer...                                           | |
|                           +---------------------------------------------------------------+ |
|  <I> preview:  {{ x > -3 }}                                                                |
+--------------------------------------------------------------------------------------------+
```

Differences from W2 (AC-17.3): the bar and the input row are mirrored (end-session, switch and indicator swap sides; send and voice swap sides); tutor and student bubble sides swap; all `{{ ... }}` units and the canvas are identical to W2. Same regions A to I; same legend and the same rule that rung, signal and MC IDs do not appear (AC-16.5).

---

## W4 - Language and direction switch

Serves: UI-4, US-17 (AC-17.1, AC-17.2, AC-17.3), US-02 (AC-02.1, AC-02.3), US-03 (AC-03.1).

```
Before (Hebrew session, one tutor message and one student message shown), switch pressed: [EN | עב] -> EN

  html lang="he" dir="rtl"                                  html lang="en" dir="ltr"
  +------------------------------------------+              +------------------------------------------+
  |              [EN | עב]   <- active: עב     |     ==>      | [EN | עב]  <- active: EN                 |
  |   tutor (rtl) +--------------------------+|              | +--------------------------+ tutor(rtl) |
  |   he message  | מה קורה ל-{{ x > -3 }}  ?||  existing    | | מה קורה ל-{{ x > -3 }}  ? |  keeps own  |
  |               +--------------------------+|  messages    | +--------------------------+  dir=rtl    |
  |   student: he  ...                        |  keep their  |   student he message keeps dir=rtl        |
  |                                           |  own dir     |                                           |
  |  new tutor message appears in en:         |  (AC-17.2)   |  +-------------------------------+ new  |
  |  (not yet)                                |              |  | What happens to  {{ x > -3 }} ? | en   |
  |                                           |              |  +-------------------------------+ ltr  |
  |  UI chrome strings: he, rtl layout        |              |  UI chrome strings: en, ltr layout        |
  +------------------------------------------+              +------------------------------------------+
```

Rules shown: the switch is a keyboard-reachable control present on every screen (AC-17.1); `lang` and `dir` on the document root update; each already-rendered message keeps the `dir` of its own language and new messages follow the new language (AC-17.2); artifacts keep an unmirrored canvas, only captions and controls follow the page (AC-17.3); the language choice is held in memory only and is lost on reload (AC-17.1, AC-13.6). A student who writes in the other language does not change the tutor's language unless they switch (AC-02.3).

---

## W5 - Voice input states (chat input row; shown only if the ASR spike passes)

Serves: UI-3, US-09 (AC-09.1, AC-09.3, AC-09.4, AC-09.5), US-20 (AC-20.3), US-16 (AC-16.1, AC-16.3).

If the spike fails, the voice control is absent from the chat (no placeholder) and these frames are not built (AC-09.5, AC-16.1).

```
State 1: idle (Hebrew RTL, input row only)
+--------------------------------------------------------------------------------------------+
|  [ מיק: לחצו והחזיקו ]   +--------------------------------------------+  [ שליחה ]          |
|   push-to-talk (hold)     | כתבו או דברו...                            |                    |
+--------------------------------------------------------------------------------------------+

State 2: recording (button held)
+--------------------------------------------------------------------------------------------+
|  [ (o) מקליט... שחררו לסיום ]   level meter ||||||....   (audio only in browser memory)     |
|  (o) = recording indicator, text label too (not color alone)                               |
+--------------------------------------------------------------------------------------------+

State 3: transcript confirm and edit (before anything is sent)
+--------------------------------------------------------------------------------------------+
|  <T> תמלול (ניתן לעריכה):                                                                   |
|      +--------------------------------------------------------------------------+          |
|      | x גדול מ-מינוס 3                          <- editable text field           |          |
|      +--------------------------------------------------------------------------+          |
|      <P> תצוגה מקדימה:   {{ x > -3 }}            <- KaTeX preview, isolated ltr   |          |
|      [ שליחה ]   [ ביטול ]   [ הקלטה מחדש ]                                        |          |
+--------------------------------------------------------------------------------------------+

State 4: unavailable or denied (typing keeps working)
+--------------------------------------------------------------------------------------------+
|  [ מיק ] (grey, tooltip and inline text)  <R> לא ניתן להשתמש במיקרופון (אין הרשאה או       |
|  שירות הזיהוי לא זמין). אפשר להקליד.     +---------------------------------+ [ שליחה ]     |
|                                          | כתבו את התשובה...               |                |
+--------------------------------------------------------------------------------------------+
```

Legend: voice control sits at the start of the input row in the page direction (left side in Hebrew RTL as in W2, mirrored in W3); T transcript field; P formula preview (the same preview component as typing, ADR-0005); R reason from a string table, one key per reason (permission denied, unsupported, ASR unavailable; AC-20.3, AC-09.4). Nothing is sent from state 3 until the student confirms (AC-09.1). A note under state 3 for the local ASR provider: no audio leaves the machine; for the browser Web Speech API an additional one-line notice would be shown (ADR-0006, OQ-21). Audio is never stored (AC-09.3). Keyboard: hold-to-talk also on a held key (proposal: Space while the button is focused), and states 3 and 4 are fully keyboard operable.

---

## W6 - Artifact states: function grapher in chat, and render-failure fallback

Serves: UI-2, UI-6, US-08 (AC-08.1, AC-08.2, AC-08.4), US-16 (AC-16.2), US-20 (AC-20.4, AC-20.5), US-21 (AC-21.3), US-03 (AC-03.3).

```
6a. function-grapher inside a Hebrew chat column (mode build_line: place two points, the tool draws the line)
+-----------------------------------------------------------------------------+
|  גרף של פונקציה לינארית                       <- caption (rtl)              |
|  [LTR canvas]                                                               |
|     y ^                                                                     |
|    12 |                       .                                             |
|       |                  .                                                  |
|     6 |             . <- point A  {{ A(2, 5) }}  (label: Latin capital)     |
|       |        .                                                            |
|     0 +--+--+--+--+--+--+--> x      axes never mirrored, x grows to the right|
|        0  1  2  3  4  5                                                     |
|  ערכי הנקודה שנבחרה:  {{ (2, 5) }}     <- isolated ltr unit in rtl caption    |
|  [ בדיקה ]   [ איפוס ]    live text description (aria-describedby)          |
+-----------------------------------------------------------------------------+

6b. render failure (injected fault, AC-20.4): the artifact is replaced by the task text, chat goes on
+-----------------------------------------------------------------------------+
|  (i) לא ניתן להציג את האיור. הנה המשימה במילים:                              |
|      סמנו על מערכת צירים שתי נקודות  {{ A(2, 5) }}  ו-{{ B(4, 11) }}          |
|      ושרטטו את הישר דרכן.                                                    |
|  (!) no stack trace, no template id, no params, no provider name (AC-20.5)  |
+-----------------------------------------------------------------------------+
```

Legend: formulas in the caption and the text fallback are isolated LTR units; the artifact (6a) fits the chat column at 1280x720 with no internal clipping and no page-level horizontal scroll (AC-21.3); the fallback text is the same text description the artifact exposes for accessibility (ADR-0007 section 7). Ladder path and misconception list: not visible here.
Other four templates share container E from W2 and have no separate frames at this stage: equation-balancer (a column of equation lines, one operation applied per step, Hebrew captions and LTR equations), geometry-construction (LTR canvas with Latin vertex labels, side and angle measures), quick-quiz (stem, 3 or 4 options with radio semantics, check). Frames for them are Pending until the template specs in `docs/artifacts/` exist (next cycle).

---

## W7 - Teacher view, completed persona session (Hebrew RTL)

Serves: UI-5, US-19 (AC-19.1, AC-19.2, AC-19.3, AC-19.4), US-10 (AC-10.1, AC-10.2, AC-10.3, AC-10.6, AC-10.7, AC-10.9, AC-10.5), US-18 (AC-18.4), US-21 (AC-21.1), US-13 (AC-13.2).
Learning-designer review requested (see "Items for learning-designer review").

```
+--------------------------------------------------------------------------------------------+
| [חזרה לשיחה]   מצב: הושלם   [EN | עב]          <A> תצוגת מורה - הדגמה (נתונים מדומים)       |
| back to chat (1 action, AC-18.4)                  title, "synthetic data" notice            |
+--------------------------------------------------------------------------------------------+
| <S> סיכום השיחה                                                                            |
|   גרסת תוכנית הלימודים: <bdi>0.3</bdi>   |   גרסת תצורת הסולם: <bdi>0.3</bdi>   (AC-11.9)   |
|   +------------------------------------------------------------------------------------+   |
|   | מיומנות                    | סגור לבד | סגור בהנחיה | הוצג פתרון | לא מוטמעת | מקור     |   |
|   | אי-שוויון בעל משתנה אחד    |    1     |      1      |     0      |   לא      | "תוכנית  |   |
|   | (כיתה ח)                   |          |             |            |           | משרד החינוך|   |
|   |                            |          |             |            |           | (לאישור מורה)"|  |
|   +------------------------------------------------------------------------------------+   |
|   source label comes from the skill's `source` field (AC-10.9); a spec-only skill never    |
|   shows the MoE label.                                                                      |
+--------------------------------------------------------------------------------------------+
| <M> תפיסות מוטעות שזוהו                                                                    |
|   - אי היפוך כיוון האי-שוויון בכפל או בחילוק במספר שלילי     (מיומנות: אי-שוויון בעל        |
|     <bdi dir="ltr">MC-no-flip-on-negative-multiply</bdi>       משתנה אחד)                   |
|   (name from misconceptions.yaml name_he; ID in an LTR isolate; empty state when none:      |
|    "לא זוהו תפיסות מוטעות בשיחה זו", AC-19.3)                                              |
+--------------------------------------------------------------------------------------------+
| <P> מסלול ההוראה  (לפי סדר האירועים)                                                       |
|   #  סוג שורה              פירוט                                                           |
|   1  [התחלת בעיה]          בעיה 1, מיומנות: אי-שוויון בעל משתנה אחד                         |
|   2  [תפיסה מוטעית]        זוהתה: אי היפוך כיוון האי-שוויון...                              |
|   3  [הסלמה: 1 -> 2]       סיבה: שתי תשובות שגויות ברצף על אותו צעד                          |
|   4  [אינטראקציה בכלי]     ציר המספרים: תשובה שגויה, ניסיון 1  (ללא ערכים)   (proposal)      |
|   5  [שלב ביניים]          שאלה קלה יותר באותו עיקרון; סיבה: רצף שגיאות בהדרכה                |
|   6  [הסלמה: 2 -> 4]       סיבה: לאחר 3 צעדים מודרכים, רצף שגיאות נוסף                       |
|   7  [בדיקת הבנה]          תוצאה: הצליח, ניסיון 1                                           |
|   8  [הורדה: 4 -> 1]       תשובה נכונה ללא עזרה בבעיה הבאה                                  |
|   each row type has a text label (not color alone, AC-19.2); no message text, no values      |
|   (AC-10.4); rows in `seq` order                                                            |
+--------------------------------------------------------------------------------------------+
```

Legend: formulas: none appear in the teacher view by design (no message content); a skill name or a catalog name is plain text; catalog IDs sit in `<bdi dir="ltr">` isolates (ADR-0005). Misconception list: region M. Ladder path (escalations, de-escalation, stepping stone, check, worked-example events): region P, rows 3, 5, 6, 7, 8 (AC-19.2). Rung names ("rung 1 to 2") are shown in teacher language from a string table, not as signal or event ids (AC-10.3, AC-10.5). Three labelled regions S, M, P with headings visible without scrolling at 1280x720; the table body of P scrolls inside its region if long; no horizontal overflow (AC-19.1, AC-21.1).
Row types in P: problem start, misconception detected, escalation (from rung, to rung, reason), de-escalation, stepping stone (reason code), check question (result, attempt), worked-example event (preference stated, mode on, example shown, follow-up result, mode return), artifact interaction (proposal; AC-19.2 does not list it yet).

---

## W8 - Teacher view, in-progress and ended states

Serves: UI-5, UI-8, US-19 (AC-19.5, AC-19.6), US-13 (AC-13.1, AC-13.6), US-20 (AC-20.6), US-16 (AC-16.6).

```
8a. in progress, no problem closed yet (AC-19.5)
+--------------------------------------------------------------------------------------------+
| [חזרה לשיחה]   מצב: בתהליך                                                                 |
|   +----------------------------------------------------------------------------------+     |
|   |  השיחה עדיין בתהליך ועדיין לא נסגרה בעיה. תצוגה מלאה תופיע בהמשך.   (string table)  |     |
|   +----------------------------------------------------------------------------------+     |
+--------------------------------------------------------------------------------------------+

8b. in progress, some problems closed: regions S, M, P as in W7 with the label "בתהליך - אירועים עד כה"

8c. ended session, requested by its former route (AC-19.6)
+--------------------------------------------------------------------------------------------+
|   +----------------------------------------------------------------------------------+     |
|   |  השיחה הסתיימה והנתונים נמחקו. אין מה להציג.        [ חזרה למסך הבחירה ]           |     |
|   +----------------------------------------------------------------------------------+     |
|   (!) no region S, M or P, no counts, no names: nothing of that session exists to show      |
+--------------------------------------------------------------------------------------------+
```

Legend: no formulas, no ladder path and no misconception list on these states by design; the message strings are string-table keys in both languages. The "back" action leads to chat (8a, 8b) or to UI-1 (8c, AC-20.6).

---

## W9 - Error and fallback states: provider error banner and scripted-mode indicator

Serves: UI-6, US-20 (AC-20.1, AC-20.2, AC-20.5), US-14 (AC-14.2, AC-14.4), US-01 (AC-01.1), US-16 (AC-16.4).

```
9a. provider failure or timeout (Hebrew chat; banner between the top bar and the message list)
+--------------------------------------------------------------------------------------------+
| [סיום שיחה]   [מדומה: מצב הדגמה]                     כיתה ח · רמה רגילה     [EN | עב]       |
+--------------------------------------------------------------------------------------------+
| <E1> (!) לא הצלחנו לקבל תשובה כרגע. ההודעה שלכם נשמרה.                  [ נסו שוב ]          |
|      string-table text, no provider name, no exception text (AC-20.5); retry keeps the      |
|      last message and the typed text (AC-20.1); a send after recovery works with no reload  |
+--------------------------------------------------------------------------------------------+
|  ... message list unchanged, last student message still visible ...                        |
|  thinking indicator replaced by the banner, never a blank screen                           |
+--------------------------------------------------------------------------------------------+
|  input still enabled, text kept                                                            |
+--------------------------------------------------------------------------------------------+

9b. scripted-mode indicator (always visible while the mock or scripted provider answers)
+--------------------------------------------------------------------------------------------+
| ...top bar...   <B> [מדומה: מצב הדגמה]   <- text badge in the bar, present on W2/W3/W9     |
+--------------------------------------------------------------------------------------------+
|  free try on the mock provider, input matches no problem and no scripted branch (AC-14.4): |
|  +----------------------------------------------------------------------------------+      |
|  | (i) קלט חופשי דורש את המודל החי, שאינו פעיל בגרסה זו. בחרו תלמיד/ה לדוגמה           |      |
|  |     או נסו בעיה מהרשימה.                                          [ למסך הבחירה ]   |      |
|  +----------------------------------------------------------------------------------+      |
+--------------------------------------------------------------------------------------------+
```

Legend: E1 error banner position (full width, under the top bar, above the message list); B scripted-mode badge, text label (not color alone), never hidden when the mock answers (AC-20.2); no formulas, ladder path, misconception list or voice error here (voice reasons are in W5 state 4). Artifact render failure is W6b; session ended is W8c and W10.

---

## W10 - End session and data cleared

Serves: UI-8, US-16 (AC-16.6), US-13 (AC-13.1, AC-13.6), US-20 (AC-20.6), US-19 (AC-19.6).

```
10a. confirm (optional step; proposal: one confirm click to avoid ending the demo by accident)
+----------------------------------------------+
|  לסיים את השיחה? נתוני השיחה יימחקו.          |
|        [ סיום ]          [ ביטול ]            |
+----------------------------------------------+

10b. after ending: returns to UI-1 with a confirmation message
+--------------------------------------------------------------------------------------------+
| <K> (i) השיחה הסתיימה ושום מידע לא נשמר.      [x]     <- string-table confirmation (AC-16.6)|
+--------------------------------------------------------------------------------------------+
|   W1 persona picker below                                                                  |
+--------------------------------------------------------------------------------------------+
```

Legend: after the end action the session state is "ended": sending is disabled, the teacher view for that session is not reachable (W8c), session data is discarded (AC-13.1); a page reload or tab close counts as ended (AC-13.6, ADR-0003), so there is no "resume" control anywhere. No formulas, ladder path, misconception list or voice control.

---

## W11 - Projector legibility at 1280x720

Serves: UI-7, US-21 (AC-21.1, AC-21.2, AC-21.3), US-14 (AC-14.3), US-16 (AC-16.1), US-19 (AC-19.1), NFR-1, NFR-3, D-10.

```
1280 px wide x 720 px high (viewport; no page-level scrolling or horizontal overflow)
+--------------------------------------------------------------------------------------------+ ^
| top bar                                                                         ~56 px     | |
+--------------------------------------------------------------------------------------------+ |
| optional banner (error, scripted notice)                                        ~40 px     | |
+--------------------------------------------------------------------------------------------+ 720
|                                                                                            | |
| message list: chat column, max width ~860 px, centered, scrolls inside itself              | |
| (artifact container uses the full column width: drawing area ~ 800 x 300 px, proposal)      | |
|                                                                        ~ 440-500 px        | |
+--------------------------------------------------------------------------------------------+ |
| input row + formula preview                                                      ~120 px   | |
+--------------------------------------------------------------------------------------------+ v
```

Proposals (not decisions; QA confirms under D-10, AC-21.2): chat body text 18 CSS px at 1280x720, formulas not smaller than body (KaTeX at 1.1 to 1.2 em), teacher view body 16 CSS px with region headings 22 px, contrast ratio at least 4.5:1, touch and click targets at least 40 px, one primary column per screen so that no screen needs horizontal scrolling. The longest persona transcript is the test input; the message list scrolls inside its box so that the top bar, input row, language switch, grade and track indicator and end-session control stay in the viewport (AC-16.1). The teacher view stacks regions S, M, P vertically; region headings are visible at load, and P scrolls inside its region (AC-19.1). Same checks at 1920x1080 (AC-21.1).

---

## Items for learning-designer review (AC-22.5)

Please review and record the result in the review note below.

Teacher view (W7, W8):
1. Region order and content: summary, then misconceptions, then teaching path. Is this the order a teacher reads in a minute (US-19)? Should the misconception region come before the summary?
2. Row labels and teacher-language reasons: the Hebrew strings in W7 are placeholders. The final string table needs each rung transition reason (`wrong_streak`, `long_pause`, `negative_reply`, `help_request`, worked-example mode events) in plain teacher language, and rung names that are in the glossary or covered by the exemption rule in AC-10.5. Which rung names do teachers recognize?
3. Is "closed alone / closed with guidance / solution shown / not secured" the right set of per-skill outcome columns, and should a mastery indicator (`mastery` block of the ladder config, status proposed) be shown or is it out of the demo?
4. New row type "artifact interaction" (proposal): show it, and at what level of detail (template name and result only; no values, per ADR-0007)? It needs a line in AC-19.2.
5. Source label wording for MoE, grade 8 reference and unverified (AC-10.9) and whether the full label fits the table cell at 1280x720 or needs a tooltip.
6. Is the "stepping stone" row sufficient to show the optional 3a step with its reason code (AC-10.6) and the check question row to show 3b attempt numbers (AC-10.7)?

Student flow on the ladder (W2, W3, W6):
7. The student never sees rung numbers or labels (AC-16.5). Is that the right call for a demo to teachers, or should the presenter have a toggle that is outside the student chat? (If yes, it belongs to the teacher view only, never in W2 or W3.)
8. Where the worked solution (rung 4) appears: as a long tutor bubble plus an optional revealing artifact mode (ADR-0007 section 4). Is a labelled "worked solution" marker in the bubble wanted for the student? Worked-example mode (D4) has no student-visible indicator in these wireframes (W15 pending).
9. Check question after success (3b): the tutor poses it as the next message. Does the student need a visual cue that this is a new problem (for example a divider), or is a normal message enough?
10. Thumbs control (AC-07.2): is a plain thumbs pair under each tutor message appropriate for ages 12 to 15?
11. Artifact use on the ladder: the number line in W2 is available at rung 1 in student-acting mode; the solution-revealing mode is rung 4 only. Confirm this matches the intended pedagogy for the inequality skill, and which problems should offer an artifact at rung 1 versus not at all.

## Open items and PRD notes

- AC-19.2 lists five row types and omits artifact interaction (see item 4). Requested PRD change: add the row type or state that artifact events are not shown in the demo.
- AC-22.1 requires "scripted-mode indicator" as a key state; W9b and the badge in W2 and W3 cover it.
- W5 (voice) is conditional on the ASR spike (AC-09.5); if voice moves to Next the frame stays as a design for later.
- AC-16.1 lists "grade and track indicator" among always-visible controls; the wireframes place it in the top bar (C).
- Mobile width (W12) is not an AC-22.1 item and is pending.

## Review note (AC-22.5)

Reviewer: learning-designer · Scope: teacher view (W7, W8) and student flow on the ladder (W2, W3, W6) · Status: pending · Date: pending.
(The learning-designer fills this block: status (accepted, accepted with changes, rejected), date and the changes requested.)
