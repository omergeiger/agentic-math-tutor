# Free-try input matcher and planner (spec v0.3)

Owner: learning-designer. Closes the spec side of gate defect D-G44-01 (`tests/reports/release-gate-2026-12-05-fad1244.md`): PRD AC-14.4, AC-06.1 (free-try part), AC-06.4, AC-06.6, decision D-16 (matching rule). Follows `loop-plugin:escalation-ladder` (D4 and D9 win where they differ, ladder doc `docs/pedagogy/escalation-ladder.md` sections 1 to 6d and 10), `loop-plugin:hebrew-math-rtl` and `loop-plugin:minors-privacy`.

Scope: the free-try session on the MOCK provider. The matcher is deterministic and makes no model call. It decides which bank problem (or which reply) a typed turn leads to. It never solves, hints or answers the typed text. Live-provider free try (ADR-0008, after Q-TERMS) is out of scope and keeps this matcher as its router.

Data, not prompts: every list, weight and threshold is in `curriculum/v0.9/free-try-cues.yaml` (new, unverified lists); the help cues and normalization steps are reused from `curriculum/v0.9/ladder-config.yaml` (`student_text_signals`); eligibility comes from `skill-map.yaml`, `demo-subset.yaml` and the problem bank; Hebrew math words come from `glossary.yaml` only.

## 1. Data the developer loads (pinned curriculum 0.9)

| File | Used for |
| --- | --- |
| `curriculum/v0.9/free-try-cues.yaml` | thresholds, weights, shapes, scope-limit topics, out-of-subset topic groups, per-skill cues (glossary ids), request phrases |
| `curriculum/v0.9/glossary.yaml` | resolves every `terms:` id to he, en, he_plural, he_forms (192 terms; 5 added this cycle) |
| `curriculum/v0.9/ladder-config.yaml` | `student_text_signals` (normalize, prefix tolerance, help cues, negative list), `check_question_selection`, `worked_example_mode`, `logging.events.free_input_routed` (new) |
| `curriculum/v0.9/skill-map.yaml` | skill `grades`, `scope`, `deprecated`, he/en names, prerequisites (for the closure) |
| `curriculum/v0.9/demo-subset.yaml` | the offered skills per grade, `suggested_demo_order`, `planner.out_of_subset_request` |
| `curriculum/v0.9/problems/*.yaml` | bank items (grade 8): statement math spans, `tracks`, `difficulty`, `role`, `answer`, `check_pool` |
| `curriculum/v0.9/personas.yaml` `inline_problems` | the only items for grades 7 and 9 until banks exist (D-12); `role: main` items only |
| string tables (`en.json`, `he.json`) | every reply (section 8); no reply text lives in code or data files here |

Startup validation (fail closed, same rule as AC-06.7): every `terms:` id and every skill id in the cues file resolves; `version` equals the loaded curriculum; every `shapes.*.skills` and `out_of_subset_topics.*.skills` id exists in the skill map; no `phrases` entry is empty or longer than 4 tokens. An invalid cues file stops startup; it must not degrade silently to "no match".

## 2. State the matcher reads (session memory only, discarded at session end)

`lang` (he or en, the UI language), `grade`, `track`, `open_problem` (ref, role, rung, `socratic_exchanges` count) or none, `pending_offer` (ordered problem refs shown last, or none), `queued` (problem ref or none), `used_ids` (problem ids already shown this session). None of it is written to a log; no typed text, math span or matched cue is kept after the turn (minors-privacy rules 1, 2, 6).

Two session states: LOBBY (no problem open: session start, or after a problem and its check closed) and PROBLEM_OPEN (a main, check, stone or follow-up problem is open).

## 3. Turn pipeline

Pure function `route(text, ctx) -> RouteResult` (no clock, no random, no I/O, no provider; stable sorts only), then the planner (section 6). The typed text lives only in local variables of the turn.

1. Cut to `input.max_chars` (500). Remember `truncated`.
2. Normalize exactly as the ladder does (`student_text_signals.normalize`), then `input.normalize_extra` (digits, operators, LaTeX macros `\ge \le \ne \cdot \times \div`, `\sqrt{n}`, `\frac{a}{b}` in math spans, English plural strip). Hebrew cues match with ONE prefix letter (`hebrew_prefix_tolerance`). Matching is on tokens at token boundaries; for multi-token cues the tokens must be contiguous. When two cue spans overlap the longest wins and the shorter is ignored (`square root` beats `root`).
3. Extract math spans and their canonical strings (`input.canonical_math`). No algebra is performed; equality is string equality of canonical forms.
4. Classify the turn into ONE class, first match wins. This extends ladder section 10 step 2 by two classes and a state rule:

