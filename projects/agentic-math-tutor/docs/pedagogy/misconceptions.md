# Misconception Catalog v0.3

Owner: learning-designer. Aligned with `curriculum/v0.3/skill-map.yaml`. All 50 IDs from v0.1/v0.2 are kept unchanged (only the skill links changed, see below). v0.3 adds 14 IDs (ordinals 51-64, section "Grade 8 additions (v0.3)"); the catalog now has 64 IDs and every skill-map MC ID has a row. The IDs are the machine keys; the tutor logs only the ID (never the student's text).

Names and source: the machine-readable file `curriculum/v0.3/misconceptions.yaml` is AUTHORITATIVE for each ID's `name_he`, `name_en`, `domain`, `skill_ids` and `source` (`grade8-spec <topic>` | `MoE ...` | `team`, per D10; `team` = designer-proposed, not checked against MoE or the spec; 51 team, 12 grade8-spec, 1 MoE with `also_supported_by`). This markdown holds the pedagogy (description, typical wrong answer, diagnostic question, remediation). If the two disagree on names, source or skill links, the yaml wins and this file is corrected. Hebrew names use only `glossary.yaml` terms (all `verified: false`).

Status: all rows are `unverified` (general pedagogical knowledge, not checked by a teacher). A teacher should confirm frequency and the diagnostic questions.

Conventions
- Wrong answers and questions are plain math (LTR). Hebrew student-facing wording must use `glossary.yaml` terms and is produced at runtime, not stored here.
- Remediation follows the ladder: a diagnostic question confirms the misconception, then rung 1 questions target the conflict between the student's rule and a model (number line, balance, area grid, counter-example). Remediation never states the corrected rule first.
- Detection: the tutor records the MC ID when the wrong answer matches the pattern AND the diagnostic question confirms it (or the pattern repeats). One wrong answer alone is logged as `wrong_streak`, not as an MC.

## Numbers and operations

| ID | Skill IDs | Description | Typical wrong answer | Diagnostic question | Remediation |
| --- | --- | --- | --- | --- | --- |
| MC-neg-bigger-is-greater | num-7-negative-numbers | Larger digit means larger number, ignoring sign | -7 > -3 | Which is colder, -7 or -3 degrees? Place both on a line. | Number line and temperature; ask where each lies relative to 0 |
| MC-minus-means-subtract-only | num-7-negative-numbers, num-7-add-sub-integers | The minus sign is only an operation, never part of a number | 4 + (-6) = 10 | In -6, what does the sign tell you? Where is -6 on the line? | Same symbol, two roles; walk on the number line with direction |
| MC-abs-just-drop-sign | num-7-abs-value | Absolute value just deletes every minus sign in sight | \|-5 + 2\| = 5 + 2 = 7 | What is the distance from 0 to -3? Then evaluate inside first for \|-5 + 2\|. | Distance model; compute inside, then take distance |
| MC-double-negative-add | num-7-add-sub-integers | Two minus signs treated as "two minuses stay negative" or as plain subtraction | 5 - (-3) = 2 | Start at 5 and subtract the opposite of 3: where do you land on the line? | Pattern table 5-2, 5-1, 5-0, 5-(-1)... ; number line |
| MC-neg-times-neg-neg | num-7-mul-div-integers | Any product with a minus is negative | (-3)(-4) = -12 | Continue: 3*(-4)=-12, 2*(-4)=-8, 1*(-4), 0*(-4), (-1)*(-4)=? | Pattern continuation; debt-removal context |
| MC-left-to-right-only | num-7-order-of-operations | Evaluates strictly left to right | 2 + 3*4 = 20 | 2 shekels plus 3 packs of 4 shekels: how much? | Context to expose multiplication first; then parentheses vs none |
| MC-add-numerators-and-denominators | num-7-rational-fractions | Adds tops and bottoms separately | 1/2 + 1/3 = 2/5 | Is 2/5 more or less than 1/2? Can adding to 1/2 give less? | Estimate against 1/2; fraction bars of equal parts |
| MC-additive-instead-of-multiplicative | num-7-ratio-proportion, num-8-ratio-division, num-8-proportion | Keeps the difference fixed instead of the ratio | 2:3 becomes 4:5 when "doubling" by adding 2 | If a recipe uses 2 cups to 3 cups and you double the batch, how much of each? | Table of equal ratios; scale both by the same factor |
| MC-percent-up-down-symmetric | num-7-percent, num-8-percent-applications, num-8-percent-reverse-change | +p% then -p% returns to start | Price 100 +20% -20% = 100 | Compute 20% of 100, then 20% of the new total. | Two-step calculation; compare bases |
| MC-power-is-multiply-by-exponent | num-7-powers-intro, num-9-powers-rules | a^n read as a * n | 2^3 = 6 | Write 2^3 as repeated multiplication. | Expand to a product; doubling table (2, 4, 8, ...) |
| MC-add-bases-when-multiplying | num-9-powers-rules | Combines bases and adds exponents | 2^3 * 2^4 = 4^7 | Expand both as factors of 2 and count the 2s. | Expand, count factors, then generalize |
| MC-root-of-sum-is-sum-of-roots | num-7-roots-intro, num-8-roots | Square root splits over addition | sqrt(9 + 16) = 3 + 4 = 7 | Compute sqrt(25) and compare it to 3 + 4. | Numerical counter-example; square 7 and compare |

## Algebra

| ID | Skill IDs | Description | Typical wrong answer | Diagnostic question | Remediation |
| --- | --- | --- | --- | --- | --- |
| MC-variable-is-a-label | alg-7-variable-expression | A letter is an object name or fixed value (a = apple, a = 1) | "3a means 3 apples" and a=1, b=2 by alphabet position | Can a stand for different numbers? What is 3a when a = 5? | Substitution table with several values |
| MC-juxtaposition-is-concatenation | alg-7-variable-expression | 3x means the digits 3 and x written side by side | x = 5, so 3x = 35 | What does 3x mean in words? What is 3 groups of x? | Repeated addition x + x + x |
| MC-combine-unlike-terms | alg-7-collect-like-terms | Adds terms with different letters or powers | 3x + 2 = 5x | Test with x = 10: compute 3x + 2 and 5x. | Substitute a number; units analogy (3 boxes + 2 loose items) |
| MC-distribute-first-term-only | alg-7-expand-brackets | Multiplies only the first term in the bracket | 2(x + 3) = 2x + 3 | Evaluate both sides at x = 1. | Area model of a rectangle; substitution check |
| MC-minus-before-bracket-ignored | alg-7-expand-brackets, alg-8-linear-eq-deepening | A minus before a bracket does not change inner signs | 5 - (x - 2) = 5 - x - 2 | Try x = 4: compute both forms. | Substitution; "minus = times -1" via number pattern |
| MC-equals-means-compute | alg-7-linear-eq-1var | Equals sign means "write the answer here" | 3 + 4 = 7 + 2 = 9 | Is 3 + 4 equal to 7 + 2? What does = say about the two sides? | Balance scale (equation-balancer) |
| MC-operate-one-side-only | alg-7-linear-eq-1var | Applies an operation to one side only | x + 5 = 12, subtract 5 on the left only, so x = 12 | What happens to a balanced scale if you remove 5 from one side only? | Equation-balancer artifact |
| MC-move-term-sign-unchanged | alg-7-linear-eq-1var, alg-8-linear-eq-deepening | Moves a term across = without changing its sign | x + 5 = 12 gives x = 12 + 5 | Check x = 17 in the original equation. | Check by substitution; inverse operation on both sides |
| MC-unknown-misassigned | alg-7-word-problems, alg-8-system-word-problems | Assigns the unknown to the wrong quantity or reverses a relation | "Dan has 3 more than Ron": d + 3 = r | If Ron has 10, how many does Dan have? Which side should be bigger? | Concrete numbers first, then generalize to a letter |
| MC-pattern-by-difference-only | alg-7-number-patterns | Rule is just the common difference | 3, 7, 11, ...: rule "4n" or "+4" only | What is the 1st term from your rule? Does it equal 3? | Table of n versus term; check rule on known terms |
| MC-swap-x-y | alg-7-coordinate-plane, alg-8-line-equation | Reverses order of coordinates | Plots (3, 2) at x = 2, y = 3 | Which number do you read first, along which axis? | Street-and-avenue "across then up"; plot on grid |
| MC-linear-always-through-origin | alg-7-proportional-relation, alg-8-linear-function | Treats every linear relation as proportional | y = 2x + 3: "double x doubles y" | Compute y at x = 1 and x = 2. Is the second twice the first? | Compare tables and graphs of y = 2x and y = 2x + 3 |
| MC-slope-is-run-over-rise | alg-8-linear-function, alg-8-line-equation | Slope as horizontal change over vertical change | slope = 2 for a line rising 1 per 2 across | How much does y change when x goes up by 1? | Step along the line; function-grapher |
| MC-intercept-is-slope | alg-8-linear-function, alg-8-linear-applications | Confuses the constant with the slope | y = 2x + 5: "slope is 5" | What happens to y when x increases by 1? Where does the line meet the y axis? | Vary one parameter at a time in function-grapher |
| MC-solve-for-one-variable-only | alg-8-system-linear-eq | Stops after finding one unknown | Answer "x = 3" for a system | Does x = 3 alone satisfy both equations? What is the point? | Intersection point on a graph; substitute back |
| MC-no-flip-on-negative-multiply | alg-8-inequality-1var | Does not reverse the inequality when multiplying or dividing by a negative | -2x > 6 gives x > -3 | Test x = 0 and x = -5 in -2x > 6. | Substitution test values; number line |
| MC-square-of-sum-distributes | alg-8-factoring-expansion-identities | Squares each term only | (a + b)^2 = a^2 + b^2 | Try a = 2, b = 3. | Area model of a square split into four regions |
| MC-quadratic-single-root | alg-9-quadratic-equation | Gives only the positive solution or drops the second | x^2 = 9 gives x = 3 | Is x = -3 also a solution? | Substitution; parabola meets the line y = 9 twice |
| MC-zero-product-misapplied | alg-8-zero-product, alg-9-quadratic-equation | Applies "a factor is zero" when the product is not zero | (x - 2)(x - 3) = 6 gives x = 8 or x = 9 | Check x = 8 in the original. Why does the zero case work only for 0? | Substitute; factor pairs of 6 |
| MC-parabola-as-two-lines | alg-9-quadratic-function | Connects points with straight segments or draws a corner at the vertex | V-shaped graph of y = x^2 | Compute y at x = 0, 0.5, 1. Is the curve smooth near 0? | Dense table of values; function-grapher |
| MC-cancel-terms-not-factors | alg-8-algebraic-fractions-simplify, alg-8-fractional-equations, alg-9-algebraic-fractions | Cancels terms instead of factors | (x + 3)/3 = x | Test x = 3. | Substitute; factor first, cancel factors only |

## Geometry

| ID | Skill IDs | Description | Typical wrong answer | Diagnostic question | Remediation |
| --- | --- | --- | --- | --- | --- |
| MC-vertical-angles-supplementary | geo-7-angles-basic | Confuses vertical angles with adjacent supplementary angles | Vertical angles add to 180 | Draw two crossing lines: which angles look equal? | geometry-construction: drag lines, measure |
| MC-alternate-corresponding-confused | geo-7-parallel-lines-angles | Mixes up angle-pair names or assumes equality for non-parallel lines | Uses equal angles when the lines are not parallel | Are the lines marked parallel? What changes if you tilt one? | Tilt a line in geometry-construction and measure |
| MC-exterior-angle-equals-adjacent | geo-7-triangle-angle-sum | Exterior angle equals the adjacent interior angle | Exterior angle = adjacent interior angle | Extend a side: how do the two angles together look? | Straight-line angle; then link to the two remote interior angles |
| MC-isosceles-wrong-equal-angles | geo-7-triangle-types, geo-8-isosceles-special-segments | Assumes the apex angle equals a base angle | Apex 40, so "other angle is 40" | Which sides are equal? Which angles sit opposite them? | Mark equal sides, mirror the triangle |
| MC-bisector-equals-median | geo-7-angle-bisector, geo-8-isosceles-special-segments | Believes an angle bisector hits the midpoint of the opposite side | Bisector from a vertex splits the opposite side in half | Measure the two parts in a scalene triangle. | Construct and measure |
| MC-height-is-slanted-side | geo-7-perimeter-area-polygons | Uses the slanted side as height | Area of parallelogram = base * slanted side | Is the slanted side perpendicular to the base? | Cut and rearrange parallelogram into rectangle |
| MC-area-perimeter-confused | geo-7-perimeter-area-polygons | Mixes the two quantities or their units | Perimeter of 3 by 4 rectangle = 12 | What do you measure when you walk around vs cover with tiles? | Tile and fence contexts; unit check |
| MC-square-not-rectangle | geo-7-quadrilaterals | Treats shape categories as disjoint | "A square is not a rectangle" | Does a square have four right angles and opposite sides equal? | Property checklist; nested classification diagram |
| MC-ssa-is-congruence | geo-8-triangle-congruence | Treats two sides and a non-included angle as sufficient | Triangles with SSA are congruent | Can you build two different triangles with the same SSA data? | Construct both triangles |
| MC-pythagoras-on-any-triangle | geo-8-pythagoras | Applies a^2 + b^2 = c^2 to non-right triangles | Uses it on an acute triangle | Where is the right angle? Is the longest side opposite it? | Compare sides in right and non-right examples |
| MC-add-sides-not-squares | geo-8-pythagoras | Adds sides instead of squares, or forgets the final root | c = 3 + 4 = 7; or c^2 = 25 so c = 25 | Compare the length of 3 + 4 with the straight path between the ends. | Square areas on sides; root step as a separate question |
| MC-diameter-radius-confused | geo-7-circle-basics, geo-8-cylinder | Uses diameter where radius is needed | Area = pi * d^2 | If the diameter is 10, what is the radius? | Label before computing |
| MC-similar-means-congruent | geo-8-triangle-similarity | Same shape means same size | Corresponding sides must be equal | Draw a photo and its enlargement: same angles? same sides? | Scaling in geometry-construction |
| MC-area-scales-linearly | geo-8-triangle-similarity | Area scales by the same factor as lengths | Scale 2 means area doubles | Draw a 2 by 2 square and a 4 by 4 square: count unit squares. | Tile counting |
| MC-inscribed-equals-central | geo-9-circle-angles | Inscribed angle equals central angle on the same arc | Both 80 degrees | Measure both angles on the same arc. | Dynamic figure; measure |
| MC-sin-cos-swapped | geo-9-trigonometry-intro | Mixes the ratio definitions | sin A = adjacent / hypotenuse | Which side is opposite angle A? | Label sides relative to the chosen angle |
| MC-volume-area-units-confused | geo-9-volume-surface, geo-8-cylinder | Mixes volume and surface area or their units | Volume in cm^2 | What do cm^2 and cm^3 each measure? | Cubes filling a box vs paper covering it |

## Grade 8 additions (v0.3)

Source: 13 rows come from the secondary summary `docs/references/israeli_8th_grade_math_curriculum_specification_for_ai_course_builder.md` section 2 ("grade8-spec", not an official MoE document); the 14th (ordinal 64) is designer-proposed to cover a new skill. Spec items that duplicate an existing ID are not repeated; they only added skill links above (spec 1.2 sequential percent change -> MC-percent-up-down-symmetric; 1.3 root of a sum -> MC-root-of-sum-is-sum-of-roots; 2.1 inverted slope formula -> MC-slope-is-run-over-rise; 2.2 no sign flip -> MC-no-flip-on-negative-multiply; 2.3 forgetting to back-substitute -> MC-solve-for-one-variable-only; 3.1 SSA -> MC-ssa-is-congruence; 3.5 diameter/radius and unit confusion -> MC-diameter-radius-confused, MC-volume-area-units-confused).

Distractor use (spec section 5.4): a multiple-choice item for a skill takes its three distractors from the MC IDs linked to that skill. Detection rules are unchanged (above).

### Numbers and operations

| No. | ID | Skill IDs | Description | Typical wrong answer | Diagnostic question | Remediation |
| --- | --- | --- | --- | --- | --- | --- |
| 51 | MC-ratio-divide-by-one-part | num-8-ratio-division | Divides the total by one part of the ratio instead of by the sum of parts (grade8-spec 1.1) | Share 180 in ratio 2:7: 180/2 = 90 and 180/7 | Do your two shares add up to 180? How many equal parts is the whole split into? | Unit-part bar (2 + 7 = 9 parts), then check the sum of shares |
| 52 | MC-scale-units-not-converted | num-8-scale | Multiplies by the scale factor but keeps the drawing unit, or mixes cm and km (grade8-spec 1.1) | Scale 1:50,000, 4 cm on the map: "200,000 km" | 200,000 of which unit? How many cm are in 1 km? | Write the unit after each step; convert cm to m to km in a chain |
| 53 | MC-percent-reverse-add-to-reduced | num-8-percent-reverse-change | Adds the percent of the reduced price back to find the original (grade8-spec 1.2) | After a 20% discount the price is 120; original = 120 + 0.2 * 120 = 144 | If the original were 144, what is 80% of it? Does it give 120? | Model 0.8x = 120; check by applying the discount to the answer |
| 54 | MC-root-gives-plus-minus | num-8-roots | Treats the symbol sqrt(9) as both 3 and -3, mixing it up with x^2 = 9 (grade8-spec 1.3) | sqrt(9) = +-3 | Is the symbol sqrt(9) one number or two? What are the solutions of x^2 = 9, and how is that different? | Separate the operation (principal root) from the equation x^2 = 9; calculator-free check on the number line |
| 55 | MC-median-without-sorting | num-8-central-tendency | Takes the middle position of the list as given, without ordering the data (grade8-spec 4.1) | Data 7, 2, 9, 4, 5: median = 9 | Write the numbers from smallest to largest. Which one is in the middle now? | Order first (quick-quiz sorting step), then count positions |
| 56 | MC-mean-of-categories-unweighted | num-8-central-tendency | Averages the distinct values in a frequency table, ignoring how often each occurs (grade8-spec 4.1) | Grades 70 (4 students), 80 (6), 90 (8), 100 (2): mean = (70+80+90+100)/4 = 85 | How many students are there altogether? Is the mean closer to 70 or to 90? | Expand the table into a list or compute the weighted total, then compare |
| 57 | MC-probability-part-to-part | num-8-probability-basic | Compares favorable to unfavorable outcomes instead of favorable to all (designer-proposed; not in grade8-spec section 2) | Urn with 3 blue and 9 other balls: P(blue) = 3/9 | How many balls are there in all? Do all the probabilities for the urn add up to 1? | Count total outcomes, then check that the probabilities of all colors sum to 1 |

## Algebra (grade 8 additions)

| No. | ID | Skill IDs | Description | Typical wrong answer | Diagnostic question | Remediation |
| --- | --- | --- | --- | --- | --- | --- |
| 58 | MC-positivity-domain-in-y | alg-8-linear-function-analysis | States the positive/negative domain in terms of y instead of x (grade8-spec 2.1) | f(x) = -2x + 6 is positive for "y > 0" | Which variable do we choose and which is the result? For which x values is the graph above the x axis? | Read the graph above the x axis and mark the x interval; connect to the inequality -2x + 6 > 0 |
| 59 | MC-neg-fraction-numerator-sign | alg-8-linear-eq-deepening | Does not distribute the minus in front of a fraction over the whole numerator (grade8-spec 2.2) | -(x + 2)/2 becomes -x + 2 | Put x = 4: compare -(4 + 2)/2 with -4 + 2 | Substitute a number; write the numerator in brackets before multiplying |
| 60 | MC-ordered-pair-reversed | alg-8-system-linear-eq | Writes the solution pair in the order (y, x) (grade8-spec 2.3) | Solution x = 3, y = 3.5 written as (3.5, 3) | In the pair (a, b), which number is read along the x axis? Plot both points: which one is on both lines? | Plot on function-grapher; pair order = coordinate order |

## Geometry (grade 8 additions)

| No. | ID | Skill IDs | Description | Typical wrong answer | Diagnostic question | Remediation |
| --- | --- | --- | --- | --- | --- | --- |
| 61 | MC-aaa-is-congruence | geo-8-triangle-congruence | Treats three equal angles as sufficient for congruence (grade8-spec 3.1; MoE grade 8 also states this explicitly) | Triangles with angles 50, 60, 70 are congruent | Can you draw two triangles with these three angles but different sizes? | Construct two triangles in geometry-construction; link to similarity later |
| 62 | MC-vertex-correspondence-mismatch | geo-8-triangle-congruence, geo-8-triangle-similarity | Writes the correspondence in the wrong vertex order (grade8-spec 3.1) | Triangle ABC congruent to DEF when A matches E | Which angle is equal to angle A? Name the vertices in the same order | Mark equal parts with the same color, then read off the order of letters |
| 63 | MC-pythagoras-leg-hypotenuse-swapped | geo-8-pythagoras | Adds the squares even when the hypotenuse is given, so the longest side is not isolated (grade8-spec 3.3) | Hypotenuse 13, leg 5: other leg = sqrt(13^2 + 5^2) | Which side is opposite the right angle? Can a leg be longer than the hypotenuse? | Label sides before computing; compare answer with the longest side |
| 64 | MC-similarity-part-to-part-ratio | geo-8-triangle-similarity | Uses a part-to-part ratio instead of part-to-whole when setting up the proportion (grade8-spec 3.4) | DE parallel to BC, AD = 4, DB = 6: sets AD/DB = DE/BC instead of AD/AB = DE/BC | Which two triangles are similar? Which side of the big triangle corresponds to DE? | Redraw the two triangles separately and match the sides |

## Notes on v0.3 links
- Retired skill IDs in this catalog were replaced: num-8-powers-rules -> num-9-powers-rules, geo-8-circle-basics -> geo-7-circle-basics, geo-9-triangle-similarity -> geo-8-triangle-similarity (MoE check, see CHANGELOG v0.3).
- Spec 3.4 states the distractor `AD/DB` for nested triangles; grade 8 similarity in MoE is introduced intuitively (scaling, AA), so diagnostics here use construction and measurement, not formal proof.
- MoE-only skills (alg-8-algebraic-fractions-simplify, alg-8-fractional-equations, alg-8-zero-product, num-8-frequency-data, num-8-probability-two-stage) have no spec error list; they link existing IDs or none. Adding more IDs for them needs a teacher.

## Handling rules (for developer and QA)
- Matching is by ID in structured output; a persona's scripted wrong answer maps to exactly one primary MC ID (see `personas.md`).
- Retained aggregate signal per skill: counts of detected MC IDs only (privacy rule 3); no text.
- Adding a misconception: add a row here and add the ID to the skill in the next skill-map version; never rename an ID.
