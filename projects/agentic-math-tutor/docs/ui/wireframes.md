# Agentic Math Tutor - Low-fidelity wireframes

Version: 0.4 (cycle 19: AI disclosure strip J in W2 and W3, W8 trial notice wording "שיחת ניסיון - שום מידע לא נשמר", "שיחה" and never "סשן" in Hebrew text, curriculum paths repointed to v0.5; v0.3, cycle 15: voice control position, W7 and W15 changes from the learning-designer review; W12-W16 added in cycle 14; started cycle 13) · Date: 2026-12-01 · Owner: architect · Reviewer: learning-designer (teacher view and ladder flow, AC-22.5)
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
| W2 | Student chat, Hebrew RTL, with number-line artifact, formula preview, thumbs | UI-2 | Done v0.4 (v0.3: voice control moved to the end of the input row; v0.4: AI disclosure strip J) |
| W3 | Student chat, English LTR variant | UI-2, UI-4 | Done v0.2 (AI disclosure strip J) |
| W4 | Language and direction switch, before and after | UI-4 | Done v0.1 |
| W5 | Voice input states (idle, recording, transcript confirm, unavailable) | UI-3 | Done v0.3 (nice-to-have, AC-09.5; not in the MVP build; design for later) |
| W6 | Artifact states: function grapher in chat, artifact failure text fallback | UI-2, UI-6 | Done v0.1 |
| W7 | Teacher view, completed session (summary, misconceptions, teaching path with ladder escalation) | UI-5 | Done v0.3 (review F-1 to F-6, F-8, F-9 applied; sample is P05) |
| W8 | Teacher view, in-progress and ended states | UI-5, UI-8 | Done v0.2 (free-try notice wording `trialNotice`, human-confirmed); learning-designer review applied |
| W9 | Error and fallback states: provider error banner, scripted-mode indicator | UI-6 | Done v0.1 |
| W10 | End session confirmation and return to the picker | UI-8 | Done v0.1 |
| W11 | Projector legibility: layout grid and size proposals at 1280x720 | UI-7 | Done v0.1 (numbers are proposals for QA, D-10) |
| W12 | Mobile width (360 px) for chat | NFR-1 | Done v0.2 (nice-to-have; not an AC-22.1 item) |
| W13 | Teacher view, English toggle variant | UI-5 | Done v0.2 |
| W14 | Persona picker, free-try selectors expanded; English variant | UI-1 | Done v0.2 |
| W15 | Worked-example mode: student chat shows nothing, teacher-view rows | US-07 | Done v0.3 (open points resolved by review F-10) |
| W16 | Template frames: quick-quiz, equation-balancer, geometry-construction | UI-2 | Done v0.2 (with W6 covers all five templates) |
| Review | Learning-designer review note (AC-22.5) | - | Landed 2026-12-02: accepted with changes; resolution table in "Resolution of review comments" at the end |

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
| <J> (i) זהו מורה וירטואלי המופעל על ידי בינה מלאכותית, לא אדם. הוא עלול לטעות, ולכן אם       |
|     משהו לא נראה לכם הגיוני אפשר לשאול אותו שוב או לשאול מורה.                              |
|     [מצב הדגמה בלבד: בגרסת ההדגמה הזאת התשובות כתובות מראש ואינן נוצרות בזמן אמת.]           |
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
|   [ מיק ] [ שליחה ]  +-----------------------------------------------------------------+   |
|   <H> voice   send    | כתבו את התשובה...                                               |   |
|   (nice-to-have)      +-----------------------------------------------------------------+   |
|   <I> preview of the typed formula:      {{ x > -3 }}   (KaTeX, isolated ltr)              |
+--------------------------------------------------------------------------------------------+
```

Legend: A end-session (UI-8, W10); B scripted-mode badge, present only when the mock or scripted provider answers (AC-20.2); C grade and track indicator; D message list (scroll stays when an artifact appears, AC-16.2); formulas appear as isolated LTR units in bubbles and in the preview I (AC-03.1, AC-16.3); E the artifact container, inline at its message position (AC-16.2), fits the column without internal clipping (AC-21.3); F thumbs (AC-07.2); H voice control (nice-to-have, AC-09.5; not in the MVP build), at the end of the input row in the page direction (the left end in Hebrew RTL, the right end in English LTR): the primary row is always input then send, so the input and the send button sit in the same place whether voice exists or not and nothing shifts when it is absent; present only when `voice.enabled`, absent otherwise with no disabled placeholder (AC-16.1); I formula preview under the input; J the AI disclosure notice (string keys `aiDisclosure`, shown always, and `aiDisclosureScripted`, the bracketed second line, shown only while the mock or scripted provider answers, the same condition as B). J is a persistent strip between the top bar and the message list: it states that the tutor is an AI and not a person and may make mistakes, uses plain text with no math, follows the page `dir` and `lang` (rule 1 of `hebrew-math-rtl`), cannot be dismissed in the demo, and holds a fixed string with no student text, counts or ids. Wording human-confirmed (Q-AI-DISCLOSURE, 2026-12-04; `verified: human`). If the banner W9a is also shown, J stays above it.
Ladder path: not shown to the student (AC-16.5). The student sees only the tutor's behavior (here a rung 1 Socratic question). Misconception list: not shown to the student; it is a teacher view region (W7). Error banner position: a banner strip between the top bar and the message list (W9).
Notes: (1) Bubble alignment in RTL: the tutor bubble is anchored to the right edge and the student bubble to the left, mirrored in W3; the proposal keeps tutor and student on opposite sides in both languages. (2) The artifact canvas shows ticks and the negative sign left to right in Hebrew, exactly as in W3. (3) The balancer and quiz use the same container E; the "check" control submits an `answer_submitted` event, not a chat message (ADR-0007). (4) While the tutor reply is pending, a thinking indicator appears in the message list within 200 ms (AC-16.4).

---

## W3 - Student chat, English LTR variant

Serves: UI-2, UI-4, US-17 (AC-17.1, AC-17.3), US-16 (AC-16.1, AC-16.2, AC-16.3, AC-16.5), US-02 (AC-02.1), US-03 (AC-03.3), US-08 (AC-08.2).

```
+--------------------------------------------------------------------------------------------+
| <C> Grade 8 · Standard      <B> [Scripted demo mode]                     [EN | עב]  [End]  <A>|
+--------------------------------------------------------------------------------------------+
| <J> (i) This is a virtual tutor powered by artificial intelligence, not a person. It can   |
|     make mistakes, so if something does not look right, ask it again or ask a teacher.     |
|     [Scripted mode only: In this demo version the replies are written in advance and are   |
|     not generated live.]                                                                   |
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

