# Curriculum Specification: Mathematics — Grade 8 (כיתה ח') — State of Israel (Ministry of Education)

## 1. Agent System Metadata & Pedagogical Context
* **Target Audience:** AI Course Generation Agent (Instructional Design, Content Generation, Assessment Engine).
* **Jurisdiction & Authority:** Ministry of Education (משרד החינוך), Pedagogical Secretariat (המזכירות הפדגוגית), Mathematics Superintendence (הפיקוח על הוראת המתמטיקה).
* **Curriculum Version:** Updated Middle School Curriculum (תוכנית הלימודים המעודכנת לחטיבת הביניים — 4-domain structure, aligned with current annual teaching distributions / פריסות הוראה).
* **Language of Instruction:** Hebrew (`he-IL`). All mathematical terminology must strictly adhere to official Israeli Ministry of Education nomenclature.
* **Differentiation Tracks (הקבצות):**
  * **Track A (מצוינות / מוגבר - Excellence/Accelerated):** Full curriculum + deeper algebraic complexity (fractional equations with variables in denominator optionally introduced, complex multi-step geometric proofs, parameter questions in linear functions).
  * **Track B (רגיל - Standard):** Core curriculum as detailed in this document.
  * **Track C (מצומצם / בסיסי - Basic/Foundational):** Focus on concrete numerical models, visual function interpretation, 1-2 step geometric proofs, reduced algebraic manipulation complexity.
* **Cross-Cutting Competencies (מיומנויות רוחב - PISA & Meitzav/תנופה aligned):**
  * Mathematical Modeling (מידול מתמטי): Translating real-world Hebrew word problems into mathematical representations.
  * Multiple Representations (ריבוי ייצוגים): Seamless transition between Verbal (מילולי), Numerical/Tabular (טבלאי), Algebraic (אלגברי), and Graphical (גרפי) forms.
  * Deductive Reasoning (הנמקה דדוקטיבית): Structured two-column or paragraph proofs (`טענה` | `נימוק`).

---

## 2. Structural Domain Breakdown (תחומי תוכן)

### Domain 1: Numerical Domain (תחום מספרי)

#### Topic 1.1: Ratio, Proportion, and Scale (יחס, פרופורציה וקנה מידה)
* **Prerequisites:** Fractions, decimals, basic division, unit conversions (cm, m, km).
* **Subtopics & Learning Objectives:**
  1. **Concept of Ratio (מושג היחס):** Writing ratios ($a:b$), simplifying ratios to lowest integer terms, equivalent ratios, order sensitivity ($a:b \neq b:a$).
  2. **Division in a Given Ratio (חלוקה ביחס נתון):** Splitting a total quantity $T$ into parts according to $a:b$ or $a:b:c$ using the unit-part method ($x$) or fraction method ($\frac{a}{a+b} \cdot T$).
  3. **Proportion (פרופורציה):** Equality of two ratios ($\frac{a}{b} = \frac{c}{d}$), cross-multiplication property ($a \cdot d = b \cdot c$), solving missing-term proportions, direct proportion word problems.
  4. **Scale (קנה מידה):** Understanding map/blueprint scales ($1:N$), converting between drawing distance and real-world distance, unit consistency enforcement.
