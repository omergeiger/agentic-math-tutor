### 1. Summary

Most Hebrew reads naturally for grade 8. The confirmed help-ladder labels can stay.  
The highest-priority issues are missing-visual fallbacks, the rule for transforming inequalities, and a glossary entry that conflates a zero with an intercept point. Grade 8 exposure to the general quadratic scenario needs confirmation.  
Findings recommend changes or verification for 121 of 832 review entries (15%), excluding optional edits. The denominator includes tagged records and glossary IDs.

### 2. Findings

| # | Location | Current | Problem | Category | Severity | Suggested | Confidence |
|---|---|---|---|---|---|---|---|
| 1 | [he.json:artifactFallbackGeometryRoles] | באיור, ציינו את ה{term:hypotenuse} ואת ה{term:leg} בכל {term:right-triangle}. | The drawing has failed and a right triangle has two legs. The singular glossary insertion asks for one unspecified leg. If no side labels or lengths survive in the problem text, the fallback also needs equivalent textual data. | math | must-fix | בכל {term:right-triangle}, ציינו איזו צלע היא ה{term:hypotenuse} וציינו גם כל {term:leg}, לפי הנתונים בשאלה. | high |
| 2 | [he.json:artifactFallbackGeometryPairs]<br>[he.json:gc.title.pairs] | באיור, התאימו בין {term:corresponding-sides}.<br>התאימו כל {term:vertex} של ה{term:triangle} הראשון ל{term:vertex} של ה{term:triangle} השני. | The fallback points to the missing figure and switches from vertex matching to side matching. The revised fallback keeps vertex matching and needs enough textual labels and data to make it possible. | other | must-fix | לפי הנתונים בשאלה, התאימו את הקודקודים בין שני המשולשים בעזרת ה{term:corresponding-sides}.<br>התאימו כל {term:vertex} ב{term:triangle} הראשון ל{term:vertex} המתאים ב{term:triangle} השני. | high |
| 3 | [he.json:artifactFallbackGrapher] | עבדו עם {term:graph} של {term:linear-function} על רשת. | The text fallback gives no action that can be completed once the graph fails to display. | other | must-fix | השתמשו בנתונים שבשאלה כדי לקבוע איך נראה ה{term:graph} של ה{term:linear-function} ולענות בכתב. | high |
| 4 | [he.json:artifactFallbackNumberLine] | סמנו על {term:number-line} את הפתרון של {term:inequality}, מ-{lo} עד {hi}. המשתנה הוא {var}. | The control is unavailable, and the display limits read as mathematical bounds on the solution. | math | must-fix | כתבו את הפתרון של ה{term:inequality} במשתנה {var}. תארו איך הייתם מסמנים אותו על {term:number-line} שאפשר לראות בו את הערכים מ-{lo} עד {hi}. | high |
| 5 | [glossary:zero-of-function] | נקודת אפס | The English headword conflates an input value with the point on the graph. Decide which concept the id denotes. If it denotes the zero, define it as the input value and use a separate existing intersection term for the graph point. | math | must-fix | ערך האפס של הפונקציה | high |
| 6 | [mock_replies.yaml:scenarios[sc-P05].steps[1].messages[0].he]<br>[mock_replies.yaml:scenarios[sc-P05].steps[2].messages[0].he]<br>[mock_replies.yaml:scenarios[sc-P05].steps[7].messages[0].he] | נעבוד צעד אחד בכל פעם. צעד ראשון: כדי שיישאר רק $x$ ב{term:side-of-equation} אחד, מבצעים את אותה פעולה בכל {term:side-of-equation}, ומחלקים במספר שמוכפל ב-$x$. איזה מספר זה?<br>נכון, $-2$. צעד שני: מחלקים בכל {term:side-of-equation} ב-$-2$. מה קורה לכיוון של {term:sign} ה{term:inequality}? כתבו מה לדעתכם קורה.<br>הנה הפתרון המלא. כשמחלקים או מכפילים ב{term:negative-number}, כיוון {term:sign} ה{term:inequality} מתהפך: $$-2x > 6 \Rightarrow x < -3$$ לבדיקה: $x = -4$ נותן $-2 \cdot (-4) = 8 > 6$, ולכן $x = -4$ מקיים את ה{term:inequality}. הפתרון מוצג גם על {term:number-line}. | The first instruction describes the divisor awkwardly, the second says “divide in each side,” and the rule in the worked answer omits the essential condition that both sides undergo the operation. | math | must-fix | כדי שיישאר רק $x$ ב{term:side-of-equation} אחד, מחלקים כל {term:side-of-equation} במקדם של $x$. מהו המקדם?<br>נכון, $-2$. צעד שני: מחלקים כל {term:side-of-equation} ב-$-2$. כתבו מה קורה לכיוון של {term:sign} ה{term:inequality}.<br>הנה הפתרון המלא. כשמחלקים או מכפילים את שני האגפים באותו {term:negative-number}, כיוון {term:sign} ה{term:inequality} מתהפך: $$-2x > 6 \Rightarrow x < -3$$ לבדיקה: $x = -4$ נותן $-2 \cdot (-4) = 8 > 6$, ולכן $x = -4$ מקיים את ה{term:inequality}. הפתרון מוצג גם על {term:number-line}. | high |
| 7 | [skill-map.yaml:skills[geo-7-parallel-lines-angles].he] | זוויות בין ישרים מקבילים | Parallel lines alone never intersect. A transversal creates the angles, including exterior pairs. | math | must-fix | זוויות הנוצרות כשישר חותך שני ישרים מקבילים | high |
| 8 | [personas.yaml:personas[P04].inline_problems[pinline-p04-a].statement.he]<br>[personas.yaml:personas[P04].inline_problems[pinline-p04-check].statement.he] | פתרו את המשוואה הריבועית $x^2 - 5x + 6 = 0$.<br>פתרו את המשוואה הריבועית $x^2 - 7x + 12 = 0$. | Both questions and their scripted roots are correct. These are general quadratic equations and belong in a grade 9 persona under the brief's scope. Confirm the grade filter before showing the scenario to grade 8. | math | must-fix | פתרו את המשוואה הריבועית $x^2 - 5x + 6 = 0$.<br>פתרו את המשוואה הריבועית $x^2 - 7x + 12 = 0$. | medium |
| 9 | [he.json:artifactFallbackBalancer] | פתרו {term:system-of-equations} צעד אחר צעד, במשתנים {vars}. | The task refers to the specific system. The comma and preposition make the variables sound like a separate instruction. | grammar | should-fix | פתרו צעד אחר צעד את ה{term:system-of-equations} עם הנעלמים {vars}. | high |
| 10 | [he.json:scriptedBadge] | מדומה: מצב הדגמה | The leading adjective has no referent and duplicates the demo label. | register | should-fix | מצב הדגמה | high |
| 11 | [he.json:startButton] | התחל | Singular masculine command. | grammar | should-fix | התחלה | high |
| 12 | [he.json:freeTryMockNotice]<br>[he.json:freeInputNeedsLiveModel]<br>[he.json:freeTryLiveNotice] | במצב הדגמה אין מודל חי: אפשר לבחור תלמיד/ה לדוגמה, ללא קלט חופשי מלא.<br>קלט חופשי דורש את המודל החי, שאינו פעיל בגרסה זו. בחרו תלמיד/ה לדוגמה או נסו בעיה מהרשימה.<br>הקלט נשלח לשירות מודל חיצוני. אין להקליד שמות או פרטים אישיים. | Model and input jargon obscures what students can do and what is sent out. The first two replacements assume that the supplied matcher intro describes the demo flow. | register | should-fix | במצב הדגמה אפשר לבחור תלמיד/ה לדוגמה. אפשר גם לכתוב נושא או תרגיל ולבחור מההצעות.<br>בגרסה הזו אי אפשר לפתור כל תרגיל שתכתבו. בחרו תלמיד/ה לדוגמה או נסו תרגיל מהרשימה.<br>מה שתכתבו יישלח לשירות חיצוני של בינה מלאכותית. אין להקליד שמות או פרטים אישיים. | medium |
| 13 | [he.json:freeTryAskFirst] | לפני שמתחילים, מה אתם מבחינים בו קודם? כתבו את הצעד הראשון. | English-shaped question. | register | should-fix | מה הדבר הראשון ששמתם לב אליו בתרגיל? כתבו מה הייתם עושים קודם. | high |
| 14 | [he.json:freeTryLaterTopic]<br>[he.json:freeTryOutsideDemo] | זה נושא למועד מאוחר יותר ואני לא מלמד אותו בגרסה הזו. נמשיך בתרגילים מהרשימה.<br>הנושא הזה מחוץ לתת-הקבוצה של הדמו. הנה תרגילים שכן נמצאים בה: | The first sounds like scheduling copy and the second exposes internal scope terminology. | register | should-fix | את הנושא הזה לומדים בהמשך. בינתיים אפשר לבחור תרגיל מהרשימה.<br>הנושא הזה לא כלול בגרסת ההדגמה. הנה כמה תרגילים שאפשר לנסות: | high |
| 15 | [he.json:freeTryNudgeRung1] | בואו ניקח צעד קטן יותר. מה הדבר הראשון שהייתם עושים כאן? | Calque of “take a smaller step.” | register | should-fix | בואו נתחיל בצעד אחד. מה הייתם עושים קודם? | high |
| 16 | [he.json:balancerApply] | החלה | Technical label differs from the current tool's action label. | consistency | should-fix | ביצוע | high |
| 17 | [he.json:voiceIdle] | מיק: לחצו והחזיקו | Unnatural clipped label for the microphone. | register | should-fix | להקלטה, לחצו לחיצה ממושכת | high |
| 18 | [he.json:quizWorkedAnswer] | התשובה הפתורה | A question is solved and a solution is shown. | terminology | should-fix | פתרון | high |
| 19 | [he.json:colMastery]<br>[he.json:masteryIndicatorNote]<br>[he.json:masteryStruggling] | מצב (אינדיקטור)<br>אינדיקטור, ברירות מחדל של התכנון<br>מתקשה | Internal wording obscures the provisional skill status. The last label shifts from describing the skill to labelling the learner. | register | should-fix | מצב המיומנות<br>מצב משוער לפי הביצועים בשיחה<br>נדרשת עוד תמיכה | medium |
| 20 | [he.json:cause_track] | הקבצה | The picker supplies a practice level. The existing term implies an actual school grouping. | terminology | should-fix | רמת התרגול | high |
| 21 | [he.json:thresholdParam_worked_example_return_fails]<br>[he.json:rowFollowupFailCount]<br>[he.json:rowModeReturnDetail] | כשלונות רצופים לפני חזרה להנחיה רגילה<br>כשלון רצוף {n}<br>חזרה אחרי {n} כשלונות רצופים בשאלת המשך | Missing yod in standard full spelling. | spelling | should-fix | כישלונות רצופים לפני חזרה להנחיה רגילה<br>כישלון רצוף {n}<br>חזרה אחרי {n} כישלונות רצופים בשאלת המשך | high |
| 22 | [he.json:rowModeSwitch]<br>[he.json:rowModeSwitchDetail] | מעבר למצב<br>כניסה למצב דוגמה פתורה | The row label is incomplete and the detail diverges from the confirmed mode name. | consistency | should-fix | שינוי מצב<br>מעבר למצב דוגמאות פתורות | high |
| 23 | [he.json:rowProblemClosed]<br>[he.json:inProgressNoProblem] | בעיה נסגרה<br>השיחה עדיין בתהליך ועדיין לא נסגרה בעיה. תצוגה מלאה תופיע בהמשך. | Workflow jargon reads as if a ticket were closed. The wording needs to cover all outcomes, including showing a solution. | register | should-fix | סיום עבודה על תרגיל<br>השיחה בעיצומה והעבודה על התרגיל הראשון עדיין נמשכת. הסיכום המלא יופיע בהמשך. | medium |
| 24 | [he.json:nl.handleValueText] | הגבול ב-{n}, {state} | In the number-line control this is the marked endpoint, not a calculus limit. | terminology | should-fix | נקודת הקצה ב-{n}, {state} | high |
| 25 | [he.json:gr.describeLine] | ה{term:line} {id} משורטט על ה{term:coordinate-plane}. | The normal construction here is drawing a line in a coordinate system. | grammar | should-fix | ב{term:coordinate-plane} משורטט ה{term:line} {id}. | high |
| 26 | [he.json:eb.group.target]<br>[he.json:eb.group.value] | על<br>ערך | Standalone accessible labels do not say what is selected or what number to enter. | register | should-fix | איפה לבצע את הפעולה<br>המספר לחישוב | medium |
| 27 | [he.json:eb.cap] | השלבים נגמרו. אפשר להזין תשובה או להמשיך בשיחה. | Sounds as though the mathematical solution has no steps left, even if only the tool limit was reached. | register | should-fix | אי אפשר להוסיף עוד שלבים בכלי. אפשר לכתוב תשובה או להמשיך בשיחה. | high |
| 28 | [glossary:direct-proportion] | פרופורציה ישרה | The Ministry uses the shorter classroom term for the relationship, distinct from an equality of ratios. [Ministry syllabus](https://meyda.education.gov.il/files/Curriculum/math_7_9.pdf) | terminology | should-fix | יחס ישר | high |
| 29 | [glossary:solution-of-equation] | פתרון המשוואה | The definite form presupposes a specific equation and is easily misread as the unique solution or the solving process. A glossary headword should support talk about one of several solutions. | terminology | should-fix | פתרון של משוואה | medium |
| 30 | [glossary:percent-increase]<br>[glossary:percent-decrease] | התייקרות<br>הוזלה | The current forms describe rising and falling prices. If these ids denote generic percentage changes, their meaning is too narrow. For the supplied price tasks, retain the Hebrew and align the English labels or descriptions to the price scope. | terminology | should-fix | התייקרות<br>הוזלה | high |
| 31 | [glossary:original-quantity] | הכמות היסודית | A stiff synonym for the reference whole in routine percentage questions. The definite article also limits reuse in placeholder contexts. | terminology | should-fix | הכמות המקורית | medium |
| 32 | [glossary:corresponding-parts-congruent] | צמב"ח | The unexplained mnemonic is opaque to students who have never encountered it and denotes sides only. Spell it out where the term identifies the sides rule. | terminology | should-fix | הצלעות המתאימות במשולשים חופפים שוות | high |
| 33 | [glossary:zero-product-property] | כלל המכפלה השווה אפס | The translated label hides the actionable implication and reads awkwardly as a rule name. | terminology | should-fix | כלל מכפלת האפס | medium |
| 34 | [glossary:multiply-verb] | לכפול (he_forms: כופלים, כופל, כופלת, נכפול, מכפילים, מכפיל, הכפילו) | The note claims both infinitives are listed, but the alternative infinitive itself and the parallel feminine form are absent. Add those forms if inline terminology matching relies on this list. | consistency | should-fix | לכפול (he_forms: כופלים, כופל, כופלת, נכפול, מכפילים, מכפיל, הכפילו, להכפיל, מכפילה) | high |
| 35 | [mock_replies.yaml:replies.he] | בואו נחשוב ביחד. בחרו מספר שלדעתכם מתאים, למשל $x = 5$, והציבו אותו ב{term:inequality} המקורי. האם המשפט נכון? \| יפה. עכשיו נמשיך: איזו פעולה אפשר לעשות בכל {term:side-of-equation} כדי להיפטר מה-$2$ ולהישאר עם $x$ לבד? \| ספרו לי איך חשבתם: מה עשיתם עם ה-$3$ שלפני $x$, ולמה? \| נכון. כל הכבוד על הדרך. נסו שאלה נוספת באותו נושא: $$x + 3 \ge 7$$ פתרו את ה{term:inequality}. | Make the equality test about the resulting comparison, name the coefficient and state that the same operation applies to both sides. The check-question bubble should rely on the divider to announce the new question. | register | should-fix | בואו נחשוב יחד. בחרו ערך, למשל $x = 5$, והציבו אותו ב{term:inequality} המקורי. האם ההשוואה שמתקבלת נכונה? \| יפה. איזו פעולה אפשר לעשות בכל {term:side-of-equation} כדי לבטל את ה-$2$ ולהשאיר את $x$ לבדו? \| הסבירו איך חשבתם: מה עשיתם עם המקדם $3$ של $x$, ולמה? \| פתרו את ה{term:inequality}: $$x + 3 \ge 7$$ | medium |
| 36 | [mock_replies.yaml:scenarios[sc-P02].steps[2].messages[0].he] | זה בסדר, נלך לאט. צעד קטן אחד: ב{term:subtraction} של $3$ זזים שמאלה על {term:number-line}. לאיזה כיוון לדעתכם זזים ב{term:subtraction} של $-3$? | After an error, commenting on pace can make the learner feel labelled. Keep the mathematical prompt. | tone | should-fix | נסתכל על הכיוון: ב{term:subtraction} של $3$ זזים שמאלה על {term:number-line}. לאיזה כיוון זזים ב{term:subtraction} של $-3$? | medium |
| 37 | [mock_replies.yaml:scenarios[sc-P07].steps[1].messages[0].he] | נכון, $3(x + 2) = 3x + 6$. הנה עוד דוגמה פתורה: {item:pinline-p07-ex2} $$3(x + 4) = 3 \cdot x + 3 \cdot 4 = 3x + 12$$ ועכשיו שוב אתם. | Last phrase sounds translated. | register | should-fix | נכון, $3(x + 2) = 3x + 6$. הנה עוד דוגמה פתורה: {item:pinline-p07-ex2} $$3(x + 4) = 3 \cdot x + 3 \cdot 4 = 3x + 12$$ עכשיו נסו תרגיל דומה בעצמכם. | high |
| 38 | [mock_replies.yaml:scenarios[sc-P10].steps[0].messages[0].he] | ה{term:percent} של $20\%$ חושב מה{term:price} המקורי או מה{term:price} אחרי ה{term:percent-decrease}? מה לדעתכם נכון? | The opening duplicates the percentage unit. The teaching question concerns the base amount. | grammar | should-fix | ה{term:percent} שניתן בשאלה הוא $20\%$. מאיזה סכום מחשבים אותו: מה{term:price} המקורי או מה{term:price} אחרי ה{term:percent-decrease}? | high |
| 39 | [mock_replies.yaml:scenarios[sc-P11].steps[1].messages[0].he]<br>[mock_replies.yaml:scenarios[sc-P11].steps[2].messages[0].he] | נעשה את זה יחד, צעד אחד בכל פעם. צעד ראשון: בכמה {term:shekel} גדל ה{term:price} על כל {term:kilometer} אחד?<br>נכון, $3$ {term:shekel} על כל {term:kilometer}. צעד שני: כתבו {term:equation} שבה $x$ הוא מספר ה{term:kilometer} ו-$y$ הוא ה{term:price}. מה ה{term:price} כש-$x = 0$? | Unit abbreviations work beside numbers. The first question uses the abbreviation as a spoken plural, and the definition of the distance as a “number of km” can suggest a whole-number count. | register | should-fix | צעד ראשון: מה התוספת ל{term:price} (ב{term:shekel}) על כל {term:kilometer} נוסף?<br>נכון, $3$ {term:shekel} על כל {term:kilometer}. צעד שני: כתבו {term:equation} שבה $x$ מציין את אורך הנסיעה ב{term:kilometer} ו-$y$ מציין את ה{term:price}. מה ה{term:price} כש-$x = 0$? | high |
| 40 | [mock_replies.yaml:scenarios[sc-P12].steps[0].messages[0].he]<br>[mock_replies.yaml:scenarios[sc-P12].steps[1].messages[0].he]<br>[mock_replies.yaml:scenarios[sc-P12].steps[2].messages[0].he] | בכמה גדל $x$ בין ה{term:point} $A$ ל{term:point} $B$, ובכמה גדל $y$? מה מחלקים במה כדי לקבל את ה{term:slope}?<br>נעשה את זה יחד, צעד אחד בכל פעם. צעד ראשון: חשבו את ה{term:slope} של ה{term:line}. מחלקים את הגידול ב-$y$ בגידול ב-$x$.<br>נכון, ה{term:slope} הוא $3$. צעד שני: הציבו את ה{term:point} $A$ ב-$y = 3x + b$ כדי למצוא את $b$, וכתבו את ה{term:equation}. | “Growth” works for this example but is misleading as a general slope procedure. The third line should say that the coordinates are substituted. | math | should-fix | מה השינוי ב-$x$ מה{term:point} $A$ ל{term:point} $B$, ומה השינוי ב-$y$? מה מחלקים במה כדי לקבל את ה{term:slope}?<br>צעד ראשון: חשבו את ה{term:slope} של ה{term:line}. מחלקים את השינוי ב-$y$ בשינוי ב-$x$, באותו סדר של נקודות.<br>נכון, ה{term:slope} הוא $3$. צעד שני: הציבו את שיעורי ה{term:point} $A$ ב-$y = 3x + b$ כדי למצוא את $b$, וכתבו את ה{term:equation}. | high |
| 41 | [alg-8-linear-function.yaml:problems[prob-lf-02].statement.he] | הטבלה מתארת פונקציה קווית. מהו קצב ההשתנות שלה? רשמו את משוואת הפונקציה. | The problem depends on a table whose values are absent from the handoff. Confirm that the complete table accompanies the question in ordinary use and in the fallback. The supplied wording cannot recover the missing values. | math | should-fix | לפי זוגות הערכים בטבלה, מהו קצב ההשתנות של הפונקציה הקווית? רשמו את משוואת הפונקציה. | medium |
| 42 | [alg-8-linear-function.yaml:problems[prob-lf-03].statement.he]<br>[alg-8-linear-function.yaml:problems[prob-lf-03].statement.parts[1].he] | מחיר נסיעה במונית כולל תשלום קבוע של $12$ ש"ח ועוד $3$ ש"ח על כל ק"מ. הפונקציה נותנת את המחיר $y$ ש"ח של נסיעה באורך $x$ ק"מ.<br>מהו המחיר של נסיעה של $5$ ק"מ? | The variable definitions are awkward and the subquestion repeats the same preposition. | register | should-fix | מחיר נסיעה במונית כולל תשלום קבוע של $12$ ש"ח ועוד $3$ ש"ח על כל ק"מ. נסמן ב-$y$ את מחיר הנסיעה בש"ח וב-$x$ את אורך הנסיעה בק"מ.<br>כמה עולה נסיעה באורך $5$ ק"מ? | high |
| 43 | [alg-8-linear-function.yaml:problems[prob-lf-s1].statement.he] | בטבלה: כש-$x = 0$ מתקבל $y = 1$, וכש-$x = 1$ מתקבל $y = 3$. בכמה גדל $y$ כש-$x$ גדל ב-$1$? | Two data points determine the change for this step only. The phrasing can be read as asking for a general increase. | math | should-fix | בטבלה: כש-$x = 0$ מתקבל $y = 1$, וכש-$x = 1$ מתקבל $y = 3$. בכמה גדל $y$ במעבר הזה, כש-$x$ גדל ב-$1$? | high |
| 44 | [geo-8-pythagoras.yaml:problems[prob-py-04].statement.parts[0].he] | מהו אורך הצלע השנייה? | A rectangle has two other sides of the sought length and a third with the given length. An adjacent side is unambiguous. | math | should-fix | מהו אורך הצלע הסמוכה לצלע שאורכה נתון? | high |
| 45 | [geo-8-triangle-congruence.yaml:problems[prob-tc-01].statement.he]<br>[geo-8-triangle-congruence.yaml:problems[prob-tc-04].statement.parts[1].he]<br>[geo-8-triangle-congruence.yaml:problems[prob-tc-c1].statement.he] | במשולש $ABC$: $AB = 5$ ס"מ, $BC = 7$ ס"מ, $\angle B = 40^\circ$. במשולש $DEF$: $DE = 5$ ס"מ, $EF = 7$ ס"מ, $\angle E = 40^\circ$. האם המשולשים חופפים? אם כן, לפי איזה כלל?<br>נוסף על כך נתון $AB = DE = 5$ ס"מ. האם המשולשים חופפים? לפי איזה כלל?<br>במשולש $ABC$ ובמשולש $DEF$ נתון: $AB = DE = 3$ ס"מ, $BC = EF = 4$ ס"מ, $AC = DF = 5$ ס"מ. האם המשולשים חופפים? לפי איזה כלל? | The standard name of the geometry criterion is a congruence theorem. | terminology | should-fix | במשולש $ABC$: $AB = 5$ ס"מ, $BC = 7$ ס"מ, $\angle B = 40^\circ$. במשולש $DEF$: $DE = 5$ ס"מ, $EF = 7$ ס"מ, $\angle E = 40^\circ$. האם המשולשים חופפים? אם כן, לפי איזה משפט חפיפה?<br>נוסף על כך נתון $AB = DE = 5$ ס"מ. האם המשולשים חופפים? אם כן, לפי איזה משפט חפיפה?<br>במשולש $ABC$ ובמשולש $DEF$ נתון: $AB = DE = 3$ ס"מ, $BC = EF = 4$ ס"מ, $AC = DF = 5$ ס"מ. האם המשולשים חופפים? אם כן, לפי איזה משפט חפיפה? | high |
| 46 | [geo-8-triangle-congruence.yaml:problems[prob-tc-c2].choices[b].label.he] | שתי צלעות שוות וזווית שווה שאינה הזווית הכלואה | State that the equalities are between the triangles and the equal angle is in the corresponding position. Otherwise students can read equality within a single triangle. | grammar | should-fix | שתי צלעות שוות בהתאמה וזווית שווה בהתאמה שאינה כלואה ביניהן | high |
| 47 | [geo-8-triangle-congruence.yaml:problems[prob-tc-c3].statement.he] | ידוע ש-$\triangle ABC \cong \triangle DEF$. איזו צלע שווה ל-$AB$? | Specify the target triangle and compare lengths instead of equating the segments. | math | should-fix | ידוע ש-$\triangle ABC \cong \triangle DEF$. איזו צלע במשולש השני שווה באורכה ל-$AB$? | high |
| 48 | [num-8-percent-applications.yaml:problems[prob-pc-01].statement.he]<br>[num-8-percent-applications.yaml:problems[prob-pc-c2].statement.he] | מחיר חולצה הוא $200$ ש"ח. החנות נתנה הוזלה של $25\%$. מהו המחיר החדש?<br>מחיר מוצר הוא $250$ ש"ח. החנות נתנה הוזלה של $10\%$. מהו המחיר החדש? | The verb collocation is unnatural. Keep the canonical price-change term in the question. | register | should-fix | מחיר חולצה הוא $200$ ש"ח. לאחר הוזלה של $25\%$, מהו המחיר החדש?<br>מחיר מוצר הוא $250$ ש"ח. לאחר הוזלה של $10\%$, מהו המחיר החדש? | high |
| 49 | [num-8-percent-applications.yaml:problems[prob-pc-04].statement.he] | מחיר מוצר כולל מע"מ של $20\%$ הוא $240$ ש"ח. | The arithmetic is valid. In a shekel-denominated example, mark the VAT rate as hypothetical because the Israeli standard rate is 18%. [Israel Tax Authority rate history](https://www.gov.il/he/pages/vat-history) | math | should-fix | בתרגיל זה נניח ששיעור המע"מ הוא $20\%$. מחיר המוצר כולל מע"מ הוא $240$ ש"ח. | high |
| 50 | [skill-map.yaml:skills[alg-7-word-problems].he]<br>[skill-map.yaml:skills[alg-8-system-word-problems].he] | בעיות מילוליות הפותרות באמצעות משוואה<br>בעיות מילוליות הפותרות באמצעות מערכת משוואות | The active participle makes the problems the agents doing the solving. | grammar | should-fix | פתרון בעיות מילוליות באמצעות משוואה<br>פתרון בעיות מילוליות באמצעות מערכת משוואות | high |
| 51 | [skill-map.yaml:skills[alg-7-number-patterns].he] | סדרות חשבוניות ודפוסים (חוקיות) | An arithmetic sequence has a constant difference. That specific family narrows the English objective of general number patterns. The misconception inventory also identifies overreliance on the difference. | math | should-fix | חוקיות בסדרות של מספרים | high |
| 52 | [skill-map.yaml:skills[alg-7-proportional-relation].he]<br>[misconceptions.yaml:misconceptions[MC-linear-always-through-origin].name_he] | קשר ישר (פרופורציה ישרה) בטבלה, בגרף ובנוסחה<br>פונקציה קווית נחשבת תמיד פרופורציה ישרה | Use the same direct-proportion term across the glossary, skill map, and diagnosis. The teacher label can name the underlying graphical assumption. | consistency | should-fix | יחס ישר בטבלה, בגרף ובנוסחה<br>הנחה שכל פונקציה קווית מתארת יחס ישר | medium |
| 53 | [skill-map.yaml:skills[alg-7-linear-eq-1var].he]<br>[skill-map.yaml:skills[alg-8-inequality-1var].he]<br>[skill-map.yaml:skills[alg-8-fractional-equations].he]<br>[skill-map.yaml:skills[alg-8-system-linear-eq].he] | משוואה לינארית עם נעלם אחד<br>אי-שוויון לינארי עם נעלם אחד<br>משוואות עם שברים אלגבריים הניתנות להבאה לצורה ליניארית<br>מערכת של שתי משוואות לינאריות | The mix of transliterations is avoidable. For equations, match the existing first-degree wording or the familiar Hebrew adjective where the inequality title needs it. | consistency | should-fix | משוואה ממעלה ראשונה בנעלם אחד<br>אי-שוויון קווי בנעלם אחד<br>משוואות עם שברים אלגבריים שאפשר להביא לצורה של משוואה ממעלה ראשונה<br>מערכת של שתי משוואות ממעלה ראשונה | high |
| 54 | [skill-map.yaml:grade8_pacing.moe.rounds[2].topics[0].he] | מערכת משוואות של שתי משוואות מהמעלה הראשונה, ערך מוחלט ואי-שוויונות (העמקה) | Repeats the noun unnecessarily. | register | should-fix | מערכת של שתי משוואות ממעלה ראשונה, ערך מוחלט ואי-שוויונות (העמקה) | high |
| 55 | [skill-map.yaml:skills[alg-8-linear-applications].he] | פונקציה קווית בהקשרים - תוכניות תשלום, גרפי מרחק-זמן | The head phrase sounds unfinished and the graphs are more transparent when the variable relationship is stated. | register | should-fix | יישומים של פונקציה קווית: תוכניות תשלום וגרפים של מרחק כתלות בזמן | medium |
| 56 | [skill-map.yaml:skills[alg-8-zero-product].he]<br>[misconceptions.yaml:misconceptions[MC-zero-product-misapplied].name_he] | כלל המכפלה האפס ומשוואות מהצורה ax^2 + bx = 0<br>שימוש בכלל המכפלה השווה אפס כשהמכפלה שווה למספר אחר | The first title contains an ill-formed phrase and the two surfaces do not use the same rule name. | consistency | should-fix | כלל מכפלת האפס ומשוואות מהצורה ax^2 + bx = 0<br>שימוש בכלל מכפלת האפס כשהמכפלה שונה מאפס | high |
| 57 | [skill-map.yaml:skills[geo-8-circle-basics].he] | מעגל - היקף ושטח | This retired label blurs circumference and area. Align with the active term if it can appear for historical data. | terminology | should-fix | היקף מעגל ושטח עיגול | high |
| 58 | [skill-map.yaml:skills[alg-9-quadratic-function].he] | פונקציה ריבועית (פרבולה) | A parabola is the graph of the function. | math | should-fix | פונקציה ריבועית והגרף שלה (פרבולה) | high |
| 59 | [misconceptions.yaml:misconceptions[MC-add-numerators-and-denominators].name_he] | חיבור שברים על ידי חיבור המונה והמכנה בנפרד | The singular wording can be read as adding a numerator to a denominator. | grammar | should-fix | חיבור שברים באמצעות חיבור המונים זה לזה והמכנים זה לזה | high |
| 60 | [misconceptions.yaml:misconceptions[MC-neg-times-neg-neg].name_he]<br>[misconceptions.yaml:misconceptions[MC-inscribed-equals-central].name_he] | כפל שני מספרים שליליים נותן תוצאה שלילית<br>זווית היקפית שווה לזווית מרכזית הנשענת על אותה קשת | These labels read as false mathematical assertions when skimmed independently. Mark them as beliefs attributed to a response. | math | should-fix | הנחה שמכפלת שני מספרים שליליים היא שלילית<br>הנחה שזווית היקפית שווה לזווית מרכזית הנשענת על אותה קשת | high |
| 61 | [misconceptions.yaml:misconceptions[MC-percent-up-down-symmetric].name_he] | התייקרות והוזלה באותו אחוז נחשבות מבטלות זו את זו | The passive construction is unidiomatic. | grammar | should-fix | הנחה שהתייקרות והוזלה באותו אחוז מבטלות זו את זו | high |
| 62 | [misconceptions.yaml:misconceptions[MC-power-is-multiply-by-exponent].name_he] | חזקה כמו כפל הבסיס במעריך | A clipped comparison obscures the actual mistaken operation. | register | should-fix | חישוב חזקה באמצעות כפל הבסיס במעריך | high |
| 63 | [misconceptions.yaml:misconceptions[MC-combine-unlike-terms].name_he] | כינוס איברים דומים גם כשהאיברים אינם דומים | The label contradicts itself. | terminology | should-fix | כינוס של איברים שאינם דומים | high |
| 64 | [misconceptions.yaml:misconceptions[MC-operate-one-side-only].name_he]<br>[misconceptions.yaml:misconceptions[MC-move-term-sign-unchanged].name_he] | ביצוע פעולה בצד אחד בלבד של המשוואה<br>העברת איבר בין צדי המשוואה בלי שינוי הסימן | The canonical school term is already in the glossary and tool. | consistency | should-fix | ביצוע פעולה באגף אחד בלבד של המשוואה<br>העברת איבר בין אגפי המשוואה בלי שינוי הסימן | high |
| 65 | [misconceptions.yaml:misconceptions[MC-isosceles-wrong-equal-angles].name_he] | זוויות שוות שגויות במשולש שווה שוקיים | It is the identification that is wrong, rather than the angles themselves. | grammar | should-fix | זיהוי שגוי של זוג הזוויות השוות במשולש שווה שוקיים | high |
| 66 | [misconceptions.yaml:misconceptions[MC-ssa-is-congruence].name_he]<br>[misconceptions.yaml:misconceptions[MC-aaa-is-congruence].name_he] | חפיפת משולשים על סמך שתי צלעות וזווית שאינה הזווית הכלואה<br>חפיפת משולשים על סמך שלוש זוויות שוות | Specify the blanket inference being diagnosed and make clear the equalities are pairwise between triangles. The SSA misconception concerns treating the data as always sufficient. | math | should-fix | הנחה ששוויון בהתאמה של שתי צלעות וזווית שאינה כלואה ביניהן מבטיח חפיפה<br>הנחה ששוויון בהתאמה של שלוש זוויות מבטיח חפיפה | high |
| 67 | [misconceptions.yaml:misconceptions[MC-add-sides-not-squares].name_he] | חיבור הצלעות במקום הריבועים במשפט פיתגורס | Names segments and squares without specifying lengths. | terminology | should-fix | חיבור אורכי הניצבים במקום ריבועי אורכיהם במשפט פיתגורס | high |
| 68 | [misconceptions.yaml:misconceptions[MC-percent-reverse-add-to-reduced].name_he] | מציאת הכמות היסודית בהוספת אחוז מהמחיר אחרי הוזלה | The addition is an amount equal to the discount percentage of the reduced price, rather than an abstract percent. Use the same naming as the price problems. | math | should-fix | ניסיון למצוא את המחיר המקורי באמצעות הוספת סכום שמחושב לפי אחוז ההוזלה מהמחיר המוזל | high |
| 69 | [misconceptions.yaml:misconceptions[MC-root-gives-plus-minus].name_he] | שורש ריבועי הנחשב לשני ערכים, מספר חיובי ומספר שלילי | Make the diagnosed confusion with the two solutions of a square equation explicit. A principal square root is nonnegative, and the two-root confusion applies to positive radicands. | terminology | should-fix | ייחוס שני ערכים, אחד חיובי ואחד שלילי, לשורש הריבועי של מספר חיובי | medium |
| 70 | [misconceptions.yaml:misconceptions[MC-probability-part-to-part].name_he] | הסתברות כיחס בין המאורע המבוקש לשאר התוצאות | A ratio of an event to outcomes has no literal numerical meaning. The counts interpretation should specify equally likely outcomes. | math | should-fix | בתוצאות שוות הסתברות: חלוקת מספר התוצאות הרצויות במספר התוצאות שאינן רצויות | high |
| 71 | [misconceptions.yaml:misconceptions[MC-neg-fraction-numerator-sign].name_he] | כפל חלקי של המונה בסימן מינוס שלפני השבר | The plus/minus symbol is described as a multiplier. Identify what is incorrectly changed in the numerator. | terminology | should-fix | שינוי סימן של חלק מאיברי המונה בלבד בעקבות מינוס לפני השבר | high |
| 72 | [misconceptions.yaml:misconceptions[MC-similarity-part-to-part-ratio].name_he] | יחס חלק לחלק במקום חלק לשלם בדמיון משולשים | Misleading as a generic similarity misconception. A ratio of two corresponding sides is itself part-to-part in ordinary language. Confirm whether this specific detector compares a subsegment with the remaining subsegment where a whole side is required. | math | should-fix | השוואה בין שני חלקי הצלע במקום בין חלק מהצלע לצלע כולה | medium |
| 73 | [ladder-config.yaml:negative_reply_list.entries]<br>[ladder-config.yaml:student_text_signals.negative_reply.additional_entries.he]<br>[ladder-config.yaml:student_text_signals.negative_reply.review_note] | לא יודע \| אין לי מושג \| idk \| whatever \| ?<br>לא יודעת \| אין לי רעיון \| לא מבין \| לא מבינה \| לא הבנתי \| לא מצליח \| לא מצליחה \| ...<br>לא הבנתי is a clarification request more than frustration; it is counted (the tutor should rephrase at the same rung) but teachers may prefer to drop it | Common stuck or disengaged phrasing is missing. A bare question mark and requests for clarification are realistic but ambiguous. Keep punctuation contextual and route clarification to a rephrase. | realism | should-fix | לא יודעת איך להתחיל / לא יודע איך להתחיל / נתקעתי / אני תקוע / אני תקועה / לא הולך לי / אין לי שמץ / עזוב / עזבי / לאיודע / לאיודעת. Clarification examples: לא הבנתי את השלב הזה / לא הבנתי למה / מה זאת אומרת? | medium |
| 74 | [ladder-config.yaml:student_text_signals.test_vectors[12].text]<br>[ladder-config.yaml:student_text_signals.test_vectors[13].text]<br>[ladder-config.yaml:student_text_signals.test_vectors[14].text] | אולי 7? לא בטוח<br>למה מחלקים ב-2?<br>אין | These are realistic. Add contrasts for tentative answers, genuine mathematical clarification and short legitimate answers so they are distinguishable from disengagement. | realism | should-fix | אולי 7 לא בטוחה / יצא לי 7 נראה לי / למה הופכים את הסימן / לא הבנתי את הקטע עם המינוס / אין פתרון / אין חיתוך | high |
| 75 | [ladder-config.yaml:student_text_signals.help_request.cues.he] | תגיד לי את התשובה \| תגידי לי את התשובה \| תן לי את התשובה \| תני לי את התשובה \| מה התשובה \| תפתור לי \| תפתרי לי \| תעזור לי \| תעזרי לי \| אני צריך עזרה \| אני צריכה עזרה \| צריך עזרה \| צריכה עזרה \| עזרה \| רמז \| תן רמז \| תני רמז | Natural requests often omit the verb or ask for the next step or an explanation. Add emphatic and typo examples without interpreting all of them as demands for the answer. | realism | should-fix | אפשר רמז / רמזז / אפשר עזרה / תנו רמז / איך מתחילים / מה עושים עכשיו / אפשר הסבר / תסביר לי שוב / תסבירי לי שוב / נו מה יצא / פליז עזרה | high |
| 76 | [free-try-cues.yaml:request_phrases.explicit_worked_example.he] | תראה לי דוגמה \| תראי לי דוגמה \| אפשר דוגמה \| אני רוצה דוגמה \| אני לומד מדוגמאות \| אני לומדת מדוגמאות | A request for an example can also mean a new practice question. Add phrasing that clearly requests a solution and common spellings. | realism | should-fix | אפשר דוגמא פתורה / דוגמה עם פתרון / תראה לי תרגיל דומה עם פתרון / תראי לי תרגיל דומה עם פתרון / תפתור אחד לדוגמה / תפתרי אחד לדוגמה / אפשר לראות איך פותרים תרגיל דומה | high |
| 77 | [free-try-cues.yaml:request_phrases.ambiguous_worked_example.he] | תראה לי איך \| תראי לי איך \| איך עושים | Add inflected everyday forms. These cues can request an explanation of the current step. | realism | should-fix | איך פותרים את זה / איך אני אמור לעשות את זה / איך אני אמורה לעשות את זה / תסביר איך עושים / תסבירי איך עושים / איך עושיםם | medium |
| 78 | [free-try-cues.yaml:request_phrases.teach_request.he] | תלמד אותי \| תלמדי אותי \| אני רוצה ללמוד \| בוא נתרגל \| בואי נתרגל \| תן לי תרגיל \| תני לי תרגיל | Teen requests often omit formal requests and name the topic or ask directly for practice. | realism | should-fix | אפשר לתרגל אחוזים / תרגיל באחוזים / בא לי לתרגל משוואות / יש לכם תרגיל על פונקציה קווית / תביא תרגיל / תביאי תרגיל / אני צריך לתרגל שורשים / אני צריכה לתרגל שורשים / אפשר תרגילל | high |
| 79 | [personas.yaml:personas[P06].inline_problems[pinline-p06-a].statement.he]<br>[personas.yaml:personas[P06].inline_problems[pinline-p06-check].statement.he] | במשולש הבסיס הוא $10$ ס"מ, הגובה לבסיס הוא $6$ ס"מ ואחת הצלעות היא $7$ ס"מ. חשבו את שטח המשולש.<br>במשולש הבסיס הוא $8$ ס"מ והגובה לבסיס הוא $5$ ס"מ. חשבו את שטח המשולש. | The first statement says “one side” although the base is already a side. Name lengths and make the distractor an additional side. | grammar | should-fix | אורך בסיס המשולש הוא $10$ ס"מ, אורך הגובה לבסיס הוא $6$ ס"מ ואורך אחת הצלעות האחרות הוא $7$ ס"מ. חשבו את שטח המשולש.<br>אורך בסיס המשולש הוא $8$ ס"מ ואורך הגובה לבסיס הוא $5$ ס"מ. חשבו את שטח המשולש. | high |
| 80 | [he.json:eb.unbalanced] | ה{term:side-of-equation} השמאלי וה{term:side-of-equation} הימני אינם שווים. | If the feedback fires on a one-sided operation, the issue is that the step need not preserve solutions. A symbolic equation with different-looking sides may still be true for particular values. Confirm the trigger before replacing. | math | should-fix | בוצעה פעולה רק על {term:side-of-equation} אחד. בדקו שהפתרון נשאר זהה גם אחרי שינוי ה{term:side-of-equation} הזה. | medium |
| 81 | [he.json:moveMoreSupport]<br>[he.json:rowEscalation]<br>[he.json:moveLessSupport]<br>[he.json:rowDeEscalation] | מעבר לתמיכה רבה יותר<br>מעבר לתמיכה רבה יותר<br>מעבר לתמיכה פחותה<br>מעבר לתמיכה פחותה | The quantity-of-support phrasing reads as translated. Keep the mirrored event names in teacher view. | register | should-fix | מעבר להנחיה צמודה יותר<br>מעבר להנחיה צמודה יותר<br>מעבר להנחיה מצומצמת יותר<br>מעבר להנחיה מצומצמת יותר | medium |
| 82 | [mock_replies.yaml:scenarios[sc-P06].steps[1].messages[0].he] | בסדר, נלך צעד אחר צעד. צעד ראשון: ה{term:height} ל{term:base-of-shape} יוצר עם ה{term:base-of-shape} {term:angle} ישרה. מבין $6$ ו-$7$, איזה מהם הוא ה{term:height}? | Perpendicularity is a helpful geometric cue, but the problem gives no visual marking and directly names the height. Tie the hint to the evidence the learner actually has. | math | should-fix | נתחיל במה שכתוב בשאלה. ה{term:height} ל{term:base-of-shape} יוצר עם ה{term:base-of-shape} {term:angle} ישרה. מבין $6$ ו-$7$, איזה אורך נתון בשאלה בתור ה{term:height}? | high |
| 83 | [he.json:rowEscalationDetail] | מ{from} ל{to}. סיבה: {reason} | Bare prefixes assume every runtime value inflects cleanly. Field labels also make the transition easier to scan. | grammar | optional | לפני: {from}. אחרי: {to}. סיבה: {reason} | medium |
| 84 | [teacher_strings.yaml:templates.function-grapher.he] | מערכת צירים | Names the coordinate system. The teacher label should identify the graphing activity, parallel to the equation tool's activity label. | terminology | optional | שרטוט גרפים | medium |
| 85 | [glossary:geometric-drawing]<br>[teacher_strings.yaml:templates.geometry-construction.he] | שרטוט גיאומטרי<br>שרטוט גיאומטרי | Standardize the full spelling in the canonical entry and the teacher template. The current spelling is familiar in older school material. | spelling | optional | שרטוט גאומטרי | medium |
| 86 | [num-8-percent-applications.yaml:problems[prob-pc-c4].statement.he] | מחיר מוצר ירד ב-$20\%$. באיזה אחוז צריך להעלות את המחיר החדש כדי לחזור למחיר המקורי? | The wording for an unknown percentage increase is awkward. | register | optional | מחיר מוצר ירד ב-$20\%$. בכמה אחוזים צריך להעלות את המחיר החדש כדי לחזור למחיר המקורי? | high |
| 87 | [personas.yaml:personas[P02].scenario.turns[2].student.utterance_he]<br>[personas.yaml:personas[P03].scenario.turns[2].student.utterance_he]<br>[personas.yaml:personas[P06].scenario.turns[1].student.utterance_he] | לא יודע<br>תגיד לי את התשובה<br>אין לי מושג | All supplied turns are plausible. The three examples give little coverage of feminine forms, informal variants or requests for a hint. Add parallel variants where the same intent can be preserved. | realism | optional | לא יודעת / אין לי שמץ / נתקעתי<br>תגידי לי את התשובה / נו תגיד מה יצא / מה התשובה פליז<br>אין לי מושג איך מתחילים / אני תקועה / אפשר רמז? | medium |
| 88 | [he.json:grade_7]<br>[he.json:grade_8]<br>[he.json:grade_9]<br>[he.json:sourceSpec] | ז<br>ח<br>ט<br>סיכום עזר לכיתה ח (לא רשמי) | Add the conventional geresh for grade letters in running Hebrew and reuse it in isolated labels if these labels supply the grade in the composed heading. | spelling | optional | ז׳<br>ח׳<br>ט׳<br>סיכום עזר לכיתה ח׳ (לא רשמי) | medium |
| 89 | [he.json:rowArtifact]<br>[he.json:artifactRowCollapsed] | אינטראקציה בכלי<br>{tool}: עוד {n} אינטראקציות | The internal event name carries over as an unnecessary loanword beside the plain-language teacher heading. | register | optional | פעולה בכלי<br>{tool}: פעולות נוספות ({n}) | high |
| 90 | [glossary:converse-theorem] | המשפט ההפוך | The familiar term is sound. The standalone form takes the article from the surrounding sentence, which prevents double definiteness when a placeholder is prefixed. | grammar | optional | משפט הפוך | medium |

### 3. Glossary verdicts

equation: ok  
unknown: ok  
variable: ok  
algebraic-expression: ok  
term-algebraic: ok  
collecting-like-terms: ok  
coefficient: ok  
expanding-brackets: ok  
distributive-law: ok  
solution-of-equation: change: פתרון של משוואה  
word-problem: ok  
coordinate-plane: ok  
axis: ok  
direct-proportion: change: יחס ישר  
linear-function: ok, alternative also fine: פונקציה ליניארית  
slope: ok  
intersection-point: ok  
system-of-equations: ok  
inequality: ok, alternative also fine: אי־שוויון  
factoring: ok  
quadratic-equation: ok  
parabola: ok  
vertex: ok, alternative also fine: קדקוד  
algebraic-fraction: ok  
number-line: ok  
negative-number: ok  
positive-number: ok  
integer: ok  
absolute-value: ok  
opposite-number: ok  
order-of-operations: ok  
fraction: ok  
numerator: ok  
denominator: ok  
mixed-number: ok  
common-denominator: ok  
decimal-fraction: ok  
ratio: ok  
proportion: ok  
percent: ok  
power: ok  
base: ok  
exponent: ok  
square-root: ok  
root: ok  
angle: ok  
angle-bisector: ok  
vertical-angles: ok, alternative also fine: זוויות קדקודיות  
adjacent-angles: ok  
parallel-lines: ok  
corresponding-angles: ok  
alternate-angles: ok  
triangle: ok  
isosceles-triangle: ok  
equilateral-triangle: ok  
right-triangle: ok  
exterior-angle: ok  
quadrilateral: ok  
parallelogram: ok  
trapezoid: ok  
perimeter: ok  
area: ok  
height: ok  
circle: ok  
radius: ok  
diameter: ok  
pythagorean-theorem: ok  
hypotenuse: ok  
leg: ok  
triangle-congruence: ok  
triangle-similarity: ok  
central-angle: ok  
inscribed-angle: ok  
volume: ok  
surface-area: ok  
ratio-division: ok  
scale: ok  
percent-increase: ok  
percent-decrease: ok  
vat: ok, alternative also fine: מע״מ  
original-quantity: change: הכמות המקורית  
rational-number: ok, alternative also fine: מספר רציונלי  
irrational-number: ok, alternative also fine: מספר אי־רציונלי  
perfect-square: unsure  
frequency: ok  
relative-frequency: ok  
frequency-table: ok, alternative also fine: טבלת שכיחות  
bar-chart: ok, alternative also fine: דיאגרמת מקלות (for a stick-style discrete chart)  
pie-chart: ok, alternative also fine: דיאגרמת עיגול  
mode: ok  
median: ok  
mean: ok  
data-range: ok  
random-experiment: ok  
sample-space: ok  
event: ok  
certain-event: ok  
impossible-event: ok  
complementary-event: ok  
probability: ok  
rate-of-change: ok  
increasing-function: ok  
decreasing-function: ok  
constant-function: ok  
zero-of-function: change: ערך האפס של הפונקציה  
positivity-domain: ok  
substitution-domain: ok  
common-factor: ok  
substitution-method: ok  
elimination-method: ok, alternative also fine: שיטת החיבור והחיסור  
no-solution: ok, alternative also fine: אין פתרונות  
infinite-solutions: ok, alternative also fine: אינסוף פתרונות למשוואה  
ordered-pair: ok  
congruent-triangles: ok  
vertex-correspondence: ok  
corresponding-parts-congruent: change: הצלעות המתאימות במשולשים חופפים שוות  
sas: ok, alternative also fine: צלע–זווית–צלע (צ.ז.צ)  
asa: ok, alternative also fine: זווית–צלע–זווית (ז.צ.ז)  
sss: ok, alternative also fine: צלע–צלע–צלע (צ.צ.צ)  
aa-similarity: ok, alternative also fine: זווית–זווית (ז.ז)  
included-angle: ok  
median-triangle: ok  
base-of-shape: ok  
legs-of-isosceles: ok  
coincide: ok  
similarity-ratio: ok  
corresponding-sides: ok  
similar-polygons: ok  
converse-theorem: change: משפט הפוך  
diagonal: ok  
cuboid: ok  
cylinder: ok  
lateral-surface: ok  
net: ok  
square-unit: ok, alternative also fine: סמ״ר  
cubic-unit: ok, alternative also fine: סמ״ק  
minus-sign: ok  
sign: ok  
addition: ok  
subtraction: ok  
multiplication: ok  
division: ok  
sum: ok  
difference: ok  
product: ok  
square-power: ok  
square-shape: ok  
rectangle: ok  
equals-sign: ok  
pattern: ok  
zero-product-property: change: כלל מכפלת האפס  
cancel: ok  
factor: ok  
interior-angle: ok  
side-of-polygon: ok  
arc: ok  
sine: ok  
cosine: ok  
function: ok  
line: ok  
point: ok  
graph: ok  
table: ok  
price: ok  
kilometer: ok, alternative also fine: ק״מ  
centimeter: ok, alternative also fine: ס״מ  
shekel: ok, alternative also fine: ש״ח  
consecutive-integers: ok  
side-of-equation: ok  
substitution: ok  
add-verb: ok  
subtract-verb: ok, alternative also fine: להפחית (when describing a decrease)  
multiply-verb: ok, alternative also fine: להכפיל  
divide-verb: ok  
take-root-verb: ok  
isolate-unknown-verb: ok  
reverse-inequality-sign-verb: ok  
open-circle: ok, alternative also fine: עיגול פתוח  
closed-circle: ok, alternative also fine: עיגול סגור  
ray: ok  
time: ok  
distance: ok  
both-sides: ok, alternative also fine: שני צדי המשוואה  
adding-equations: ok  
subtracting-equations: ok  
solving-equations: ok  
geometric-drawing: change: שרטוט גאומטרי  
trigonometry: ok  
tangent: ok  
thales-theorem: ok  
proof: ok  
rhombus: ok  

### 4. Open questions

1. **Vertex — medium confidence for textbook prevalence, high for the app choice.** Keep קודקוד, קודקודים and זוויות קודקודיות in unpointed app text. The Academy lists קָדְקוֹד with קודקוד as the unpointed representation, and an available textbook sample uses קודקוד. The Ministry program also contains short-form examples. I could not establish the dominant choice across current editions. [Academy terminology entry](https://terms.hebrew-academy.org.il/munnah/39725_2) · [Matematika Meshulevet textbook sample](https://stweizmann.proj.ac.il/wp-content/uploads/sites/46/2016/08/u32-1.pdf#page=21) · [Ministry syllabus](https://meyda.education.gov.il/files/Curriculum/math_7_9.pdf)
2. **Rational, frequency table and bar chart — medium confidence.** Prefer רציונלי and אי־רציונלי for new editorial copy. The longer spellings in the supplied Ministry-based wording are recognizable, so either editorial choice calls for consistency across the glossary and topic map. Both טבלת שכיחות and טבלת שכיחויות are natural. Keep דיאגרמת עמודות for bars. דיאגרמת מקלות is familiar for stick-style displays and some school materials use it broadly, so check the drawing before using it as a synonym.
3. **Linear function — high confidence.** Use פונקציה קווית. פונקציה ליניארית is understood, and the former is the grade 8 wording in both the Ministry material and the Weizmann series. [Ministry syllabus](https://meyda.education.gov.il/files/Curriculum/math_7_9.pdf#page=52) · [Weizmann grade 8 practice index](https://stweizmann.proj.ac.il/math-rehovot/book_exersices_h/)
4. **Direct proportion — high confidence.** Use יחס ישר as the headword. קשר ישר is understandable in context, and פרופורציה ישרה is recognizable. The Ministry uses יחס ישר for the constant-ratio relationship and פרופורציה for equal ratios of pairs of values. [Ministry syllabus](https://meyda.education.gov.il/files/Curriculum/math_7_9.pdf)
5. **Variable and unknown — high confidence.** Keep both. Use משתנה for a quantity taking values, such as either coordinate in a function, and נעלם for a quantity to determine when solving an equation or system. In an inequality, משתנה is natural when discussing trial values and נעלם is natural in a title about solving. A letter can have both roles in the same lesson. [Ministry grade 7 program](https://meyda.education.gov.il/files/Tochniyot_Limudim/Math/Hatab/7.pdf) · [Ministry grade 8 syllabus](https://meyda.education.gov.il/files/Curriculum/math_7_9.pdf)
6. **Inequality — high confidence.** Keep אי-שוויון and אי-שוויונות. The Hebrew maqaf (אי־שוויון, אי־שוויונות) is a typographic option if the app standardizes it and input matching accepts the ordinary hyphen and space. The unhyphenated form is readable and common enough in typed input.
7. **Solving systems — medium confidence.** Keep שיטת ההצבה. Both שיטת השוואת המקדמים and שיטת החיבור והחיסור are understandable school labels. The former describes arranging equal or opposite coefficients, and the latter describes the operation that eliminates the unknown. For a worked instruction, say which equations to add or subtract and what cancels. I am unsure which heading predominates in the target textbook series.
8. **Proof and abbreviations — high confidence for the criterion names, low for the local proof practice.** Grade 8 students meet the congruence criteria, including צלע–זווית–צלע. The Ministry's grade 8 congruence unit is described as pre-deductive and includes requests to justify answers. A class may still meet טענה and נימוק without being required to follow a two-column proof format. Keep the full name on first use. The dotted criterion mnemonic צ.ז.צ is recognizable and does not need a second punctuation system. If the class uses the sides and angles acronyms, print צמב״ח and זמב״ח with Hebrew gershayim. The ASCII quote is a plain-text equivalent. In student text, spell out the corresponding-sides and corresponding-angles claims. [Ministry syllabus](https://meyda.education.gov.il/files/Curriculum/math_7_9.pdf)
9. **Number line — medium confidence.** Keep עיגול ריק and עיגול מלא with the existing inclusion explanations. עיגול פתוח and עיגול סגור are understandable alternatives. The mathematical term קרן is appropriate for the shaded half-line. In instruction, emphasize the boundary and which values are included. I am unsure which marker names the target school series prints.
10. **Grouping — high confidence for the located entry.** הקבצה means an actual school instructional group or the practice of grouping. The only occurrence as an interface label is the cause of a threshold adjustment, not a misconception category. Use רמת התרגול if the cause is the selected app level. For a specific mathematical misconception about grouping, name the operation, such as קיבוץ איברים, and use כינוס איברים דומים only when that is the concept.
11. **Help ladder — high confidence.** Keep שאלות מכוונות, הדרכה צעד אחר צעד, שאלה קלה יותר, שאלת תרגול and פתרון מלא. The distinction between an easier intermediate question and a practice question is clear enough. Keep the student divider עוד שאלה בנושא.
12. **Track names — medium confidence.** בסיסית / רגילה / מתקדמת sound natural with the feminine label רמה. They describe app difficulty. A school may use lettered groups or levels such as הקבצה א׳ / ב׳ or רמה א׳ / ב׳, and naming depends on the school. יחידות is associated with upper-secondary matriculation and is inappropriate for the grade 8 picker. Keep the current names for app practice levels. [Mishbetzet grade 8 materials with lettered levels](https://www.survey.mishbetzet.co.il/?id=180)

### 5. What you could not judge

- A practising teacher using the target edition should confirm the preferred systems heading, the printed number-line markers, the classroom term for a perfect-square integer (best guess at low confidence: מספר ריבועי, explained as ריבוע של מספר שלם), and whether the proof acronyms or a two-column layout are taught in that class.
- Confirm grade and track assignment for P04 and the current local pacing for advanced algebra. The handoff gives the questions and the intended product scope, but omits the complete persona eligibility metadata.
- The table values for the linear-function item, answer keys, diagram payloads, step triggers and rendered RTL or screen-reader output are absent. I could check the supplied equations and worked arithmetic, but could not verify that every answer is keyed to its intended item or that text fallbacks carry every required given.
- The student cue suggestions are editorial judgments about plausible chat. Actual coverage, normalization, and false positive rates require matcher behavior and student data. In particular, check whether a request for clarification, a punctuation-only turn, and an explicit request for a worked example trigger the intended response.
- The text makes claims about information being sent or deleted. I reviewed how those claims read. Their factual accuracy depends on the app behavior and deployment, which the handoff does not establish.