Differences from W2 (AC-17.3): the bar and the input row are mirrored (end-session, switch and indicator swap sides; the whole row mirrors, with voice staying at the end of the row); tutor and student bubble sides swap; all `{{ ... }}` units and the canvas are identical to W2. Same regions A to J (J is the English `aiDisclosure` and `aiDisclosureScripted` text, same position and rules as W2); same legend and the same rule that rung, signal and MC IDs do not appear (AC-16.5).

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

## W5 - Voice input states (chat input row; nice-to-have, a design for later, not in the MVP build)

Serves: UI-3, US-09 (AC-09.1, AC-09.3, AC-09.4, AC-09.5), US-20 (AC-20.3), US-16 (AC-16.1, AC-16.3).

Voice is a nice-to-have (AC-09.5, human answer OQ-16/OQ-22): the MVP is typed input, these frames are not built in the MVP, and when `voice.enabled` is false the control is absent from the chat with no placeholder (AC-16.1). They are kept so voice can be added without redesigning the input row. The voice control sits at the end of the row after send, as in W2.

```
State 1: idle (Hebrew RTL, input row only)
+--------------------------------------------------------------------------------------------+
|  [ מיק: לחצו והחזיקו ]  [ שליחה ]  +--------------------------------------------+          |
|   push-to-talk (hold)    send      | כתבו או דברו...                            |          |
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
|  [ מיק ] (grey)  [ שליחה ]  +---------------------------------+                           |
|                              | כתבו את התשובה...               |                           |
|  <R> לא ניתן להשתמש במיקרופון (אין הרשאה או שירות הזיהוי לא זמין). אפשר להקליד.            |
+--------------------------------------------------------------------------------------------+
```