* **Canonical Examples (Hebrew):**
  * *Division in Ratio:* "חילקו 180 ש"ח בין דנה ליוסי ביחס של $2:7$. כמה כסף קיבל כל אחד?" (Solution: $2x + 7x = 180 \Rightarrow x = 20 \Rightarrow 40\text{ ש"ח}, 140\text{ ש"ח}$).
  * *Scale:* "קנה המידה של מפה הוא $1:50,000$. המרחק במפה בין שני יישובים הוא $4\text{ ס"מ}$. מהו המרחק האמיתי בקילומטרים?" (Solution: $4 \times 50,000 = 200,000\text{ ס"מ} = 2,000\text{ מ'} = 2\text{ ק"מ}$).
* **Common Student Errors (for Distractor Generation):**
  * Failing to convert units in scale problems (answering $200,000\text{ km}$).
  * Dividing the total by one part of the ratio instead of the sum of parts ($180 \div 2$ and $180 \div 7$).

#### Topic 1.2: Percentages (אחוזים)
* **Prerequisites:** Fractions, decimals, ratio and proportion.
* **Subtopics & Learning Objectives:**
  1. **Representation Conversions:** Converting between percentage ($p\%$), fraction ($\frac{p}{100}$), and decimal ($0.01p$), including percentages $>100\%$ and $<1\%$.
  2. **The Three Core Percentage Problems:**
     * Finding the percentage value (מציאת ערך האחוז): $\text{Part} = \text{Whole} \times \frac{p}{100}$.
     * Finding the percentage rate (מציאת האחוז): $p\% = \frac{\text{Part}}{\text{Whole}} \times 100\%$.
     * Finding the whole / base quantity (מציאת השלם / הכמות היסודית): $\text{Whole} = \frac{\text{Part}}{p/100}$.
  3. **Percentage Change (התייקרות והוזלה):** Calculating new price after increase ($W \cdot (1 + \frac{p}{100})$) or decrease ($W \cdot (1 - \frac{p}{100})$), finding original price before discount/tax (מע"מ), sequential percentage changes.
* **Canonical Examples (Hebrew):**
  * *Reverse Percentage (Finding Whole):* "לאחר הנחה של $20\%$, מחיר חולצה הוא $120\text{ ש"ח}$. מה היה מחירה המקורי?" (Solution: $0.8x = 120 \Rightarrow x = 150\text{ ש"ח}$).
  * *Sequential Change:* "מחיר מוצר עלה ב-$10\%$ ולאחר מכן ירד ב-$10\%$. האם מחירו חזר למחיר המקורי? נמקו." (Solution: $1.1 \times 0.9 = 0.99 \Rightarrow$ ירד ב-$1\%$).
* **Common Student Errors:**
  * Calculating $20\%$ of the *discounted* price and adding it back ($120 + 0.2 \times 120 = 144$ instead of $150$).
  * Assuming $+10\%$ followed by $-10\%$ cancels out to $0\%$.

#### Topic 1.3: Square Roots and Irrational Numbers (שורש ריבועי ומספרים אי-רציונליים)
* **Prerequisites:** Exponents (powers of 2 from 7th grade), order of operations, number line.
* **Subtopics & Learning Objectives:**
  1. **Square Root Operation:** Definition of $\sqrt{a}$ for $a \ge 0$ (principal non-negative root). Memorization of perfect squares up to $15^2 = 225$ (and $20^2 = 400$).
  2. **Properties of Square Roots:** $\sqrt{a \cdot b} = \sqrt{a} \cdot \sqrt{b}$ and $\sqrt{\frac{a}{b}} = \frac{\sqrt{a}}{\sqrt{b}}$ ($a \ge 0, b > 0$). Emphasizing that $\sqrt{a + b} \neq \sqrt{a} + \sqrt{b}$.
  3. **Estimation & Number Line:** Bounding non-perfect square roots between consecutive integers (e.g., $4 < \sqrt{19} < 5$).
  4. **Real Number System Expansion:** Distinguishing rational numbers ($\mathbb{Q}$, terminating/repeating decimals) from irrational numbers ($\mathbb{I}$, e.g., $\sqrt{2}, \pi$), forming the Real Numbers ($\mathbb{R}$).
* **Canonical Examples (Hebrew):**
  * *Order of Operations & Properties:* "חשבו ללא מחשבון: $\sqrt{16 + 9} + \sqrt{16} + \sqrt{9}$" (Solution: $\sqrt{25} + 4 + 3 = 5 + 4 + 3 = 12$).
  * *Estimation:* "בין אילו שני מספרים שלמים עוקבים נמצא המספר $\sqrt{53}$?" (Solution: $\sqrt{49} < \sqrt{53} < \sqrt{64} \Rightarrow 7 < \sqrt{53} < 8$).
* **Common Student Errors:**
  * Distributing the radical over addition: $\sqrt{16 + 9} = 4 + 3 = 7$.
  * Confusing $\sqrt{x} = 9$ with $x^2 = 9$ (writing $\sqrt{9} = \pm 3$ instead of $3$).

---

### Domain 2: Algebraic Domain (תחום אלגברי)

