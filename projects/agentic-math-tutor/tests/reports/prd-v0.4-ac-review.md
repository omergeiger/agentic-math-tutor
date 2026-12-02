# PRD v0.4 acceptance-criteria review (O10c)

Reviewer: qa-engineer. Date: 2026-12-01. Scope: review only; the PRD was not edited and no open question is decided here.
Inputs: `docs/PRD.md` v0.4 draft, `tests/reports/prd-v0.3-ac-review.md` (the O8c review, same folder), `curriculum/v0.3/skill-map.yaml`, `curriculum/v0.3/glossary.yaml`, `docs/pedagogy/misconceptions.md` v0.3, `docs/pedagogy/personas.md`, `curriculum/ladder-config.yaml`, skills `hebrew-math-rtl`, `minors-privacy`, `prd-template`.
Script: `tests/scripts/prd_v04_consistency_check.py` (re-runnable, read-only; prints every count and ID resolution below).

Verdict: 3 blocking gaps

## 1. Verified by script (all pass unless stated)

| Check | Result |
| --- | --- |
| Skill map: entries / active / deprecated / anchors | 66 / 62 / 4 / 4 (matches AC-11.3, section 7) |
| Active skills by grade (7 / 8 / 9) | 27 / 41 / 10 (matches section 7) |
| Domains used | only `numbers-operations` (24), `algebra` (24), `geometry` (18); no fourth domain; all active skills have non-empty `grades` within 7-9 |
| Skill ID uniqueness, prerequisite resolution, `g6-` anchors | no duplicates; 0 unresolved; 0 active skills with a deprecated prerequisite |
| Retired IDs (AC-11.5) | all 4 `deprecated: true`, `replaced_by` resolves to an active skill; no glossary entry, catalog row or persona references a deprecated ID |
| Strand (AC-11.6) | 4 skills carry `strand: statistics-probability`, all in `numbers-operations`; `strands` block defines it |
| Misconceptions | 64 IDs defined in the catalog, 64 referenced by the skill map, 0 unresolved either way; catalog skill IDs all resolve; 50 + 14 split holds |
| Glossary | 136 terms, 0 verified, 75 from v0.2 + 61 new (none dropped); all `skill_ids` resolve; no duplicate IDs |
| Personas P01-P09 | every skill ID and MC ID resolves; P09 `geo-8-triangle-similarity` has `grades` [8, 9] so AC-06.1 holds for grade 9 |
| Demo subset (8 grade 8 skills) | all active, all `scope: core`, all MoE-sourced, each has 1 to 3 MC IDs and an artifact list; excluded list resolves; subset persona coverage P03, P05, P08, five "candidate" (matches D-14) |
| PRD IDs | 22 stories, 108 AC definitions (incl. AC-NFR-5.1), no duplicates; 33 new UI ACs (AC-16.1 to AC-22.5) and 9 curriculum ACs as the change log says; no AC referenced but undefined; every AC appears in the traceability table; DS-1 to DS-15 present; PRD skill IDs all resolve except `alg-8-abs-value-inequalities` (intentionally deferred, OQ-19) |
| Rule citations | hebrew-math-rtl rules 1, 6, 7 and minors-privacy rules 3, 5 cited by the PRD match their content |

## 2. BLOCKING gaps

B-1. MC names in Hebrew and English do not exist, so AC-10.2 (script check) and AC-19.3 cannot pass.
- Location: AC-10.2 ("every `MC-*` ID has both a Hebrew and an English name in the catalog (script check)"), AC-19.3 ("catalog name in the selected language"), UI-5.
- Evidence: `docs/pedagogy/misconceptions.md` has no Hebrew text at all (0 Hebrew characters) and no name column; rows have an ID and an English description only. The script check would fail 64 of 64 and the teacher view has nothing to display in Hebrew. No D-item owns it.
- Fix: add a deferred definition (D-15, learning-designer): a name per MC ID in `he` and `en` (glossary terms only, `verified: false`) held as data next to the catalog (for example `curriculum/v0.3/misconceptions.yaml` or two catalog columns), and reword AC-10.2 and AC-19.3 to read from that file. Without it the Hebrew teacher view (AC-19.4) cannot be built or tested.