Legend: voice control sits at the end of the input row in the page direction, after send (left end in Hebrew RTL as in W2, right end in English LTR as in W3), so the typing path never moves; T transcript field; P formula preview (the same preview component as typing, ADR-0005); R reason from a string table, one key per reason (permission denied, unsupported, ASR unavailable; AC-20.3, AC-09.4). Nothing is sent from state 3 until the student confirms (AC-09.1). A note under state 3 for the local ASR provider: no audio leaves the machine; for the browser Web Speech API an additional one-line notice would be shown (ADR-0006, OQ-21). Audio is never stored (AC-09.3). Recording, transcript confirm and the unavailable state suspend the `long_pause` timer (`long_pause_rules.suspended_while`), and a cancelled or re-recorded transcript produces no signal (only the confirmed message counts). Keyboard: hold-to-talk also on a held key (proposal: Space while the button is focused), and states 3 and 4 are fully keyboard operable.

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
Other four templates share container E from W2 and have no separate frames at this stage: equation-balancer (a column of equation lines, one operation applied per step, Hebrew captions and LTR equations), geometry-construction (LTR canvas with Latin vertex labels, side and angle measures), quick-quiz (stem, 3 or 4 options with radio semantics, check). Frames for them are in W16, from the specs in `docs/artifacts/`.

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
|   גרסת תוכנית הלימודים: <bdi>0.4</bdi>   |   גרסת תצורת הסולם: <bdi>0.4</bdi>   (AC-11.9)   |
|   +------------------------------------------------------------------------------------+   |
|   | מיומנות                    | סגור לבד | סגור בהנחיה | הוצג פתרון | לא מוטמעת | מצב (אינדיקטור) | מקור  |
|   | אי-שוויון בעל משתנה אחד    |    0     |      0      |     1      |   לא      | מתקשה           | "תוכנית משרד   |
|   | (כיתה ח)                   |          |             |            |           | (ברירות מחדל)   | החינוך (לאישור |
|   |                            |          |             |            |           |                 | מורה)"        |
|   +------------------------------------------------------------------------------------+   |
|   one text state per skill from `mastery.states`, no score or percentage; labelled         |
|   "indicator, design defaults" while `mastery.status` is proposed; source badges are three |
|   short labels with the full text as a footnote under the table, no hover tooltip.         |
|   source label comes from the skill's `source` field (AC-10.9); a spec-only skill never    |
|   shows the MoE label.                                                                      |
+--------------------------------------------------------------------------------------------+
| <M> תפיסות מוטעות שזוהו                                                                    |
|   - אי היפוך כיוון האי-שוויון בכפל או בחילוק במספר שלילי     (מיומנות: אי-שוויון בעל        |
|     <bdi dir="ltr">MC-no-flip-on-negative-multiply</bdi>       משתנה אחד)                   |
|   detection count (aggregate, no content): 1
|   (name from misconceptions.yaml name_he; ID in an LTR isolate; empty state when none:      |
|    "לא זוהו תפיסות מוטעות בשיחה זו", AC-19.3)                                              |
+--------------------------------------------------------------------------------------------+
| <P> מסלול ההוראה  (לפי סדר האירועים)                                                       |
|   #  סוג שורה              פירוט                                                          |
|   1  [התחלת בעיה]          בעיה 1, מיומנות: אי-שוויון בעל משתנה אחד                         |
|   2  [תפיסה מוטעית]        זוהתה: אי היפוך כיוון האי-שוויון...                              |
|   3  [מעבר לתמיכה רבה יותר] משאלות מכוונות להדרכה צעד אחר צעד; סיבה: {n} טעויות חוזרות       |
|                            באותו צעד                                                        |
|   4  [אינטראקציה בכלי]     ציר המספרים: תשובה שגויה, ניסיון 1  (ללא ערכים)                  |
|   5  [שלב ביניים]          שאלה קלה יותר באותו עיקרון; סיבה: צעד שנכשל (רק אם נעשה בו שימוש) |
|   6  [מעבר לתמיכה רבה יותר] מהדרכה לפתרון מלא; סיבה: לאחר {k} צעדים מודרכים, טעויות חוזרות     |
|   7  [בעיה נסגרה]          תוצאה: הוצג פתרון                                               |
|   8  [שאלת תרגול]          רמה: קלה יותר, ניסיון 1, תוצאה: הצליח                            |
|   {n} and {k} are rendered from the logged counter and the active threshold (parameterized  |
|   string keys); labels, rung names and reasons are teacher-language strings, `verified:     |
|   false`, never rung numbers or event names. A skipped stepping stone is not a row.         |
|   If both check attempts fail, row 7 reads "מיומנות לא מוטמעת" (skill not secured).          |
|   Sample = persona P05 (rung 1 to 4 with a stepping stone, outcome "solution shown"); there |
|   is no "4 -> 1" row: after rung 4 comes the check question, a new problem cycle at rung 1. |
|   each row type has a text label (not color alone, AC-19.2); no message text, no values      |
|   (AC-10.4); rows in `seq` order                                                            |
+--------------------------------------------------------------------------------------------+
```

Legend: formulas: none appear in the teacher view by design (no message content); a skill name or a catalog name is plain text; catalog IDs sit in `<bdi dir="ltr">` isolates (ADR-0005). Misconception list: region M. Ladder path (escalations, de-escalation, stepping stone, check, worked-example events): region P, rows 3, 5, 6, 7, 8 (AC-19.2). Rung names ("rung 1 to 2") are shown in teacher language from a string table, not as signal or event ids (AC-10.3, AC-10.5). Three labelled regions S, M, P with headings visible without scrolling at 1280x720; the table body of P scrolls inside its region if long; no horizontal overflow (AC-19.1, AC-21.1).
Row types in P (`teacher_view_row_types` in the v0.5 ladder config): problem start, misconception detected, escalation (labelled "move to more support" in the string table, reason), de-escalation ("move to less support"), stepping stone (reason code, only when used), check question (result, attempt number, level easier or equal), problem closed (outcome, skill not secured), threshold adjustment (parameter, old to new, cause: track or stated preference; AC-07.5), worked-example event (preference stated, mode on, example shown, follow-up result, mode return), artifact interaction (template name, kind, result, attempt only, never values; collapses into one counted row after `artifact_row_cap` per problem; needs the PM's AC-19.2 patch). The version line shows the loaded curriculum and ladder config versions (now 0.4).

---

## W8 - Teacher view, in-progress and ended states

Serves: UI-5, UI-8, US-19 (AC-19.5, AC-19.6), US-13 (AC-13.1, AC-13.6), US-20 (AC-20.6), US-16 (AC-16.6). Data rules: ADR-0011 (reread cycle 16).

```
8a. in progress, no problem closed yet (AC-19.5)
+--------------------------------------------------------------------------------------------+
| [חזרה לשיחה]   מצב: בתהליך                                                                 |
|   +----------------------------------------------------------------------------------+     |
|   |  השיחה עדיין בתהליך ועדיין לא נסגרה בעיה. תצוגה מלאה תופיע בהמשך.   (string table)  |     |
|   +----------------------------------------------------------------------------------+     |
+--------------------------------------------------------------------------------------------+

8b. in progress, some problems closed: regions S, M, P as in W7 with the label "בתהליך - אירועים עד כה"
    (same header as W7: persona sessions carry the "synthetic data" notice; a free try shows instead the chosen grade, track and
    language and the notice "שיחת ניסיון - שום מידע לא נשמר" (string `trialNotice`) (string key), never typed text; no session ID, no clock time, no counts across sessions)