#### Topic 2.1: The Linear Function (הפונקציה הקווית)
* **Prerequisites:** Cartesian coordinate system (מערכת צירים קרטזית), plotting points, algebraic expressions and substitution.
* **Subtopics & Learning Objectives:**
  1. **Concept of Function:** Input-output relation, domain (תחום), range (טווח), reading qualitative graphs (rate of change, constant intervals).
  2. **Linear Function Equation:** $y = mx + b$ (or $f(x) = mx + b$).
  3. **Parameters $m$ and $b$:**
     * Slope $m$ (שיפוע): Rate of change $\frac{\Delta y}{\Delta x} = \frac{y_2 - y_1}{x_2 - x_1}$. $m > 0$ (פונקציה עולה), $m < 0$ (פונקציה יורדת), $m = 0$ (פונקציה קבועה).
     * Y-intercept $b$: Intersection point with $y$-axis $(0, b)$.
  4. **Function Analysis (חקירת פונקציה קווית):**
     * Intersection with axes: $y$-axis $(0, b)$ and $x$-axis / zero of the function (נקודת אפס: $mx + b = 0 \Rightarrow x = -\frac{b}{m}$).
     * Positivity and negativity domains (תחומי חיוביות ושליליות): Intervals of $x$ where $f(x) > 0$ and $f(x) < 0$.
  5. **Finding the Equation of a Line:** Given slope $m$ and point $(x_1, y_1)$; given two points $(x_1, y_1)$ and $(x_2, y_2)$; given a graph or table of values.
  6. **Relative Position of Lines:** Parallel lines ($m_1 = m_2, b_1 \neq b_2$), intersecting lines ($m_1 \neq m_2$), coinciding lines ($m_1 = m_2, b_1 = b_2$).
  7. **Piecewise / Applied Linear Graphs:** Modeling real-world scenarios (mobile plans, water tank filling/draining, distance-time graphs).
* **Canonical Examples (Hebrew):**
  * *Full Investigation:* "נתונה הפונקציה $y = -2x + 6$. א. מהו שיפוע הישר? ב. מצאו את נקודות החיתוך עם הצירים. ג. לאילו ערכי $x$ הפונקציה חיובית? ד. רשמו משוואת ישר המקביל לישר הנתון ועובר דרך הנקודה $(0, -4)$."
  * *Finding Equation:* "מצאו את משוואת הישר העובר דרך הנקודות $A(2, 5)$ ו-$B(4, 11)$." (Solution: $m = \frac{11-5}{4-2} = 3 \Rightarrow 5 = 3(2) + b \Rightarrow b = -1 \Rightarrow y = 3x - 1$).
* **Common Student Errors:**
  * Inverting the slope formula: $m = \frac{x_2 - x_1}{y_2 - y_1}$.
  * Writing positivity domain in terms of $y$ instead of $x$ (e.g., writing $y > 0$ instead of $x < 3$).

#### Topic 2.2: Algebraic Technique, First-Degree Equations, and Inequalities (טכניקה אלגברית, משוואות ואי-שוויונות ממעלה ראשונה)
* **Prerequisites:** Order of operations, directed numbers (מספרים מכוונים), basic equations from 7th grade.
* **Subtopics & Learning Objectives:**
  1. **Algebraic Manipulation:** Distributive law $a(b + c) = ab + ac$, subtracting parenthetical expressions $-(a - b) = -a + b$, combining like terms (כינוס איברים דומים).
  2. **First-Degree Equations in One Variable:** Equations with parentheses and numeric denominators (מכנים מספריים).
  3. **Solution Types:** Unique solution ($x = k$), infinite solutions / identity ($0 = 0$, כל $x$), no solution / contradiction ($0 = k, k \neq 0$, אף $x$).
  4. **Linear Inequalities (אי-שוויונות ממעלה ראשונה):** Symbols ($<, >, \le, \ge$), preservation of inequality under addition/subtraction and multiplication/division by positive numbers, **reversal of inequality sign when multiplying/dividing by a negative number**. Graphing solutions on a number line (open vs. closed circles). Connection to graphical positivity/negativity of linear functions.
  5. **Word Problems:** Age, numbers, geometry perimeters/areas, and consumer/budget problems modeled via equations and inequalities.