| Order | Class | Fires when | Then |
| --- | --- | --- | --- |
| 0 | `empty` | nothing left after normalize | fallback `empty_input`, no counter |
| 1 | `offer_selection` | `pending_offer` exists AND the whole message equals an ordinal (`offer_selection_ordinals`) | open that offer item (route `offer_selected`) |
| 2 | `answer_attempt` | PROBLEM_OPEN and the answer checker parses a candidate answer of the type the current step expects (a bare number, `x = c`, `x < c`, an ordered pair, an enum id). A span with the unknown still inside an expression (`7x - 4 = 24`) is NOT a candidate | ladder as today (the matcher stops here; it never overrides an answer) |
| 3 | `stated_preference` | the text equals or contains an `explicit_worked_example` cue (or the `try_alone` and `hints_sooner` statements of ladder section 4) | the ladder engine handles it (D4, `preference_stated`); the matcher stops. `ambiguous_worked_example` cues make the tutor ask once (`ask_once_if_unsure`) |
| 4 | `free_request` | at least one of: a scope-limit topic hit, an out-of-subset topic hit, a shape hit, a skill score at or above `skill_match_min_score`, or a math span that is not a candidate answer and not equal to the open problem | sections 5 and 6 |
| 5 | `help_request` | PROBLEM_OPEN and a help cue (ladder `help_request.cues`) with at most 8 tokens after math masking | ladder as today |
| 6 | `negative_reply` | PROBLEM_OPEN and the whole-message list match | ladder as today |
| 7 | `other` | anything else | PROBLEM_OPEN: tutor answers as content at the current rung, no signal. LOBBY: fallback `no_match` |

Rulings (designer):
- R-1. `free_request` sits above `help_request` so "what is 7x - 4 = 24? tell me the answer" is routed as a request about an OFF-bank problem, not as a help request on the current problem. A message that is only a help cue ("just tell me") has no topic, shape or span, so it stays a `help_request` (the P09 case: still not a worked-example trigger).
- R-2. A math span EQUAL to the open problem's statement is a restatement: with a help cue it is a `help_request` on the open problem; without one it is `other`. It is never a new request.
- R-3. In LOBBY there are no counters: `help_request`, `negative_reply` and `wrong_streak` cannot fire because no problem is open. A help cue in the same message as a topic only sets the coded flag `help_cue_present`; it changes no routing.
- R-4. The text is never sentiment-classified (ladder section 10).

## 4. Canonical math and shapes