8c. ended session, requested by its former route (AC-19.6)
+--------------------------------------------------------------------------------------------+
|   +----------------------------------------------------------------------------------+     |
|   |  השיחה הסתיימה והנתונים נמחקו. אין מה להציג.        [ חזרה למסך הבחירה ]           |     |
|   +----------------------------------------------------------------------------------+     |
|   (!) no region S, M or P, no counts, no names: nothing of that session exists to show      |
+--------------------------------------------------------------------------------------------+
```

Legend: 8b shows only rows derived from events logged so far, in `seq` order, including worked-example rows and the teacher-only mode badge (W15); a stepping stone logged as not used is not a row (ADR-0011 guardrail 5); no group or cross-session figure appears in any state (ADR-0011 guardrail 6, k = 10, off). No formulas, no ladder path and no misconception list on 8a and 8c by design; the message strings are string-table keys in both languages. The "back" action leads to chat (8a, 8b) or to UI-1 (8c, AC-20.6).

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

## W12 - Mobile width (360 x 640) chat, Hebrew RTL

Serves: NFR-1 (mobile width), US-16 (AC-16.1, AC-16.2), US-08 (AC-08.1), US-21 (AC-21.3). Not an AC-22.1 item; nice-to-have, the demo runs at 1280x720.

```
12a. chat with a number-line artifact (single column, 360 px wide)     12b. input row with voice (only if the spike passes)
+---------------------------------+                                  +---------------------------------+
| [סיום] [מדומה]  כיתה ח  [EN|עב] |  top bar wraps to 2 rows if      | [ מיק ] +-------------+ [ >> ] |
+---------------------------------+  needed; all controls in view    |  hold    | כתבו...     |  send   |
|            tutor bubble (rtl)   |                                  +---------------------------------+
|    +-------------------------+  |                                  |  {{ x > -3 }}  formula preview  |
|    | פתרו את האי-שוויון       |  |                                  +---------------------------------+
|    |  {{ -2x > 6 }}           |  |
|    +-------------------------+  |
|  +---------------------------+  |
|  | ציר המספרים (caption, rtl) |  |  artifact: full column width, canvas scales by viewBox,
|  | [LTR canvas, scaled]       |  |  ticks thinned (every 2nd label) so labels do not overlap;
|  | <--+--+--+--+--+--+--+-->  |  |  never mirrored
|  |  -6   -4   -2    0    2    |  |
|  | [ בדיקה ]  [ איפוס ]       |  |  controls wrap below the canvas, 40 px targets
|  +---------------------------+  |
+---------------------------------+
```

Legend: same regions as W2 (J the AI disclosure strip sits under the top bar, full width, wrapping to as many lines as needed; A end-session, B scripted badge, C grade and track, D message list, E artifact, F thumbs, H voice, I preview), stacked in one column; message bubbles use up to 90 percent of the width; the artifact never scrolls horizontally inside the page (it scales); the preview sits above the input row. Ladder path, misconception list and error banner: as in W2 and W9 (banner full width under the top bar). Teacher view on mobile is not wireframed (the presenter uses the laptop).

---

## W13 - Teacher view, English toggle variant (LTR)

Serves: UI-5, US-19 (AC-19.4), US-10 (AC-10.9), US-17 (AC-17.1, AC-17.2), US-21 (AC-21.1). Hebrew is the required wireframe (W7); this frame shows the mirrored layout and the strings that stay LTR.

```
+--------------------------------------------------------------------------------------------+
| <A> Teacher view - demo (synthetic data)           [EN | עב]      Status: completed  [Back to chat] |
+--------------------------------------------------------------------------------------------+
| <S> Session summary                                                                        |
|   Curriculum version: <bdi>0.4</bdi>  |  Ladder config version: <bdi>0.4</bdi>                 |
|   +------------------------------------------------------------------------------------+   |
|   | Skill                  | Alone | With guidance | Solution shown | Not secured | Source |   |
|   | One-variable inequality|   1   |      1        |       0        |    no       | MoE    |   |
|   | (grade 8)              |       |               |                |             | program (teacher to confirm) |
|   +------------------------------------------------------------------------------------+   |
+--------------------------------------------------------------------------------------------+
| <M> Misconceptions detected                                                                |
|   - Does not flip the inequality when multiplying or dividing by a negative number         |
|     <bdi dir="ltr">MC-no-flip-on-negative-multiply</bdi>   (skill: One-variable inequality)  |
|   (empty state: "No misconceptions were detected in this session")                         |
+--------------------------------------------------------------------------------------------+
| <P> Teaching path (in event order)                                                         |
|   1  [Problem start]        Problem 1, skill: One-variable inequality                      |
|   2  [Misconception]        Detected: does not flip the inequality...                      |
|   3  [Escalation 1 -> 2]    Reason: two wrong answers in a row on the same step            |
|   4  [Tool interaction]     Number line: incorrect answer, attempt 1 (no values)  (proposal) |
|   ...                                                                                      |
+--------------------------------------------------------------------------------------------+
```

Legend: the layout is the W7 layout in LTR: back action and language switch swap sides, tables align left, the misconception ID stays in an LTR isolate in both languages, Hebrew names from `name_he` are replaced by `name_en` (AC-19.3). Strings come from the same keys as W7. No formulas, no message content; regions S, M, P visible without scrolling at 1280x720 (AC-19.1).

---

## W14 - Persona picker: free-try selectors expanded, and the English variant

Serves: UI-1, US-18 (AC-18.1, AC-18.2, AC-18.3), US-01 (AC-01.3), US-06 (AC-06.1), US-14 (AC-14.4), US-17 (AC-17.1).

```
14a. Hebrew: free try card expanded (selectors, no text input)
+--------------------------------------------------------------------------------------------+
|  <F> ניסיון חופשי                                                      (card expanded)     |
|      כיתה:   ( ז )  ( ח )  ( ט )         <- radio group, grade 7 to 9                      |
|      רמה:    ( בסיסית )  ( רגילה )  ( מתקדמת )   <- track keys from the loaded data         |
|      שפה:    ( עברית )  ( English )                                                          |
|      +-- shown when the provider is mock (AC-14.4) -----------------------------------+      |
|      | (i) במצב הדגמה אין מודל חי: אפשר לבחור בעיה מהרשימה, ללא קלט חופשי מלא.         |      |
|      +-----------------------------------------------------------------------------------+     |
|      +-- shown when the provider is live (ADR-0008) ----------------------------------+      |
|      | (i) הקלט נשלח לשירות מודל חיצוני. אין להקליד שמות או פרטים אישיים.             |      |
|      +-----------------------------------------------------------------------------------+     |
|      [ התחל ]                                                                               |
|  (!) no name, id, e-mail or any other text field anywhere on the picker (AC-18.3)           |
+--------------------------------------------------------------------------------------------+