* **Canonical Examples (Hebrew):**
  * *Equation with Denominators:* "פתרו את המשוואה: $\frac{2x - 1}{3} - \frac{x + 2}{2} = 1$" (Solution: Multiply by $6 \Rightarrow 2(2x-1) - 3(x+2) = 6 \Rightarrow 4x - 2 - 3x - 6 = 6 \Rightarrow x = 14$).
  * *Inequality with Sign Flip:* "פתרו את אי-השוויון והציגו את הפתרון על ציר המספרים: $5 - 3x \ge 17$" (Solution: $-3x \ge 12 \Rightarrow x \le -4$).
* **Common Student Errors:**
  * Sign error on negative fraction numerators: $-\frac{x+2}{2} \rightarrow -x + 2$ instead of $-x - 2$.
  * Forgetting to flip the inequality sign when dividing by a negative coefficient.

#### Topic 2.3: Systems of Linear Equations in Two Variables (מערכת משוואות ליניאריות בשני נעלמים)
* **Prerequisites:** Linear equations in one variable, linear function graphing.
* **Subtopics & Learning Objectives:**
  1. **Meaning of Solution:** Ordered pair $(x, y)$ satisfying both equations simultaneously; geometric interpretation as the intersection point of two lines.
  2. **Graphical Solution:** Plotting both lines and reading intersection coordinates.
  3. **Algebraic Solution Methods:**
     * Substitution method (שיטת ההצבה).
     * Elimination / Coefficient comparison method (שיטת השוואת המקדמים / חיבור וחיסור משוואות).
  4. **Classification of Systems:** Consistent independent (פתרון יחיד - ישרים נחתכים), inconsistent (אין פתרון - ישרים מקבילים), consistent dependent (אינסוף פתרונות - ישרים מתלכדים).
  5. **Two-Variable Word Problems:** Pricing of two items, mixture/quantity problems, digit problems, perimeter problems.
