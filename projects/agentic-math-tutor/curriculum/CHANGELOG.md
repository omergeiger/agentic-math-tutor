# Curriculum Changelog

Rules: released versions are never edited in place. Changes go into a new `curriculum/vX.Y/` directory and are logged here, including yearly MoE emphasis/pacing updates.

## v0.2 - 2026-11-28 (draft)

Human overrides O3 (roots before Pythagoras) and O4 (vertex spelling). Created `v0.2/` by copying v0.1; v0.1 untouched.

- Skill map: retired `num-9-roots` (`deprecated: true`, `replaced_by: num-8-roots`; ID not renamed because it carries a wrong grade token). Added `num-8-roots` (grade 8, prerequisite `num-8-powers-rules`). `geo-8-pythagoras` now requires `num-8-roots`; `alg-9-quadratic-equation` repointed to `num-8-roots`. The old roots -> Pythagoras edge is removed; no cycles (checked). 47 entries (4 anchors + 43 skills incl. 1 deprecated).
- MoE check: the MoE PDF was fetched and text-extracted. It lists "שורש ריבועי ומספר אי-רציונאלי" (4 h) in grade 8 with the guidance "teach before or during Pythagoras" (Pythagoras: 12 h, grade 8); integer-result roots are introduced in grade 7. Placement agrees with O3. `source` recorded for `num-8-roots` and `geo-8-pythagoras` only; all other skills remain `unverified`. Teacher to confirm (grade headers located by automated text extraction).
- Glossary: `square-root` grades [8], skills [num-8-roots, geo-8-pythagoras]; `root` grades [8, 9], skills [num-8-roots, alg-9-quadratic-equation]. `vertex` now `קודקוד` and `vertical-angles` now `זוויות קודקודיות` (full spelling for both); the MoE text uses both spellings, so the textbook form is unconfirmed; short form recorded in notes and in the glossary teacher-check list. `vertex` domain corrected to geometry with grades [7, 8, 9] and added geometry skill IDs. Both stay `verified: false`; 75 terms, 0 verified.
- Misconception IDs: all 50 MC-* IDs from v0.1 kept unchanged and now defined in `docs/pedagogy/misconceptions.md` (reconciliation done; no ID changes).
- Not done (still planned): split grades 8-9 to grade-7 granularity; apply teacher verification; MoE section codes for the other skills; grade-7 integer-roots skill (see Open Question in the cycle report).

## v0.1 - 2026-11-28 (draft)

Initial skill map and glossary seed.

- Added `v0.1/skill-map.yaml`: 4 assumed-prior (grade 6) anchors, 42 skills (grade 7 detailed: 10 numbers, 8 algebra, 7 geometry = 25; grades 8-9 coarse: 17 skills). Three domains, prerequisites, track notes, proposed misconception IDs, suggested artifact templates.
- Added `v0.1/glossary.yaml`: 75 terms, all `verified: false`.
- Source status: the MoE PDF was not fetched; all skills `source: unverified`. No MoE section codes recorded.
- Grade placement, track structure and the 2026-27 yearly emphasis/pacing document are unverified and need teacher review.
- Misconception IDs (MC-*) in the skill map are proposals; they will be defined in `docs/pedagogy/misconceptions.md` and reconciled in v0.2.
- Planned for v0.2: split grades 8-9 skills to grade-7 granularity, reconcile misconception IDs, apply teacher verification results, record MoE sections.
