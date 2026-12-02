# PRD v0.5 acceptance-criteria re-review (O10c)

Reviewer: qa-engineer. Date: 2026-12-01. Scope: review only; the PRD was not edited and no open question is decided here.
Inputs: `docs/PRD.md` v0.5 (status "v0.5 draft, fixes applied, awaiting AC re-review"), `tests/reports/prd-v0.4-ac-review.md`, `curriculum/v0.3/skill-map.yaml`, `glossary.yaml`, `misconceptions.yaml`, `docs/pedagogy/misconceptions.md`, `curriculum/CHANGELOG.md`.
Scripts (re-runnable, read-only): `tests/scripts/prd_v04_consistency_check.py` (re-run unchanged against the v0.5 PRD) and new `tests/scripts/prd_v05_consistency_check.py` (misconceptions.yaml checks).

Blocking gaps: 0

## 1. Verification of the requested fixes

| Item | Result | Evidence |
| --- | --- | --- |
| B-1 MC names he/en | FIXED | `misconceptions.yaml` has 64 entries, every one with a Hebrew-script `name_he` and a non-empty `name_en`; AC-10.2, AC-19.3 and UI-5 read from the file; D-15 closed; AC-10.2 carries a script check that is runnable (see section 2). |
| B-2 source on misconceptions | FIXED | AC-11.7 now covers skills, glossary and misconceptions, adds the `team` form. File: 64/64 have an allowed source (team 51, grade8-spec 12, MoE 1), matching D-15 and the CHANGELOG. |
| B-3 session lifecycle | FIXED | New "Session states" table (in progress, completed, ended). AC-10.1, AC-13.1, AC-16.6, AC-18.4, AC-19.1, AC-19.5, UI-5, UI-8, DS-7, DS-9 use it; the stale wording grep ("finished", "after the session") finds no remaining contradiction. DS order (completed, open view, end, show nothing kept) is sequenceable. See section 3 for AC-19.6. |
| N-1 distractor rule | FIXED | One rule in AC-06.5, AC-08.5 points to it: 1 correct, 2 or 3 distractors, each mapped to an MC linked to the item's own skill, repeats only with different wrong values, no borrowing. Checked against data: the 8 demo skills have 3, 2, 1, 2, 2, 1, 3, 3 linked MC IDs, so each can yield at least 2 distractors only if repeats are used for the 1-MC skills (`alg-8-inequality-1var`, `num-8-percent-applications`); the rule explicitly allows this with differing wrong values. Testable as a content lint. |
| N-2 scope precedence | FIXED | AC-06.4 states AC-06.6 wins for scope-limit topics, naming `geo-9-trigonometry-intro` in a grade 8 session. The two probes no longer disagree. |
| N-7 template wording | FIXED | AC-08.4, section 7 and OQ-08 say the subset uses all five and the demo runs at least three. Script confirms the subset template union is the five templates. |

## 2. Script results (all pass)

misconceptions.yaml (64 entries):
- No duplicate IDs; the YAML ID set equals the catalog `.md` ID set (0 each way) and the skill-map misconception reference set (0 each way).
- Every entry has Hebrew `name_he` and `name_en`; all `verified: false`; domain within the three-domain enum and equal to the linked skills' domain.
- Every `skill_ids` entry resolves to a skill, none deprecated; the skill-map to YAML link set is identical in both directions (0 differences).
- `glossary_terms`: present on all 64; 0 unresolved against glossary.yaml; for every referenced term its `he` or `he_plural` form occurs verbatim in `name_he` (0 misses, strict match, no prefix tolerance needed).
- `source` forms valid for 64/64. Three Hebrew names embed one Latin letter (x or y) in the allowed isolated-LTR form (MC-swap-x-y, MC-intercept-is-slope, MC-positivity-domain-in-y); the rendering suite must cover them (hebrew-math-rtl rule 2).

v0.4 script re-run against the v0.5 PRD: 22 stories, 109 AC definitions (108 plus new AC-19.6), no duplicates, no AC referenced but undefined, every AC in the traceability table (AC-19.6 appears in the AC-19.1 to 19.6 and state-sequence rows), DS-1 to DS-15 present, skill-map (66/62/4/4, 27/41/10 by grade), retired IDs, strand, persona IDs and demo-subset checks unchanged and passing. Only unresolved PRD skill ID remains `alg-8-abs-value-inequalities` (intentionally deferred, OQ-19).

## 3. New content: session-state table and AC-19.6

- AC-19.6 is testable as written: end the session, request the view by its former route, assert the session-ended message and an empty storage snapshot. It is consistent with AC-16.6, AC-20.6, AC-13.1 and UI-8. No contradiction found.
- Minor (non-blocking, N-22): the "in progress" row says a free try stays in progress until ended, yet UI-5 says synthetic sessions only and AC-18.4 / AC-10.1 speak of persona sessions. State whether a free-try session has a teacher view (AC-19.5 implies yes). Until then the free-try teacher view is not testable.
- Minor (N-23): D-6 leaves open whether reload or tab close counts as ended. Test side: AC-19.6 request-after-reload cannot be written until D-6 is closed; the AC-13.1 snapshot is unaffected.

## 4. Non-blocking gaps

New or newly visible in v0.5:

| # | Sev | Location | Gap | Suggested fix |
| --- | --- | --- | --- | --- |
| N-24 | M | AC-11.3, AC-12.1, section 7 (curriculum contents), R-4, OQ-20 | Stale glossary count: PRD says 136 terms (AC-12.1 even says "75 from v0.2, 61 new"). The glossary file now has 158 terms (22 added "for MC names", CHANGELOG line 9), 0 verified. A tester following AC-12.1 literally gets a mismatch. AC-11.3 says counts are reported not hardcoded, but the stated numbers are wrong. | PM: update to 158 (75 + 61 + 22) in the five places, or drop the number and say validators report it. |
| N-25 | m | AC-11.7 and AC-10.9 | `geo-8-pythagoras` (a demo skill) is the one MoE-sourced skill without "teacher to confirm" in its `source`; section 7 states all MoE sources say it. Label rule is OK (MoE prefix gives the MoE label, `also_supported_by` ignored), but the statement is false for one entry. | Learning-designer adds the phrase, or the PRD drops "all". |
| N-26 | m | Section 7 / DS-2 | The misconception names are glossary-conformant by construction (verified above) but three glossary terms behind them are guesses (pattern, zero-product property, equals sign, per CHANGELOG), so the names inherit that risk. | Track under OQ-20; mark in the teacher-check list. |

Still open from the v0.4 review, unchanged by the PM (the changelog says so): N-3 (demo-subset data file path and schema; D-12 still names the file as undefined), N-4, N-5 (partially, see N-25), N-6 (all 158 `forbidden_variants` are empty, so the terminology gate is heuristic-only), N-8 to N-21 (UI wording: font thresholds D-10, persona data file schema N-11, action definition N-13, and the rest). None blocks PRD approval; N-3, N-10 and N-11 should be closed before the Build slice is tested. Carry-over D-1 to D-6, D-8, D-9, D-11 remain deferred with owners and must close before Build (ACs stay "not testable" in TEST_PLAN.md until then).

## 5. Test-plan implications

- Add a misconceptions validator from `prd_v05_consistency_check.py` (AC-10.2, 11.7, 19.3): currently green, so it can be a hard gate item.
- Expected red until upstream work: AC-11.8 (D-14, five personas), and nothing else among the v0.4 expected-red set (AC-10.2 and AC-11.7 catalog parts are now green).
- State-sequence test for AC-19.6, 16.6, 18.4 once the route exists; reload case waits for D-6.

## Verdict

Blocking gaps: 0