* **Canonical Examples (Hebrew):**
  * *Elimination Method:* "פתרו את מערכת המשוואות: $\begin{cases} 3x + 2y = 16 \\ 5x - 2y = 8 \end{cases}$" (Solution: Add equations $\Rightarrow 8x = 24 \Rightarrow x = 3, y = 3.5$).
  * *Word Problem:* "מחיר 3 מחברות ו-2 עטים הוא $26\text{ ש"ח}$. מחיר 2 מחברות ו-4 עטים הוא $28\text{ ש"ח}$. מהו מחיר מחברת ומהו מחיר עט?"
* **Common Student Errors:**
  * Solving for $x$ and forgetting to substitute back to find $y$ (or writing the pair in reverse order $(y, x)$).

---

### Domain 3: Geometric Domain (תחום גאומטרי)

#### Topic 3.1: Triangle Congruence and Deductive Reasoning (חפיפת משולשים והנמקה דדוקטיבית)
* **Prerequisites:** Angles (adjacent/צמודות, vertical/קודקודיות, alternate/מתחלפות, corresponding/מתאימות, co-interior/חד-צדדיות), angle sum in a triangle ($180^\circ$), exterior angle theorem (זווית חיצונית למשולש).
* **Subtopics & Learning Objectives:**
  1. **Congruence Concept & Notation:** $\triangle ABC \cong \triangle DEF$. Strict vertex correspondence (התאמת קודקודים), CPCTC (צלעות מתאימות במשולשים חופפים שוות / זוויות מתאימות במשולשים חופפים שוות - צמב"ח / זמב"ח).
  2. **The Three Congruence Theorems:**
     * SAS (צלע-זווית-צלע - צ.ז.צ): Two sides and the included angle.
     * ASA (זווית-צלע-זווית - ז.צ.ז): Two angles and the included side (also AAS via angle sum).
     * SSS (צלע-צלע-צלע - צ.צ.צ): Three pairs of corresponding equal sides.
  3. **Formal Deductive Proof Writing:** Structuring proofs using `טענה` (Claim) and `נימוק` (Justification/Reason), distinguishing Given (נתון) from Prove (צ"ל - צריך להוכיח).
* **Canonical Examples (Hebrew):**
  * *Proof Task:* "נתון: הקטעים $AB$ ו-$CD$ חוצים זה את זה בנקודה $O$. הוכיחו: $\triangle AOC \cong \triangle BOD$ וכן $AC \parallel BD$."
  * *Proof Structure Requirement:* Must cite $AO = BO$ (נתון - הגדרת חוצה קטע), $\angle AOC = \angle BOD$ (זוויות קודקודיות שוות), $CO = DO$ (נתון) $\Rightarrow$ חפיפה לפי צ.ז.צ $\Rightarrow \angle A = \angle B$ (זמב"ח) $\Rightarrow AC \parallel BD$ (זוויות מתחלפות שוות בין ישרים).
* **Common Student Errors:**
  * Using SSA (צ.צ.ז) or AAA (ז.ז.ז) as congruence criteria.
  * Mismatching vertex order in congruence statements (e.g., writing $\triangle ABC \cong \triangle DEF$ when $A$ corresponds to $E$).

#### Topic 3.2: Isosceles Triangles and Special Segments in Triangles (משולש שווה שוקיים וקווים מיוחדים במשולש)
* **Prerequisites:** Triangle congruence, angle theorems.
* **Subtopics & Learning Objectives:**
  1. **Special Segments (קווים מיוחדים במשולש):**
     * Altitude / Height (גובה): Perpendicular from vertex to opposite side (or its extension in obtuse triangles).
     * Median (תיכון): Segment from vertex to midpoint of opposite side.
     * Angle bisector (חוצה זווית): Ray/segment bisecting an interior angle.
  2. **Isosceles Triangle Properties (משולש שווה שוקיים - מש"ש):**
     * Base angles are equal (במשולש שווה שוקיים הזוויות מול השוקיים שוות).
     * Coincidence of special segments: In an isosceles triangle, the angle bisector of the vertex angle, the median to the base, and the altitude to the base coincide (מתלכדים).
  3. **Converse Theorems:** If two angles in a triangle are equal, the opposite sides are equal (isosceles); if two special segments to a side coincide, the triangle is isosceles.
  4. **Equilateral Triangle (משולש שווה צלעות):** All sides equal, all angles $60^\circ$.
* **Canonical Examples (Hebrew):**
  * *Angle Calculation:* "במשולש שווה שוקיים $ABC$ ($AB = AC$), זווית הראש $\angle A = 40^\circ$. $AD$ הוא חוצה זווית הראש. חשבו את $\angle B$ ואת $\angle ADB$." (Solution: $\angle B = 70^\circ$, $AD$ הוא גם גובה לבסיס ולכן $\angle ADB = 90^\circ$).

#### Topic 3.3: Pythagorean Theorem (משפט פיתגורס)
* **Prerequisites:** Right triangles (משולש ישר זווית), legs (ניצבים) vs. hypotenuse (יתר), square roots, area of triangles and quadrilaterals.
* **Subtopics & Learning Objectives:**
  1. **Direct Theorem:** In a right triangle, $a^2 + b^2 = c^2$ (סכום ריבועי הניצבים שווה לריבוע היתר). Common Pythagorean triples: $(3,4,5), (5,12,13), (8,15,17), (7,24,25)$ and multiples.
  2. **Converse Theorem (המשפט ההפוך):** If $a^2 + b^2 = c^2$ in a triangle, the triangle is a right triangle opposite side $c$.
  3. **Geometric Applications:** Finding altitudes and areas in isosceles/equilateral triangles, diagonals in rectangles/squares/rhombuses, distance between two points in the Cartesian plane.
* **Canonical Examples (Hebrew):**
  * *Isosceles Triangle Area:* "שוקי משולש שווה שוקיים הן $13\text{ ס"מ}$ כל אחת, ואורך הבסיס הוא $10\text{ ס"מ}$. חשבו את שטח המשולש." (Solution: Altitude to base bisects base into $5\text{ ס"מ}$ and $5\text{ ס"מ}$. $h = \sqrt{13^2 - 5^2} = \sqrt{144} = 12\text{ ס"מ}$. $S = \frac{10 \times 12}{2} = 60\text{ סמ"ר}$).
* **Common Student Errors:**
  * Adding squares when the hypotenuse is given ($a^2 + c^2 = b^2$ instead of $c^2 - a^2 = b^2$).

#### Topic 3.4: Triangle Similarity (דמיון משולשים)
* **Prerequisites:** Ratio and proportion, parallel lines angle properties, triangle congruence.
* **Subtopics & Learning Objectives:**
  1. **Similarity Concept:** $\triangle ABC \sim \triangle DEF$. Corresponding angles are equal, corresponding sides are proportional with similarity ratio $k$ (יחס הדמיון).
  2. **Similarity Theorems:**
     * AA (ז.ז): Two pairs of corresponding angles equal.
     * SAS (צ.ז.צ): Two pairs of corresponding sides proportional and the included angles equal.
     * SSS (צ.צ.צ): Three pairs of corresponding sides proportional.
  3. **Calculations in Similar Triangles:** Finding missing side lengths, perimeter ratio ($= k$), area ratio ($= k^2$).
* **Canonical Examples (Hebrew):**
  * *Nested Triangles (Parallel Line):* "במשולש $ABC$ נתון $DE \parallel BC$. $AD = 4\text{ ס"מ}$, $DB = 6\text{ ס"מ}$, $DE = 6\text{ ס"מ}$. חשבו את אורך $BC$." (Solution: $\triangle ADE \sim \triangle ABC$ לפי ז.ז. $\frac{AD}{AB} = \frac{DE}{BC} \Rightarrow \frac{4}{10} = \frac{6}{BC} \Rightarrow BC = 15\text{ ס"מ}$).
* **Common Student Errors:**
  * Using part-to-part ratio $\frac{AD}{DB} = \frac{4}{6}$ instead of part-to-whole $\frac{AD}{AB} = \frac{4}{10}$ when calculating bases $DE$ and $BC$.

#### Topic 3.5: Solid Geometry — The Cylinder (הנדסת המרחב — הגליל)
* **Prerequisites:** Circle circumference ($P = 2\pi r = \pi d$) and area ($S = \pi r^2$), rectangle area, volume of prisms ($V = S_{\text{base}} \cdot h$).
* **Subtopics & Learning Objectives:**
  1. **Properties & Net (פריסה):** Right circular cylinder consists of two congruent circular bases and a curved lateral surface whose net is a rectangle of dimensions $2\pi r \times h$.
  2. **Surface Area & Volume Formulas:**
     * Lateral Surface Area (שטח מעטפת): $S_{\text{מעטפת}} = 2\pi r h$.
     * Total Surface Area (שטח פנים כולל): $S_{\text{פנים}} = 2\pi r h + 2\pi r^2$.
     * Volume (נפח): $V = \pi r^2 h$.
  3. **Inverse Problems:** Finding height $h$ or radius $r$ given volume or lateral area; open-top cylinders (single base).
* **Canonical Examples (Hebrew):**
  * *Volume & Surface Area:* "רדיוס הבסיס של גליל הוא $5\text{ ס"מ}$ וגובהו $10\text{ ס"מ}$. חשבו את נפח הגליל ואת שטח הפנים שלו (השאירו את $\pi$ בתשובה או הציבו $\pi \approx 3.14$)." (Solution: $V = \pi \cdot 5^2 \cdot 10 = 250\pi\text{ סמ"ק}$; $S_{\text{פנים}} = 2\pi(5)(10) + 2\pi(5^2) = 150\pi\text{ סמ"ר}$).
* **Common Student Errors:**
  * Confusing diameter ($d$) with radius ($r$).
  * Confusing square units ($\text{סמ"ר}$) with cubic units ($\text{סמ"ק}$).

---

### Domain 4: Uncertainty Domain — Statistics & Probability (תחום אי-ודאות — סטטיסטיקה והסתברות)

#### Topic 4.1: Statistics (סטטיסטיקה)
* **Prerequisites:** Fractions, percentages, reading bar charts and pie charts.
* **Subtopics & Learning Objectives:**
  1. **Data Organization:** Frequency tables (טבלאות שכיחויות), frequency (שכיחות $f$), relative frequency (שכיחות יחסית $\frac{f}{N}$, expressed as fraction, decimal, or percentage), bar diagrams (דיאגרמת מקלות) and pie charts (דיאגרמת עוגה).
  2. **Measures of Central Tendency (מדדי מרכז):**
     * Mode (שכיח): Most frequent value(s).
     * Median (חציון): Middle value in an ordered dataset (for odd $N$: position $\frac{N+1}{2}$; for even $N$: average of positions $\frac{N}{2}$ and $\frac{N}{2}+1$).
     * Mean / Average (ממוצע): $\bar{x} = \frac{\sum x_i}{N}$, including weighted average from frequency tables ($\bar{x} = \frac{\sum x_i \cdot f_i}{\sum f_i}$) and finding a missing data point given the mean.
* **Canonical Examples (Hebrew):**
  * *Weighted Mean & Median:* "בטבלה מוצגים ציונים של 20 תלמידים: ציון 70 (4 תלמידים), ציון 80 (6 תלמידים), ציון 90 (8 תלמידים), ציון 100 (2 תלמידים). מצאו את השכיח, החציון והממוצע." (Solution: שכיח = 90; חציון = ממוצע מקומות 10 ו-11 = $\frac{80+90}{2} = 85$; ממוצע = $\frac{280+480+720+200}{20} = 84$).
* **Common Student Errors:**
  * Calculating the median without sorting the dataset first, or averaging the distinct categories ($\frac{70+80+90+100}{4}$) instead of weighting by frequency.

#### Topic 4.2: Probability (הסתברות)
* **Prerequisites:** Fractions, percentages, relative frequency.
* **Subtopics & Learning Objectives:**
  1. **Core Concepts:** Random experiment (ניסוי מקרי), sample space (מרחב המדגם), event (מאורע), certain event (מאורע ודאי, $P=1$), impossible event (מאורע בלתי אפשרי, $P=0$), complementary event (מאורע משלים, $P(\bar{A}) = 1 - P(A)$).
  2. **Theoretical Probability (הסתברות תאורטית):** Equiprobable sample spaces: $P(A) = \frac{\text{מספר התוצאות הרצויות}}{\text{מספר כל התוצאות האפשריות}}$. Two-stage independent/dependent experiments using sample space tables or tree diagrams (e.g., rolling two dice, drawing without replacement).
  3. **Empirical vs. Theoretical Probability:** Connecting relative frequency from experiments to theoretical probability (Law of Large Numbers intuition).
* **Canonical Examples (Hebrew):**
  * *Probability & Complementary Event:* "בכד 5 כדורים אדומים, 3 כחולים ו-4 ירוקים. שולפים באקראי כדור אחד. א. מהי ההסתברות לשלוף כדור כחול? ב. מהי ההסתברות שהכדור שנשלף **אינו** אדום?" (Solution: א. $\frac{3}{12} = \frac{1}{4}$; ב. $1 - \frac{5}{12} = \frac{7}{12}$).

---

## 3. Recommended Annual Pacing & Weighting (פריסת הוראה ומשקלים)
*Total Academic Year: ~30–32 Teaching Weeks (~4–5 weekly hours).*

| Sequence | Module / Unit | Domain | Est. Weeks | Exam Weight |
| :--- | :--- | :--- | :--- | :--- |
| **1** | Algebraic Technique & First-Degree Equations | Algebra | 4 weeks | ~12% |
| **2** | Ratio, Proportion, Scale & Percentages | Numerical | 4 weeks | ~12% |
| **3** | Triangle Congruence & Deductive Proofs | Geometry | 5 weeks | ~15% |
| **4** | The Linear Function (Analysis & Equations) | Algebra | 6 weeks | ~18% |
| **5** | Isosceles Triangles & Special Segments | Geometry | 3 weeks | ~8% |
| **6** | Linear Inequalities & Systems of Equations | Algebra | 4 weeks | ~12% |
| **7** | Square Roots, Irrational Numbers & Pythagoras | Num. + Geo. | 4 weeks | ~11% |
| **8** | Triangle Similarity & The Cylinder | Geometry | 4 weeks | ~7% |
| **9** | Statistics & Probability | Uncertainty | 3 weeks | ~5% |

---

## 4. Grading & Assessment Rubrics (מדדי הערכה ומחוונים)

### A. Israeli Ministry of Education Exam Blueprint Standard
Standard summative exams (90 minutes) follow a **40% / 40% / 20% cognitive distribution**:
* **40% Low-Order Thinking (רמת חשיבה נמוכה / ידע ויישום בסיסי):** Direct procedural execution (solving a standard equation, basic percentage, single-step angle/area calculation).
* **40% Medium-Order Thinking (רמת חשיבה בינונית / יישום והבנה):** Multi-step problems, translating word problems into equations, full investigation of a linear function, standard 4–6 step geometric congruence proof.
* **20% High-Order Thinking (רמת חשיבה גבוהה / ניתוח והכללה):** Non-routine problems, connecting two domains (e.g., Linear Function area formed with axes + Pythagoras), parameter-based algebraic/geometric questions, open justification questions ("האם ייתכן? נמקו").

### B. Automated Grading Rubric for Geometric Proofs (מחוון להוכחות בגאומטריה)
When evaluating student-submitted proofs (via NLP or structured step builders), apply the following point allocation (out of 100% of question score):
* **20% — Setup & Construction (בניית עזר וזיהוי נתונים):** Correctly identifying relevant triangles/elements and stating auxiliary constructions if needed.
* **50% — Logical Chain (`טענה` + `נימוק`):**
  * Full credit per step requires **both** a valid mathematical statement (`טענה`) and a valid geometric theorem/given (`נימוק`).
  * *Penalty Rule:* Valid claim with missing or false justification = **50% deduction** for that step.
  * *Penalty Rule:* Circular reasoning (assuming what needs to be proven) = **0% credit** for the proof chain.
* **20% — Correct Theorem Invocation:** Citing the exact valid congruence/similarity criterion (e.g., `צ.ז.צ` with the angle explicitly shown to be *between* the two sides).
* **10% — Conclusion & Vertex Order:** Proper concluding statement (`מ.ש.ל` - מה שצריך להוכיח) and accurate vertex alignment.

### C. Partial Credit Rules for Algebraic & Numerical Problems
* **Method vs. Arithmetic Error (טעות נגררת):** If a student makes an arithmetic error in Step 1 (e.g., $3 \times 4 = 7$) but executes all subsequent algebraic/geometric steps correctly based on that erroneous value, deduct **10%–15%** once (טעות נגררת) and award full credit for subsequent valid logic.
* **Missing Units / Verbal Conclusion:** In word problems and geometry area/volume problems, deduct **5%–10%** if final units ($\text{ס"מ}, \text{סמ"ר}, \text{ש"ח}$) or a concluding sentence answering the prompt are omitted.

---

## 5. Agent Content Generation Rules & Guardrails
1. **Strict Hebrew RTL & Math LTR Formatting:** Ensure all Hebrew text flows Right-to-Left (`dir="rtl"`) while mathematical expressions, equations, and coordinate pairs `(x, y)` remain Left-to-Right (`dir="ltr"`). Never mirror parentheses in LaTeX formulas.
2. **Vertex Naming Convention:** In Hebrew geometry problems, triangles are labeled $\triangle ABC$, $\triangle DEF$ using uppercase English letters, while Hebrew text refers to them as "משולש $ABC$". Do not use Hebrew letters (א, ב, ג) as geometric vertex labels in 8th-grade content (Hebrew letters are reserved for sub-question numbering: א', ב', ג', ד').
3. **Avoid Out-of-Scope Material (Scope Guardrails):**
   * **DO NOT include** quadratic equations ($ax^2 + bx + c = 0$), parabolas, algebraic fractions with variables in the denominator ($\frac{1}{x}$), Thales' theorem (משפט תאלס - belongs to 9th grade), or quadrilateral family proofs (parallelogram, rectangle, rhombus, square, trapezoid - belong to 9th grade, except basic area/perimeter formulas from elementary/7th grade).
   * **DO NOT include** trigonometry ($\sin, \cos, \tan$ - belongs to 9th grade).
4. **Distractor Engineering for Multiple-Choice Questions (שאלות רב-ברירה):** Every multiple-choice item generated by the agent must contain 4 options: 1 correct answer and 3 distractors explicitly mapped to the *Common Student Errors* documented in Section 2 (e.g., sign flip omission in inequalities, unit conversion error in scale, $\sqrt{a+b} = \sqrt{a}+\sqrt{b}$).