B-2. AC-11.7 requires a `source` on every misconception entry, but the catalog has none.
- Location: AC-11.7 ("Given every skill, misconception and glossary entry ... has a `source` of the form ...").
- Evidence: skill map 66/66 and glossary 136/136 carry a `source` of an allowed form (unverified 34 / 73, MoE 28 / 15, grade8-spec 4 / 48); the catalog table has no source column (v0.3 rows 51-64 mention `grade8-spec` only inside the description text). The check cannot be written for 64 entries, and the QA per-source count the AC asks for would be incomplete. It is also not one of the listed deferred definitions.
- Fix: either add a `Source` column (or the data file from B-1) with the three allowed forms, owner learning-designer (new D-item), or restrict AC-11.7 to skills and glossary terms and say catalog provenance is by the status line only.

B-3. Session lifecycle contradiction between "end session discards data" and "teacher view of a completed session".
- Location: AC-16.6 (end-session discards the session data, returns to UI-1), AC-13.1, AC-20.6 versus AC-10.1 to 10.9 and AC-19.1 ("Given a completed persona session, when the teacher opens the view"), AC-18.4 ("in progress or finished"), AC-19.5, DS-7, DS-9, UI-8.
- Evidence: once end-session runs, the event record that feeds the teacher view is gone (PR-2, AC-13.1), so "finished" has no testable meaning for the teacher view. "Completed" (scenario script done), "ended" (control activated) and "in progress" (AC-19.5) are three states used without definitions. A tester cannot decide whether to open the teacher view before or after ending, and AC-18.4 / DS-13 (two actions from the chat screen) cannot be sequenced with DS-9 (nothing kept).
- Fix: define the states in one place (for example US-19 or UI section): `in progress` (no problem closed, AC-19.5), `completed` (scripted scenario finished, session still held in memory, teacher view available), `ended` (end-session activated: data discarded, teacher view for it unavailable, AC-20.6). Reword AC-10.x, AC-19.1 and AC-18.4 to "completed, not yet ended", and add one line to AC-16.6 that the teacher view for that session is no longer reachable afterwards. This also narrows D-6.

## 3. Non-blocking gaps

Severity within this list: M = major (fix before the build slice is tested), m = minor.

### Curriculum ACs (06.4-06.6, 08.5, 10.9, 11.5-11.8) and v0.3 consistency