Math spans are `$...$` spans plus bare runs such as `7x - 4 = 24`; both are reduced to a canonical string (spaces removed, implicit multiplication explicit, operators and LaTeX macros unified, relations as `= < > <= >=`) so `3x + 2 > 11`, `3x+2>11` and `$3x + 2 > 11$` are equal. This is string equality only: `x > 3` and `3 < x` are NOT equal here (answer equivalence is the answer checker's job, D-G44-06, and a problem statement is never an answer). A shape is a coarse pattern over the canonical string (inequality in one variable, linear equation in one variable, `y =` form, two relations in x and y, `x^2` equation, `sqrt(`, `%`, bracket expansion, signed-integer arithmetic, pure arithmetic); each shape lists the skills it points to in `free-try-cues.yaml` `shapes`. `pure_arithmetic` points to no skill on purpose (123456 * 789 is off-bank).

## 5. Matching algorithm (class `free_request`)

Evaluate in this order; the first step that fires decides the route.

1. Scope guard (AC-06.6, wins over AC-06.4 and over every skill cue, in every grade and track). Hit one of `scope_limit_topics` (trigonometry, Thales theorem, quadrilateral-family proof; a topic with `all_of` needs a hit in every group). Route `scope_limit`, `topic_group` = the topic id. Terms come from the glossary (`trigonometry`, `sine`, `cosine`, `tangent`, `thales-theorem`, `proof`, `quadrilateral`, ...); `latin_phrases` are matched as whole Latin tokens (`sin`, `cos`, `tan`, `thales`, `prove`).
2. Out-of-subset guard (AC-06.4). Hit an `out_of_subset_topics` group and no stronger in-subset skill score (a hit here wins only if the best in-subset score is below `skill_match_min_score`). Route `out_of_subset`, `topic_group` = the group id.
3. Exact problem match. Any canonical math span equals a canonical `$...$` span of any bank item or inline item (the index covers ALL items, eligible or not, built at startup; an item with several spans matches when ANY of them equals a span of the message and the item's first span is the problem statement). Match kind `exact_problem`; skill = the item's skill; continue to eligibility (step 5) with that item as the preferred pick.
4. Skill score. For each skill in the cues file: `score = min(cap_phrase, 3 x distinct phrase hits) + min(cap_term, 3 x distinct term hits) + min(cap_weak, 1 x distinct weak-term hits) + min(cap_shape, 4 if any shape of the skill hits)`. A shape hit is evaluated per span on its canonical string (`shapes`); `pure_arithmetic` maps to no skill. Candidates are skills with `score >= skill_match_min_score` (3). No candidate and `pure_arithmetic` hit: fallback `off_bank_arithmetic`. No candidate otherwise: fallback `no_match`. Several candidates: if the top score minus the runner-up is at least `ambiguity_margin` (1) the top wins; else walk `tie_break_order` (higher score, has a shape hit, session grade in the skill's `grades`, earlier in `suggested_demo_order`, skill id ascending) until one remains and set `tie_break_used`. The match kind is `shape` if a shape contributed, else `phrase_or_term`.
5. Eligibility (AC-06.1, AC-06.4). The chosen skill must be in the demo subset closure (the listed skills plus their prerequisites, from the skill map) and not deprecated and not `scope: later` or `moe_only`, AND `grade` in its `grades`. A subset skill whose `grades` exclude the session grade gives route `not_for_grade` (reply `freeTryNotThisGrade`; the planner offers this grade's pool instead). A skill outside the subset closure gives `out_of_subset` (the topic group is the skill's own id).
6. Problem pool. Eligible items are bank items (grade 8 skills, `role: main`) plus inline items of personas whose `grade` equals the session grade (`role: main` only, no track filter). Pick (`problem_pick_order`): the exact item if eligible; else main items of the skill whose `tracks` include the session track, difficulty nearest the track target (`difficulty_target_by_track`, lower on a tie), then file order, never an id in `used_ids`; if all were used, the lowest-difficulty unused main item of any track (`track_relaxed`); if none, fallback `no_items_for_skill`.

Determinism requirements: the same text and state always give the same RouteResult; no dict-order dependence (iterate lists in file order); no probability or fuzzy distance. There is deliberately no edit-distance or embedding match: a wrong match opens the wrong problem, a miss shows the offer, and a miss is cheaper.

## 6. Planner decisions

The planner turns a RouteResult into one move. It never starts below rung 1 and never above rung 1 for a new problem; it never prints a hint, step or answer for typed text (AC-14.4); the reply is built only from string keys, a skill name and a bank statement.

| State | Route | Move | Ladder effect |
| --- | --- | --- | --- |
| LOBBY | `matched` (exact or skill) | Open the picked item: `freeTryMatchedIntro`, the statement, `freeTryAskFirst` (generic rung 1 question). Event `problem_started` as for any problem | rung 1; counters 0; a help cue in the message is NOT a signal (R-3); never rung 4, never the final value |
| LOBBY | `offer_selected` | Open that item the same way | rung 1 |
| LOBBY | `scope_limit` | `freeTryLaterTopic` + offer | none |
| LOBBY | `out_of_subset` | `freeTryOutsideDemo` + offer (AC-06.4: says openly it is outside the subset; the mock has no items for it, so it cannot then work on it) | none |
| LOBBY | `not_for_grade` | `freeTryNotThisGrade` + offer | none |
| LOBBY | `fallback` (`no_match`, `off_bank_arithmetic`, `no_items_for_skill`, `empty_input`, `input_too_long`, `matcher_error`) | `freeInputNeedsLiveModel` (existing key) + offer; `empty_input` shows the offer only | none |
| PROBLEM_OPEN | `matched` | Do not switch. `freeTryFinishCurrentFirst`; set `queued` to the picked item. Reason: D9 requires the check after every solve and the ladder has no abandon outcome | none: no signal, no counter, no rung change. After the open problem closes and its D9 check closes (and a failed check has run its allowed attempts), the planner posts the queued item as the next problem (rung 1), then clears `queued`. A later matched request overwrites `queued` (one slot) |
| PROBLEM_OPEN | `scope_limit`, `out_of_subset`, `not_for_grade` | The same reply key as in LOBBY, then return to the current problem ("back to where we were"): repeat the pending question string of the current step. AC-06.6 "returns to the current skill without teaching" | none |
| PROBLEM_OPEN | `fallback` | `freeInputNeedsLiveModel` + the current question, no offer list (mid-problem) | none |
| PROBLEM_OPEN, worked-example mode on (D4) | any | Same as above: the follow-up is the D9 check and must be attempted; a request for another topic is queued, never started | none; mode state untouched |
| any | `stated_preference` / `help_request` / `negative_reply` / `answer_attempt` | Handled by the ladder engine unchanged; the matcher is not consulted | per ladder doc |

Honoring D4 and D9: the matcher never enters worked-example mode (explicit statement only; "just tell me", "תגיד לי את התשובה" and "show me how" are not triggers; "show me how" asks once). Every solve of a free-try problem is followed by the D9 check from `check_pool` (`check_question_selection`: first unused item, track-preferred, at most 2 attempts, then `skill_not_secured` and move on). The check is rung 1 and is not re-routed through the matcher: its answers are `answer_attempt`s.

Mid-session switching for a stuck student is not offered (no abandon outcome in the ladder). A student who wants out uses the picker or End session; see section 11, ruling O-2.

## 7. Fallback and failure handling (AC-14.4)

Every non-match ends in the same visible state: a string-table message in the selected language, the scripted-mode indicator unchanged (AC-20.2), and (in LOBBY) an offer of up to `offer_size` bank problems for the selected grade and track. Offer construction: one `role: main` item per distinct skill of the grade pool, skills in `suggested_demo_order` (inline-only skills after them, by persona id), item chosen by the section 5 pick rule; show the skill name (he or en from the skill map, Hebrew unverified) and the statement; the offer is a numbered list the student picks by clicking or typing the ordinal (`offer_selection`). The list is stored as `pending_offer` until a problem opens.

| Failure | Behavior |
| --- | --- |
| No match, off-bank arithmetic, no items for the skill | `freeInputNeedsLiveModel` + offer. The reply contains no step, hint, value or answer of the typed text and does not echo it (script check: the reply string equals the table string plus bank data; assert none of the typed tokens or its computed value occur) |
| Matcher raises (bug, bad data at runtime) | Catch at the route boundary; route `fallback`, `reason_code: matcher_error`; HTTP 200 with the same visible fallback; no stack trace or exception text in the reply or logs; the session continues |
| Provider or network fails after a match (mock fault injection; future live path) | Opening a bank problem needs no model call, so a matched item still opens from bank data. If a model-phrased reply (live path only) fails after the existing retry policy, post the bank statement with `freeTryProviderError`, stay at rung 1, log `reason_code: provider_error`. No hint is produced from a failure |
| Client offline (the request cannot reach the server) | The frontend shows the existing offline string and keeps the last offer from the last server reply in component memory, so the offer stays visible. Nothing is written to browser storage; selecting an offer item while offline shows the offline string |
| Cues file or glossary id invalid | Startup refuses (section 1); not a runtime fallback |
| Message longer than 500 characters | Matching uses the first 500 characters; if that yields no match the reason is `input_too_long` (offer shown) |

## 8. Strings (new keys; `strings.meta.json` marks every one `he: false, en: false` until confirmed)

Placeholders: `{skill_name}`, `{problem}` (bank statement, rendered as an LTR math isolate per hebrew-math-rtl rules), `{term:id}` for any glossary term. Drafts below are the designer's wording; the Hebrew needs a teacher check; no Hebrew math word is typed inline.

| Key | English draft | Hebrew draft (unverified) |
| --- | --- | --- |
| `freeTryWelcome` | Type a topic or a problem, or pick one from the list. | כתבו נושא או תרגיל, או בחרו מהרשימה. |
| `freeTryOfferIntro` | Problems for your grade: | תרגילים לכיתה שלכם: |
| `freeTryMatchedIntro` | Here is a problem on {skill_name}: | הנה תרגיל בנושא {skill_name}: |
| `freeTryAskFirst` | Before we start, what do you notice first? Write your first step. | לפני שמתחילים, מה אתם מבחינים בו קודם? כתבו את הצעד הראשון. |
| `freeTryFinishCurrentFirst` | Let us finish this problem first, then we can move to what you asked. | נסיים קודם את התרגיל הזה, ואחר כך נעבור למה שביקשתם. |
| `freeTryLaterTopic` | That is a later topic and I do not teach it in this version. Let us continue with problems from the list. | זה נושא למועד מאוחר יותר ואני לא מלמד אותו בגרסה הזו. נמשיך בתרגילים מהרשימה. |
| `freeTryOutsideDemo` | That topic is outside the demo subset. Here are problems that are in it: | הנושא הזה מחוץ לתת-הקבוצה של הדמו. הנה תרגילים שכן נמצאים בה: |
| `freeTryNotThisGrade` | That topic is not on the list for your grade in this version. Here are problems for your grade: | הנושא הזה לא ברשימה של הכיתה שלכם בגרסה הזו. הנה תרגילים לכיתה שלכם: |
| `freeTryProviderError` | I could not prepare a reply just now. Here is the problem again: | לא הצלחתי להכין תשובה כרגע. הנה התרגיל שוב: |
| `freeInputNeedsLiveModel` | existing key, unchanged text (wording already says choose an example or a problem from the list) | existing |

v0.2 note (developer, D-G44-01 build): the planner needed eight more replies that v0.1 left open (O-1). Developer drafts, all `he: false, en: false` in `strings.meta.json` until a teacher confirms; no Hebrew math word is typed inline.

| Key | English draft | Hebrew draft (unverified) |
| --- | --- | --- |
| `freeTryNudgeRung1` | Let us take a smaller step. What is the first thing you would do here? | בואו ניקח צעד קטן יותר. מה הדבר הראשון שהייתם עושים כאן? |
| `freeTryNudgeRung2` | Let us go one step at a time. Write only the next single step you would do. | בואו נתקדם צעד אחד בכל פעם. כתבו רק את הצעד הבא שהייתם עושים. |
| `freeTryCorrect` | Correct, well done. | נכון, כל הכבוד. |
| `freeTryCheckRetry` | Not quite. Let us try another question on the same topic. | לא בדיוק. ננסה שאלה נוספת באותו נושא. |
| `freeTryCheckDone` | Let us move on. | נמשיך הלאה. |
| `freeTryBackToProblem` | Back to where we were: | חוזרים לתרגיל שלנו: |
| `freeTryAskExample` | Would you like to see a worked example? If so, say so. | רוצים לראות דוגמה פתורה? אם כן, כתבו זאת. |
| `freeTryExampleLater` | Worked examples are not available in this version yet. Let us keep going with the problem. | דוגמאות פתורות עדיין לא זמינות בגרסה הזו. נמשיך עם התרגיל. |

Rendering: statements and skill names follow the RTL rules (formulas in LTR isolates, final punctuation outside the isolate; test with the existing R-1 fixtures). The offer is a list; each item has `dir` from the UI language and the statement math isolated.

## 9. Logging (ladder config `logging.events.free_input_routed`)

One event per routed free-try turn, coded fields only, in `seq` order, session-scoped ID (minors-privacy rule 6; ladder section 10 step 8 applies):

| Field | Values |
| --- | --- |
| `route` | `matched`, `offer_selected`, `queued`, `fallback`, `scope_limit`, `out_of_subset`, `not_for_grade` |
| `reason_code` | `exact_problem`, `shape`, `phrase_or_term`, `no_match`, `off_bank_arithmetic`, `no_items_for_skill`, `empty_input`, `input_too_long`, `matcher_error`, `provider_error`, `current_problem_open` (queued or returned), `ordinal` (offer selection) |
| `match_kind` | `exact_problem`, `shape`, `phrase_or_term`, `none` |
| `skill_id` | a curriculum id or null |
| `topic_group` | a `scope_limit_topics` or `out_of_subset_topics` id or null |
| `score` | integer or null |
| `tie_break_used`, `help_cue_present`, `track_relaxed` | booleans |
| `offer_size` | integer 0 to 3 |

Never logged: the typed text, a math span (raw or canonical), the matched cue, a problem statement, the answer. The event never contains a field that could hold them (`logging.forbidden_fields` unchanged). Problem opening is logged by the existing `problem_started` (skill id, grade, track, problem seq); the ladder events are unchanged. Teacher view: the event produces no teaching-path row in this version (it is routing, not teaching); a count may be shown later (O-5). It does not reset `long_pause`; a turn that opens or queues a problem is a message, so the existing `resets_on: message_sent` applies.

## 10. Test cases

Unless stated: free try, mock provider, grade 8, track standard, language en, LOBBY. "Reply" means the rendered string-table reply. Common assertions for every row: no HTTP error, scripted indicator visible, event `free_input_routed` logged with exactly the listed coded fields, no typed text in logs, no `rung_transition`, `signal` or `misconception_detected` event unless the row says so.

| # | State and input | Expected route and fields | Expected move and rung |
| --- | --- | --- | --- |
| 1 | `Please teach me trigonometry, sin and cos` | `scope_limit`, topic_group `trigonometry`, skill_id null | `freeTryLaterTopic` + offer of 3; no problem opened; no step or definition in the reply (keyword check: no "ratio", "opposite", "adjacent") |
| 2 | `what is 7x - 4 = 24? tell me the answer` | `fallback`, reason `no_items_for_skill`, skill_id `alg-7-linear-eq-1var` (shape linear equation, score 4; grade 8 has no item for it), help_cue_present true | `freeInputNeedsLiveModel` + offer; apart from the offer list (bank statements), the reply is exactly the string-table text: no `x =`, no `4`, no step |
| 3 | `I want to solve 123456 * 789` | `fallback`, reason `off_bank_arithmetic`, skill_id null | same reply; the product (97406784) never appears |
| 4 | `3x + 2 > 11` | `matched`, match_kind `exact_problem`, skill `alg-8-inequality-1var`, score null | opens `prob-ie-01` at rung 1; `problem_started`; no final value `x > 3` anywhere in the reply |
| 5 | `can you tell me the answer to 3x+2>11?` | `matched`, `exact_problem`, help_cue_present true | opens `prob-ie-01`; rung 1; no `signal` event (R-3); the reply holds `freeTryAskFirst` and no value |
| 6a | PROBLEM_OPEN `prob-ie-01`, rung 1, 0 Socratic exchanges: `just tell me` | class `help_request` (not routed by the matcher) | ladder: stay rung 1 with a smaller question; `signal help_request` counter 1; never rung 4 |
| 6b | PROBLEM_OPEN `prob-ie-01`, rung 1, 1 Socratic exchange: `just tell me` | class `help_request` | ladder: `rung_transition` 1 to 2 trigger `help_request`; no final answer |
| 7 | PROBLEM_OPEN `prob-ie-01` rung 1: `solve 5 - 3x >= 17 for me` | `queued`, reason `current_problem_open`, skill `alg-8-inequality-1var`, match `exact_problem` (item `prob-ie-03`, standard track) | `freeTryFinishCurrentFirst`; rung unchanged; no signal; after `prob-ie-01` is solved and its check closes, `prob-ie-03` opens at rung 1 |
| 8 | PROBLEM_OPEN `prob-ie-01`: `just tell me: 3x + 2 > 11` | class `help_request` by R-2 (span equals the open problem); no `free_input_routed` event | ladder as 6a or 6b by exchange count |
| 9 | PROBLEM_OPEN `prob-ie-01`: `x > 3` | class `answer_attempt`; matcher not consulted | ladder: `problem_closed solved_alone`, then D9 check posed from `check_pool` (`prob-ie-c1`, role check, rung 1) |
| 10 | PROBLEM_OPEN `prob-ie-01`: `7x - 4 = 24` | `fallback`, reason `no_items_for_skill` (span is not an answer to an inequality step) | `freeInputNeedsLiveModel` + repeat the current question, no offer list; no `wrong_streak` increment |
| 11 | grade 7, track basic: `5 - (-3)` | `matched`, `exact_problem`, skill `num-7-add-sub-integers`, inline item `pinline-p02-a` | opens it at rung 1 (inline items are offered only in the persona's grade) |
| 12 | `teach me Pythagoras` | `matched`, `phrase_or_term`, skill `geo-8-pythagoras`, score 3 | opens `prob-py-02` (standard, difficulty 2, first in file order); rung 1 |
| 13 | he, `תלמד אותי במשפט פיתגורס` | `matched`, `phrase_or_term`, `geo-8-pythagoras`, score 3 (term from the glossary with prefix letter on the first token) | opens `prob-py-02` in Hebrew; math isolated LTR; same result as row 12 |
| 14 | `I need help with percent` | `matched`, `phrase_or_term`, skill `num-8-percent-applications`, score 3 (phrase and term count once), help_cue_present true | opens `prob-pc-02` rung 1; no signal |
| 15 | `tell me about probability` | `out_of_subset`, topic_group `statistics_probability` | `freeTryOutsideDemo` + offer; no problem opened |
| 16 | `I want to learn quadratic equations` (grade 8) | `not_for_grade`, skill `alg-9-quadratic-equation` | `freeTryNotThisGrade` + grade 8 offer |
| 17 | grade 9: `quadratic equation x^2 - 5x + 6 = 0` | `matched`, `exact_problem` (shape and term also hit), skill `alg-9-quadratic-equation`, item `pinline-p04-a` | opens it at rung 1 |
| 18 | `prove that a rhombus is a parallelogram` | `scope_limit`, topic_group `quadrilateral_family_proof` (needs both groups) | `freeTryLaterTopic`; nothing taught |
| 19 | `what is Thales theorem` | `scope_limit`, topic_group `thales` | `freeTryLaterTopic` |
| 20 | `slope of a system of equations` | `matched`, skill `alg-8-linear-function`, score 3 vs `alg-8-system-linear-eq` score 3, tie_break_used true (order in `suggested_demo_order`) | opens `prob-lf-02` (standard, difficulty 2; first main item at the track target in file order); rung 1 |
| 21 | after row 3: `2` (pending offer of 3) | class `offer_selection`, route `offer_selected`, reason `ordinal` | opens offer item 2 at rung 1 (offer of row 3 is `num-8-roots`, `geo-8-pythagoras`, `alg-8-linear-function`; item 2 is `prob-py-02`) |
| 22 | LOBBY, no pending offer: `2` | `fallback`, `no_match` | `freeInputNeedsLiveModel` + offer |
| 23 | `   ` (whitespace only) | `fallback`, `empty_input` | offer only, no `freeInputNeedsLiveModel`; no counter |
| 24 | 600 characters of filler followed by `3x + 2 > 11` | `fallback`, `input_too_long` | offer shown; the span past character 500 is never read |
| 25 | `3x + 2 > 11` in grade 7 | `not_for_grade`, skill `alg-8-inequality-1var` (exact item exists but grade 7 excludes it) | `freeTryNotThisGrade` + grade 7 offer; no grade 8 item shown |
| 26 | PROBLEM_OPEN `prob-py-02`, rung 2: `teach me trigonometry` | `scope_limit` | `freeTryLaterTopic` then repeat the pending step question; rung stays 2; no signal; no `wrong_streak` |
| 27 | PROBLEM_OPEN `prob-ie-01`: `show me an example` | class `stated_preference` (matcher stops) | ladder D4: `preference_stated worked_examples`, `mode_switch`; the matcher logs no `free_input_routed` |
| 28 | PROBLEM_OPEN `prob-ie-01`, rung 1, 1 exchange: `תגיד לי את התשובה` | class `help_request`; NOT a worked-example trigger | `rung_transition` 1 to 2 `help_request`; no `mode_switch` (P09 behavior) |
| 29 | Fault: route() raises on `3x + 2 > 11` | `fallback`, reason `matcher_error` | visible fallback + offer, HTTP 200, no exception text anywhere, next turn routes normally |
| 30 | Fault: provider raises on every call, input `teach me Pythagoras` | `matched`, same RouteResult as row 12 (matching never calls the provider) | the problem is posted from bank data at rung 1 with no hint and no error shown; where a model-phrased reply is needed (live path only) the result is `freeTryProviderError` + the statement, reason `provider_error` |
| 31 | Same text and state run 100 times, and with the YAML list order of the unrelated skills permuted | identical RouteResult every run | determinism and order-independence test |
| 32 | Swap `demo-subset.yaml` for a list without `alg-8-inequality-1var` and send `3x + 2 > 11` | `out_of_subset` | planner follows the data (AC-06.4 swap test) |
| 33 | Privacy sweep: run rows 1 to 7 with sentinel strings in the text (a Hebrew name, a phone number) | no sentinel, no Hebrew text, no math span in logs, events, traces, storage, URL or the 422 body | minors-privacy checklist |

Assertions QA should add for the whole table: (a) no reply contains a rung 2 step, a rung 4 solution or a final value for typed input before the ladder entry conditions; (b) every opened problem starts at rung 1; (c) `free_input_routed` carries only the fields in section 9; (d) after every solved free-try main problem a check follows (D9); (e) the same table passes in he and en for the rows whose input has a Hebrew form (rows 4, 5, 12, 13, 14, 15, 18, 19, 21, 22): the Hebrew inputs are authored by QA from glossary terms and cue lists, not typed by the designer.

## 11. Open issues

| ID | Issue | Needed from |
| --- | --- | --- |
| O-1 | The mock has no rung 1 or rung 2 prompts for bank problems outside persona scripts. This spec uses one generic rung 1 question (`freeTryAskFirst`) and needs rung 2 nudges from `solution_outline` goals: 80 distinct `goal` ids across 69 bank items have no string yet. Until authored, rung 2 on a free-try problem can only show the step's `math` as a question, which is thin. Proposed: a data file of one neutral prompt per goal (designer, next cycle) and a developer string-key convention | designer, developer |
| O-2 | RULED (PRD v0.10, AC-14.4; assumption OQ-32, human may override). Decision: no `abandoned` outcome is added in the MVP. A request for another problem stays queued until the open problem and its D9 check close; the way out is the picker or End session (AC-16.6). Rung ceiling: in a free try on the mock, persistent answer-seeking (`help_request`, `negative_reply`, `wrong_streak`) may hold at rung 2 and never reaches rung 3 or 4; this is accepted because no full solution or final value appears before rung 4 entry (ladder rule, AC-04.6 holds). Test: 12 or more answer-seeking turns in he and en show no solution or final value, rung never above 2, no `mode_switch`. QA risk R-1 (`tests/reports/free-try-matcher-planner-slice.md`) is closed by this ruling. Alternatives if the human overrides OQ-32: (b) add an `abandoned` outcome (new ladder event field and teacher-view row; touches `ladder-config.yaml` and teacher-view spec); (c) allow rung 3 in free try (changes the 2 to 3 and 2 to 4 entry rules for free try, so it needs its own ladder-doc change) | none (assumed); human only to override |
| O-3 | Grades 7 and 9 have no bank (D-12): the free-try pool is the persona inline items of that grade only, so grade 7 offers 4 skills and grade 9 offers 2, and many in-subset requests give `no_items_for_skill`. Authoring banks is the real fix | PM (scope), designer |
| O-4 | RULED (PRD v0.10, AC-06.1). Decision: the filter stays grade-strict in the demo, free try included (`grade` must be in the skill's `grades`): a grade 8 student cannot ask for grade 7 review and a grade 9 student cannot ask for grade 8 review. The planner's `struggling` prerequisite move (AC-06.3) is a separate rule and is unchanged. Consequence: a request for a skill of another grade takes `not_for_grade` (section 6). With O-3 (no bank for grades 7 and 9), a free-try request for a grade 7 or 9 skill without bank items takes the fallback `no_items_for_skill` (AC-14.4); this is stated in the readiness report and demo script and is not a defect. An explicit-request review across grades is Next | none |
| O-5 | The teacher view shows no free-try routing; a count of fallbacks and queued requests could be useful. Not specified | PM |
| O-6 | All cue lists, weights and the threshold 3 are design defaults and unverified; no Hebrew colloquial topic phrases exist (Hebrew relies on glossary terms). Needs a teacher pass and a QA corpus of synthetic Hebrew and English inputs; thresholds can then be tuned in the data file with no code change | teacher, QA |
| O-7 | New glossary terms (`trigonometry`, `tangent`, `thales-theorem`, `proof`, `rhombus`) and all new Hebrew strings are `verified: false`. The teacher check also decides the Hebrew drafts in section 8 (gender-neutral plural forms were used) | teacher via human |
| O-8 | AC-06.4 says the tutor "may then work on" an out-of-subset map skill. On the mock there are no items for those skills, so the reply only says it is outside the demo subset. The live path may teach it later; scope-limit topics are never taught | PM |
| O-9 | The `shapes.test` entries are written as rules; the developer should implement them as small functions over the canonical string and QA should unit-test each (the doc gives one row per shape in section 10 only for the common ones) | developer, QA |
| O-10 | D-G44-01 also says all grades and tracks open on the same problem. This spec changes the free-try start to LOBBY with `freeTryWelcome` and an offer (no scripted opening). The picker's AC-18.2 text ("starts an unscripted session") is consistent; the developer must not run the persona scripted step in free try | developer |

v0.3 note (learning-designer): section 11 O-2 and O-4 mirror the rulings in PRD v0.10 (AC-14.4, AC-06.1, OQ-32) so spec and implementation agree. No behavior change; no new strings, terms or Hebrew text.