14b. English variant (LTR): cards flow left to right; the selectors keep the same order
+--------------------------------------------------------------------------------------------+
| <A> Virtual math tutor        [EN | עב]                                                    |
|  Choose an example student (all students are simulated)                    "Simulated" mark |
|  +-----------------------+ +-----------------------+ +-----------------------+            |
|  | P05 Omar [Simulated]  | | P03 Lior [Simulated]  | | P01 Maya [Simulated]  |            |
|  | Grade 8 | Standard | EN | | Grade 8 | Standard | HE | | Grade 7 | Standard | HE |            |
|  | [ Start ]             | | [ Start ]             | | [ Start ]             |            |
|  +-----------------------+ +-----------------------+ +-----------------------+            |
|  +--------------------------------------------------------+                                |
|  | Free try:  Grade ( 7 ) ( 8 ) ( 9 )   Track ( basic ) ( standard ) ( advanced )          |
|  |            Language ( English ) ( Hebrew )                          [ Start ]          |
|  +--------------------------------------------------------+                                |
+--------------------------------------------------------------------------------------------+
```

Legend: only radio groups and buttons (keyboard reachable, AC-18.5); the grade and track options come from the loaded curriculum and the track keys, not hard-coded; the two notices are mutually exclusive and come from the string table (the mock notice is the same as in W9b; the live notice exists only when `AMT_PROVIDER=live`, ADR-0008); personas and cards come from `curriculum/v0.3/personas.yaml` (AC-18.1). No formulas, ladder path or misconception list on this screen.

---

## W15 - Worked-example mode: what the student sees and what the teacher sees

Serves: US-07 (AC-07.3, AC-07.4, AC-07.5, AC-07.7), US-19 (AC-19.2), US-16 (AC-16.5). Decision D4 (worked-example mode entered only on an explicit student statement). Personas P07 (enters) and P08 (enters and returns). The open points are resolved by learning-designer review F-10 and C-8 (see the note below the frames).

```
15a. student chat: no indicator, no mode label (AC-16.5)
+--------------------------------------------------------------------------------------------+
|   student bubble:  אני לומד/ת הכי טוב כשרואים פתרון לדוגמה                                  |
|   tutor bubble:    בסדר. הנה דוגמה מלאה לבעיה דומה:                                          |
|                      {{ 3x + 2 = 11 }}  ... steps ... {{ x = 3 }}                            |
|                    עכשיו נסו בעיה דומה בעצמכם:  {{ 4x + 1 = 13 }}                            |
|   (!) no "worked-example mode", rung, or event name in the student chat                    |
+--------------------------------------------------------------------------------------------+

15b. teacher view, teaching-path excerpt (region P of W7)
+--------------------------------------------------------------------------------------------+
| <P> מסלול ההוראה                       <Q> header badge (teacher only): "מצב דוגמאות פתורות"      |
|   5  [העדפה]                 התלמיד/ה ביקש/ה ללמוד כך: דוגמאות פתורות   (category only)       |
|   6  [מעבר למצב]             כניסה למצב דוגמה פתורה                                          |
|   7  [דוגמה הוצגה]           דוגמה פתורה לבעיה אחרת באותו עיקרון                              |
|   8  [בדיקת המשך]            תוצאה: הצליח, ניסיון 1                                          |
|   9  [בדיקת המשך]            תוצאה: לא הצליח, כשלון רצוף {n}                                  |
|  10  [חזרה להנחיה רגילה]      חזרה אחרי {n} כשלונות רצופים בבדיקת ההמשך                        |
|   each is a distinct row type with a text label (AC-19.2); no message text                  |
+--------------------------------------------------------------------------------------------+
```

Legend: 15a is the normal chat of W2 or W3, with the worked example as an ordinary tutor message; the example uses a different problem from the graded one (AC-04.6). 15b rows come from `preference_stated` (category only), `mode_switch`, `worked_example_shown`, `followup_result`, `mode_return` (AC-07.5); labels are teacher-language strings from the string table. Region header chip Q is a proposal (teacher-facing only, never in the student chat).
Resolution of the open points (learning-designer review F-10 and C-8, 2026-12-02): (1) the badge is wanted, in the teacher view only, wording "מצב דוגמאות פתורות" while the mode is on; the student chat shows no label (15a unchanged). (2) A student who asks why a whole solution was shown gets a plain-words tutor reply (what it will do next: show a solved example, then ask for a similar one), never a rung label. (3) Follow-up failed reads as "לא הצליח" with the consecutive-failure count rendered from the logged counter (parameterized, `verified: false`). Row wording says the student asked to learn this way (a stated preference), never that the student is weak. A rung 4 solution in the normal ladder carries no marker either (review C-8); only the revealing artifact mode may carry a plain caption.

---

## W16 - Template frames: quick-quiz, equation-balancer, geometry-construction

Serves: UI-2, US-08 (AC-08.1, AC-08.2, AC-08.4, AC-08.5), US-16 (AC-16.2), US-03 (AC-03.3), US-21 (AC-21.3). Specs: `docs/artifacts/quick-quiz.md`, `docs/artifacts/equation-balancer.md`, `docs/artifacts/geometry-construction.md`. All three sit in the artifact container E of W2 (inline, chat column, no modal). Hebrew texts are placeholders for the string table.

```
16a. quick-quiz, multiple choice (Hebrew RTL; check question, item with 3 options)
+-----------------------------------------------------------------------------+
|  שאלת בדיקה                                         <- caption (rtl)        |
|  מהי השיפוע של הישר  {{ y = 2x + 1 }}?              <- stem; math isolated  |
|   ( ) {{ 2 }}                                                               |
|   ( ) {{ 1 }}                                                               |
|   ( ) {{ 1/2 }}                                                             |
|  [ בדיקה ]                      <- one attempt; no reset (spec)             |
|  (!) no "correct" flag, no misconception id, no explanation in the DOM      |
+-----------------------------------------------------------------------------+
16a'. quick-quiz, short answer: stem as above; one input with the formula preview of the
chat input component; unit label from i18n when the item has a unit; [ בדיקה ]