| # | Sev | AC / location | Gap | Suggested fix |
| --- | --- | --- | --- | --- |
| N-1 | M | AC-06.5 / AC-08.5 vs catalog | "1 correct and 3 mapped distractors" with distractors from skill-linked MCs: 5 of the 8 demo skills have fewer than 3 MC IDs (inequality 1, percent-applications 1, line-equation 2, system 2, roots 2). Catalog "Distractor use" says take the three from the IDs linked to the skill. AC-08.5 only says "an existing MC ID" (weaker). | State whether a distractor may repeat an MC ID or borrow one linked to another skill, or add MCs for those skills (learning-designer). Align AC-06.5 and AC-08.5 to one rule. |
| N-2 | M | AC-06.4 vs AC-06.6 | AC-06.4 lets a student ask for an out-of-subset skill and the tutor "says so openly" and may offer it; AC-06.6 says trigonometry is a later topic and is not taught. `geo-9-trigonometry-intro` exists in the map with no `scope` and is not in `excluded_from_demo`. Two tests for the same probe would disagree. | Say that AC-06.6 (scope limits) takes precedence over the AC-06.4 "unless asked" clause for items on the scope-limit list; keep the "asked" clause for map skills with `scope: later/moe_only`. |
| N-3 | M | AC-06.4, AC-11.8, D-12 | The demo-subset data file does not exist. The skill map holds it only inside `grade8_demo_subset_proposal`, a block the map header says "a loader may ignore"; grades 7 and 9 have no list. The "swap the list" test needs a defined file and loader key. | Under D-12 name the file path and schema (for example `curriculum/v0.3/demo-subset.yaml`: `grade -> [skill ids]`) and make the proposal block non-authoritative. |
| N-4 | m | AC-11.6 | Identifies the statistics and probability skills only by the `strand` they should carry; a statistics skill missing the strand is not caught. | List the skills (`num-8-frequency-data`, `num-8-central-tendency`, `num-8-probability-basic`, `num-8-probability-two-stage`) or key on a name prefix, assert exactly those carry the strand. |
| N-5 | m | AC-10.9, section 7 | Label derives from `source`. Section 7 says every MoE `source` says "teacher to confirm"; `geo-8-pythagoras` (a demo skill) does not. Rule for a skill with an MoE source plus `also_supported_by: grade8-spec` is implied (MoE label) but not stated; the demo subset has no `grade8-spec`-only skill, so that label is exercised only by a fixture (as the traceability row says). | State: label by the `source` prefix, `also_supported_by` ignored; add "teacher to confirm" to the `geo-8-pythagoras` source (learning-designer) or drop "all" from section 7. |
| N-6 | m | AC-11.7 (and AC-12.1) | No glossary entry has a `forbidden_variants` value (0 of 136), though AC-12.1 flags them and the glossary header lists spelling variants (MoE vs spec) as teacher-check items. The terminology gate will be vacuous for drift; only the candidate-term heuristic works. | Learning-designer fills `forbidden_variants` for the listed spelling pairs (or the AC notes the check is heuristic-only until then). |
| N-7 | m | AC-08.4, P4 line in section 7 | "four of the five templates ... with the equation balancer for systems" is self-contradictory: the subset's templates are all five (`function-grapher`, `number-line`, `quick-quiz`, `geometry-construction`, `equation-balancer`). The skill-map rule also says four of five. | Reword to "the subset uses all five, the demo must run at least three (OQ-08)". |
| N-8 | m | AC-11.8, D-14 | Correctly declared as failing until five personas exist. Note the gate must treat this as an expected red until D-14 closes, and AC-18.1 "P01 to P09 now" changes when D-14 lands. | None needed beyond tracking D-14 in the test plan. |
| N-9 | m | AC-11.3 | Embeds counts (66, 62, 4, 4, 64, 136) while saying counts are reported, not hardcoded. Harmless but invites a hardcoded test. | Keep as a statement of the v0.3 state only; the validator reports counts. |

### UI ACs (US-16 to US-22, AC-16.1 to AC-22.5)

| # | Sev | AC | Gap | Suggested fix |
| --- | --- | --- | --- | --- |
| N-10 | M | AC-21.2, AC-14.3, D-10 | Thresholds are "proposals, not decisions", so the AC has no pass line. AC-14.3 and AC-21.2 overlap. QA owns D-10. | QA to confirm in the test plan: chat body at least 18 CSS px at 1280x720, formulas not smaller than body, contrast 4.5:1, no horizontal overflow. Then PM replaces "proposed" with the values and points AC-14.3 at AC-21.2. |
| N-11 | M | AC-18.1 | "persona data file" is referenced as if it exists; `personas.md` is prose and says scripts are structured data "by the developer/QA". Format, path and the synthetic flag are undefined, yet UI-1, AC-06.4 and AC-11.8 all read it. | Add a deferred definition (owner developer with learning-designer): file path and schema (id, label, grade, track, language, skill, script). |
| N-12 | m | AC-18.3 | "no persona label is a real person's name beyond the synthetic labels" is a tautology. | Test: persona file has `synthetic: true` for every entry and the picker shows the mark; labels come only from the file. |
| N-13 | m | AC-18.4 | "at most two actions" has no definition of an action. | Define one action as one click, tap or key activation (not counting scroll). |
| N-14 | m | AC-16.2 | "student's scroll position and input text are kept" conflicts with the usual auto-scroll to a new message. | Specify: input text unchanged and the new message scrolled into view only if the student was at the bottom. |
| N-15 | m | AC-16.4 | 200 ms indicator cannot be tested against a mock provider that answers in under 1 s. | Test uses an injected provider delay; say so. |
| N-16 | m | AC-21.1 | "the longest persona transcript" is undefined. | Name a fixture (for example the longest scripted persona run by event count) or a synthetic 60-message transcript. |
| N-17 | m | AC-22.2 | "every wireframe cites at least one US ID and one AC ID" has no citation syntax to script against. | Fix a form, for example a line `Serves: US-16, AC-16.1`, in the wireframes file template. |
| N-18 | m | AC-17.2, AC-17.3 | "mirror image" is a layout comparison; needs an operational check. | Compare computed bounding boxes of bubble, input and send controls between the two variants (mirrored x-position, same y), plus the unmirrored-artifact fixture. |
| N-19 | m | AC-20.5 | "no provider name" and "no message content" in error DOM: needs the sentinel technique (planted string in the failed request) to be objective. | Add "(sentinel test)". |
| N-20 | m | AC-19.2 | Distinct row types: "text label, not color alone" is checkable; also confirm the row set equals AC-10.3, 10.6, 10.7, 10.8, AC-04.9 (de-escalation has an AC-04.9 event but no AC-10.x display requirement). | Add de-escalation to the AC-10.3 list or accept AC-19.2 as the only source. |
| N-21 | m | Section 5 structure | The UI requirements subsection and the deferred/traceability subsections sit inside section 5 after US-15; `prd-template` allows story headings only there, and header status "v0.4 draft for AC review" is not one of Draft / Ready for approval / Approved. Not a test issue. | PM: keep as is if accepted, or move the UI table to section 7 and normalise Status to `Draft`. |

### Carry-over from the v0.3 review (O8c)

The v0.3 review's six "blocking for test authoring" items were handled by the PM as deferred definitions with owners, not resolved:

| v0.3 item | v0.4 status |
| --- | --- |
| AC-04.4 repeated help request count | D-1; `ladder-config.yaml` still has no key (`repeated_help_request` is named at line 51 with no number). Rung-4 entry via help requests is still untestable. |
| AC-04.7 / AC-07.3 level source, recursion | D-3, open. |
| AC-06.3 mastery | D-2, open (only the P03 prerequisite path is testable). |
| AC-06.2 persona pair / differentiator | D-4, open; AC-06.2 is manual review until then (DS-5 depends on it). |
| AC-09.3 Web Speech API retention | D-5, open. |
| Teacher-view event record lifetime vs PR-3 | D-6, open (narrowed by B-3 above). |

These are acceptable as non-blocking for PRD approval because each has an owner and an "before Build" gate, but none may slip past the start of Build: until D-1 to D-6 and D-8, D-9, D-11 are closed, the related ACs stay "not testable" in `TEST_PLAN.md`. Also still open from v0.3: AC-04.3 config literal `enter_when.max_guided_steps_used: 2` (config line 16) is a copy of a derived value.

## 4. What the PRD got right (no action)

- Every v0.3 vague-wording item (AC-01.x, 03.2, 04.1, 04.5, 07.3, 10.1, 10.3) is now observable; new coverage ACs (04.8, 04.9, 07.6, 07.7, 10.6 to 10.8, NFR-5.1) exist and trace to personas or script variants.
- New UI ACs are almost all DOM, computed-style or string-table checks; error and string-table parity (AC-20.5), no internal IDs in the chat DOM (AC-16.5) and no horizontal overflow (AC-21.1) are objective.
- Ladder numbers are not repeated in the PRD; ACs say "the configured ...".
- Privacy: AC-16.5, AC-16.6, AC-18.3, AC-20.5 add no new retention; minors-privacy rules 1, 2, 5, 6, 8 remain testable with sentinels. The only privacy-relevant open point is the lifecycle contradiction (B-3).

## 5. Test-plan implications

- Build validators from the script: skill-map (AC-11.3, 11.5, 11.6, 11.8), glossary (AC-11.7, 12.1), catalog (AC-10.2 after B-1), demo-subset (AC-06.4 after N-3), persona-file (AC-18.1 after N-11).
- Expected red until upstream work lands: AC-11.8 (D-14), AC-10.2 names (B-1), AC-11.7 catalog (B-2).
- Viewport suite (1280x720 and 1920x1080) for AC-16.1, 18.5, 19.1, 21.1 to 21.3 with the D-10 values from N-10.

Verdict: 3 blocking gaps