16b. equation-balancer, elimination (two equations, one step applied)
+-----------------------------------------------------------------------------+
|  פתרון מערכת משוואות בשלבים                            <- caption (rtl)      |
|   (1)   {{ 3x + 2y = 16 }}        equations: ltr isolates, equal signs aligned|
|   (2)   {{ 5x - 2y =  8 }}                                                   |
|   --------------------------------------------------------------           |
|   שלב 1: פעולה [ חיבור המשוואות v ]  על [ שני האגפים v ]   [ החלה ]           |
|   (1')  {{ 8x = 24 }}                          <- newest step, announced (live)|
|   balance picture (decoration): level when both sides changed equally;       |
|   tilts and the step is not applied when one side only                       |
|  [ סיימתי ]   [ איפוס ]                                                      |
+-----------------------------------------------------------------------------+

16c. geometry-construction, label legs and hypotenuse
+-----------------------------------------------------------------------------+
|  סמנו ניצבים ויתר במשולש                              <- caption (rtl)       |
|  [LTR canvas]                                                               |
|          B                                                                  |
|          |\                                                                 |
|    {{ 4 }}|  \  ?        vertex labels: Latin capitals, never mirrored       |
|          |___ \                                                             |
|          C  {{ 3 }}  A    right angle marked at C                           |
|  צלע שנבחרה: {{ AB }}   [ ניצב ]  [ יתר ]       <- buttons: text and shape   |
|  [ בדיקה ]   [ איפוס ]                                                       |
+-----------------------------------------------------------------------------+
```

Legend: the stems and options are curriculum content (problem item), the captions and buttons are string-table keys naming glossary terms (hebrew-math-rtl); formulas are isolated LTR units; the canvas of 16c is LTR in both languages; the equation lines of 16b stay LTR in the RTL page. Each frame fits the column at 1280x720 (about 800 x 300 px drawing area, W11) and has a text description for the AC-20.4 fallback, shown as in W6b when the artifact fails. Ladder path and misconception list: not visible here (the events feed the teacher view, W7 row "tool interaction"). Hebrew rendering of the verb phrases in 16b is a placeholder to confirm with the learning-designer.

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
- W5 (voice) is a nice-to-have (AC-09.5, human answer OQ-16/OQ-22): a design for later, not built in the MVP.
- AC-16.1 lists "grade and track indicator" among always-visible controls; the wireframes place it in the top bar (C).
- Mobile width (W12) is not an AC-22.1 item; the frame exists as a design only.

## Review note (AC-22.5)

Reviewer: learning-designer · Scope: teacher view (W7, W8) and student flow on the ladder (W2, W3, W6) · Status: accepted with changes · Date: 2026-12-02. Findings and answers to items 1 to 11 are in the section "Learning-designer review" below; the architect's resolution is in "Resolution of review comments" at the end of this file.

## Learning-designer review

Reviewer: learning-designer · Date: 2026-12-02 · Cycle 14 · AC-22.5 · Skills applied: escalation-ladder, hebrew-math-rtl, minors-privacy · Directives checked: D4, D9, D11.
Status: **accepted with changes**. The wireframes are the architect's and are not rewritten here; each change below is for the architect (wireframe v0.2), the PM (AC text) or the developer (string table and rendering). Hebrew strings proposed here are placeholders for the string table: `verified: false`, a teacher must confirm them (nothing is added to the glossary; see F-7).
Data produced for this review: `curriculum/v0.5/ladder-config.yaml` (blocks `artifact_events`, `teacher_view_row_types`, `long_pause_rules`).

### A. Must change (ladder correctness)

- **F-1 (W7 row 8, "4 -> 1").** The sample path ends a rung 4 solution with "de-escalation 4 to 1". The ladder has no such transition: after rung 4 the state goes to rung 3 immediately (the check question), and the check starts a new problem cycle at rung 1 (`check_after_success.starts_at_rung: 1`). De-escalation is only "one rung lower after an unaided correct step inside a problem". Fix: after the "2 -> 4" row show (a) a problem-closed row with outcome "solution shown", then (b) a check-question row (attempt, level easier or equal, result). Delete the "4 -> 1" row. The row text "correct answer without help in the next problem" describes a new problem at rung 1, not a de-escalation.
- **F-2 (W7 summary vs path).** The summary shows 1 solved alone, 1 solved with guidance, 0 solution shown, while the path shows a rung 4 escalation and only one problem. A QA fixture built from this frame would fail. Make the sample consistent with the P05 script in `curriculum/v0.5/personas.yaml` (rung 1 to 4 with a stepping stone, outcome "solution shown 1").
- **F-3 (W7 rows 3 and 6, numbers in the reasons).** "Two wrong answers in a row" and "after 3 guided steps" must be rendered from the logged counter value and the active threshold (`signal` counter, `min_guided_steps` of the active track or preference), not typed into the string. Otherwise a track or stated-preference adjustment (`threshold_adjusted`) makes the teacher view lie. The string table keeps parameterized keys (`{n}`).
- **F-4 (long_pause fairness, W2, W5, W9).** A pause must not count while the tutor reply is pending, while the provider error banner (W9a) is shown, while the student is recording or editing a transcript (W5 states 2 and 3), or while an artifact interaction is in progress. Otherwise a slow model or a slow microphone escalates the student. Specified as data in `long_pause_rules` (v0.5). The developer implements it in the timer; QA adds a fake-clock case per suspension reason (extends AC-05.4 and N-1).
- **F-5 (W7 row types).** AC-07.5 says `threshold_adjusted` appears in the teaching path, and W7 shows no such row. Add the row "threshold adjusted" (parameter, old to new, cause: track or stated preference) as plain teacher text. Also keep a "problem closed" row (outcome, and "skill not secured" when the check attempts ran out). Both are in `teacher_view_row_types`.
- **F-6 (W7 row 5 stepping stone and row 7 check).** Show the stone row only when it was used (reason in teacher language for `step_failing`, `prerequisite_gap`, `low_confidence_pattern`). A skipped stone is logged and checked by QA (D9: QA must not fail either choice) but is not a teacher-view row, to avoid noise. The check row must show attempt number and level (easier or equal), which row 7 lacks (AC-10.7). When both attempts fail the problem-closed row says "skill not secured".

### B. Teacher language (AC-10.3, AC-10.5)

- **F-7 (rung and row names are UI words, not math terms).** The glossary is for math terms and has no domain for them. Recommendation: the teacher view's own labels live in the string table (`he.json`, `en.json`) as pedagogy labels, covered by the exemption rule AC-10.5 asks to be stated: "UI labels for tutoring behavior are string-table entries, `verified: false` until a teacher reviews them; they are not math terms and carry no glossary ID". Proposed Hebrew (unverified, teacher check): Socratic questioning "שאלות מכוונות"; guided walkthrough "הדרכה צעד אחר צעד"; easier question "שאלה קלה יותר"; check question "שאלת תרגול"; full worked solution "פתרון מלא". Show names, not numbers: "from guided questions to step-by-step guidance" reads better than "1 -> 2" to a teacher who never saw the numbering.
- **F-8 ("הסלמה" / "הורדה").** "הסלמה" carries a conflict connotation in everyday Hebrew and "הורדה" reads as "download". Propose neutral row labels: "מעבר לתמיכה רבה יותר" and "מעבר לתמיכה פחותה" (unverified). The row type names stay `escalation` and `de_escalation` in data.
- **F-9 (reasons).** Proposed teacher reasons, one string key per signal (unverified wording): `wrong_streak` "טעויות חוזרות באותו צעד"; `long_pause` "הפסקה ארוכה ללא פעולה"; `negative_reply` "תגובות קצרות או שליליות"; `help_request` "בקשת עזרה". Reason strings describe behavior, never the student's feelings ("frustrated", "gave up" are not used; the MVP detects behavior only). Never show the `negative_reply` text the student wrote (it is not logged).
- **F-10 (worked-example mode, W15).** Teacher-only. A header badge "מצב דוגמאות פתורות" while the mode is on, and rows for: preference stated (category only), mode on, example shown (skill), follow-up result (pass or fail, count), return to the ladder. Wording must say the student asked to learn this way (a stated preference), never that the student is weak. The student chat shows no label; the tutor says in plain words that it will show a solved example and then asks for a similar one.

### C. Answers to review items 1 to 11

1. **Region order (summary, misconceptions, path): accepted.** Keep the summary first (one line per skill answers "how did it go"), misconceptions second, path third. Add a per-misconception detection count (aggregate, no content), not only presence.
2. **Row labels and reasons:** see F-7 to F-9.
3. **Outcome columns: accepted** (solved alone, with guidance, solution shown, not secured). **Mastery indicator: include one text state per skill** from `mastery.states` (new, in progress, not secured, struggling, mastered); no score, no percentage, no grading (PRD scope). Label it "indicator, design defaults" while `mastery.status` is proposed. If the demo is short, a session with fewer than `min_problems_for_mastered` closed problems shows "in progress", which the config already gives.
4. **Artifact interaction row: show it**, at the level of template name, event kind, result and attempt number only (no values, no option text). Collapse after `artifact_row_cap` rows per problem into one row with a count. PRD AC-19.2 needs the extra row type (and threshold adjusted, F-5). Allow-list events are in the v0.5 config.
5. **Source labels:** three short badges (MoE program, to be confirmed by a teacher; reference summary for grade 8, unofficial; unverified), with the full text as a footnote under the table, not a hover tooltip (projector, keyboard, touch). The MoE badge never reads as verified: the MoE source on every skill still says "teacher to confirm". A spec-only or unverified skill never shows the MoE badge (AC-10.9).
6. **Stone and check rows:** see F-6.
7. **Presenter toggle for rung labels: no.** Keep AC-16.5 absolute in the student chat. A presenter who wants to show the ladder opens the teacher view (one action, AC-18.4; W8b for a live session). A visible ladder next to a student's chat would turn support into a label for the student, which is the wrong signal even for synthetic demo students.
8. **Rung 4 and worked-example marker: no label in the bubble.** A full solution is introduced by the tutor in plain words and the student is then asked a practice question (D9 step 3b); a "worked solution" tag adds nothing the sentence does not say. The revealing artifact mode (`show_solution`) may carry a plain caption such as "פתרון מלא" because the student asked for or reached it; it must be refused before rung 4 or outside worked-example mode (config `rung_policy`).
9. **Check question cue: yes, a light divider with neutral text** (for example "עוד שאלה בנושא", unverified). Do not call it "בדיקה", "מבחן" or "בגלל הטעות": the check is posed after every success and after every solution (D9), so the cue must read the same in both cases. No internal terms (AC-16.5).
10. **Thumbs: appropriate for 12 to 15**, with three conditions: thumbs are tutor-quality feedback only, never a ladder signal and never `negative_reply`; no free-text reason box (privacy, rule 1); only an aggregate count is kept if anything is kept. Consider thumbs on the last tutor message only to reduce clutter.
11. **Artifacts on the ladder.** Student-acting modes that do not encode the method are fine at rung 1: number line for inequalities (the student places the solution), function grapher `build_line` for linear function and line equation, geometry `compare_triangles` and `label_legs_and_hypotenuse`, number line `locate_value` for roots. Do not offer at rung 1: the equation balancer (choosing the operation is the method; use from rung 2 as the scaffold for systems of equations) and `quick-quiz` with choices on a free-response main item (options reveal candidate answers and turn recall into recognition). Percent main items have no rung 1 artifact (the short-answer quiz duplicates the chat box). Artifact feedback at rungs 1 to 3 says only correct or incorrect, never the reason or the corrected value. The ADR-0007 manifest needs a per-mode flag (`reveals_method`) next to `reveals_solution`; the architect decides. Wrong `answer_submitted` events feed `wrong_streak` (config `signal_effects`), so trial and error on an artifact escalates like typed guessing.

### D. Observations on the frames (not blocking)

- **W2 rung 1 question.** "What happens to the direction of the sign when dividing by a negative number?" names the principle outright, right after the first wrong answer. It is allowed at rung 1 (points at the next idea, states no answer) but it is a leading question; QA and persona authors should not treat this frame as the model rung 1 prompt. A less leading first question asks the student to test a number from their solution in the original inequality.
- **W5 voice.** A cancelled or re-recorded transcript counts as nothing: signals use the confirmed message only, so a "לא יודע" that was never sent is not a `negative_reply`. Recording and transcript editing suspend `long_pause` (F-4).
- **Privacy (minors-privacy).** W7 and W8 show no session ID, no clock time, no student text and no persona identity beyond the "synthetic" label: compliant. Keep it so when rows are added: artifact rows carry no values, and the artifact events in the config have a `forbidden_fields` list that the validator checks. Ended sessions show nothing (W8c): correct.

### E. Follow-ups by owner

- Architect: update W7 (F-1, F-2, F-5, F-6), add the threshold and problem-closed rows, W15 content (F-10), and decide the `reveals_method` flag (C-11). Confirm the artifact `reason_code_values` list in the v0.5 config.
- PM: AC-19.2 add artifact interaction, threshold adjusted and problem closed rows; AC-10.5 state the UI-label exemption (F-7); repoint AC-11.9 and section 7 to `curriculum/vX.Y/ladder-config.yaml` (QA N-2; the root file is now removed).
- Developer: parameterized reason strings (F-3), `long_pause_rules` (F-4), validator for the v0.5 artifact blocks.
- QA: fake-clock cases for each suspension reason (F-4); a fixture of P05's expected teaching path to replace the W7 sample (F-1, F-2).
- Teacher (human): confirm every proposed Hebrew label in F-7 to F-9 and the divider text in C-9.

## Resolution of review comments (architect, cycle 15, wireframes v0.3)

| Item | Resolution |
| --- | --- |
| F-1, F-2 (W7 4 -> 1 row; summary inconsistent with the path) | Done in W7: sample is persona P05; "4 -> 1" row removed; problem-closed row then check-question row; summary shows solution shown 1 |
| F-3 (numbers in reason strings) | Done in W7: `{n}`, `{k}` parameterized from the logged counter and the active threshold |
| F-4 (long_pause fairness) | Specified in `long_pause_rules` (ladder config v0.5); referenced in W5 notes; developer and QA own the timer and fake-clock cases |
| F-5, F-6 (threshold row, problem-closed row, stone and check rows) | Done in W7 notes and row-type list; no sample line for a threshold adjustment because P05 has none (QA fixture instead) |
| F-7 to F-9 (teacher language) | Applied as placeholders in W7 and W15 (neutral "move to more support / less support", behavior-only reasons); all Hebrew strings stay `verified: false` and go to the human's content review (D6) |
| F-10 (W15) | Done, see the W15 resolution |
| C-1 to C-6, C-9 | Accepted: region order kept; detection count and mastery text state added to W7; three source badges with a footnote; artifact row kept with a cap; the check-question divider text is a string-table item (unverified) for the developer |
| C-7 (presenter toggle) | No toggle, as answered (Q-D); W2 and W3 unchanged |
| C-8 (no rung 4 marker) | Accepted, see W15 |
| C-10 (thumbs) | Kept with conditions: tutor-quality counter only, never a ladder signal, no free-text reason; ADR-0010 states it is not sent to the provider as feedback |
| C-11 (artifacts on the ladder, `reveals_method`) | Decided in ADR-0007 Amendment 1 and `docs/artifacts/README.md` S1a; reason-code list confirmed (six codes) |
| D (observations) | The W2 rung 1 question is a leading-question placeholder, not a model prompt (QA and persona authors take note); W5 note on cancelled transcripts added |
| Voice control position (W2 vs W5 mismatch) | Resolved: voice is a nice-to-have (AC-09.5); the control sits at the end of the input row after send in W2, W3 (mirrored) and W5, so the typing path is the same with or without voice |
| Still open (not wireframe work) | PM: AC-19.2 and AC-10.5 text; QA: recheck W-B1 against this file; human: confirm the Hebrew labels; W8 reread in cycle 16 against ADR-0011 (fixed: free-try header notice, data-rule reference, cross-session and not-used rows stated); human: confirm the new free-try string |

**Note 2026-12-05 (supersedes the artifact row detail above and in the review items):** the artifact interaction row shows template name plus ONE result label only (correct, wrong, partial, reset, failed to render); no kind, attempt or values. `interaction` and `step_completed` events produce no row (ADR-0007 Amendment 4, config v0.8). In the W7 example, row 4 reads "Number line: wrong".
