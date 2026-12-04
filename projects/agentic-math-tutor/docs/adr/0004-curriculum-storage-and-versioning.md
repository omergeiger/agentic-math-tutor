# ADR-0004: Curriculum storage, validation and version selection (versioned YAML, loaded at runtime)

Status: Accepted (cycle 16, architect proposal: free, data-only, no open human dependency; the Amendments 1-2 were edited in place while Proposed, any further change needs a superseding ADR)
Date: 2026-12-01 (Amendment 2: 2026-12-02)
Deciders: architect (proposal), learning-designer (data owner)
Related: Amendment 1 (2026-12-01, ladder config path); PRD US-11 (AC-11.1 to AC-11.8), US-12, AC-06.1, AC-06.4, AC-10.2, AC-10.9, AC-18.1, D-9, D-12, D-14, OQ-12, OQ-18, human directive D3; `curriculum/v0.3/*`, `curriculum/ladder-config.yaml`; ADR-0002, ADR-0003

## Context
- Curriculum is runtime data, not code and not prompt text (US-11). Current data: `curriculum/v0.3/skill-map.yaml`, `glossary.yaml`, `misconceptions.yaml`, plus the unversioned `curriculum/ladder-config.yaml` (v0.2) and `curriculum/CHANGELOG.md`.
- A new version dropped into `curriculum/` must work after a restart with no code change (AC-11.4); the loaded version is recorded and shown (AC-11.2).
- Validation rules are in the PRD (domains enum, grades 7-9, deprecated entries with resolvable `replaced_by`, resolvable misconception and glossary references, `source` forms, strands). Tracks and domains are loaded enumerations (OQ-12, OQ-18 are data changes).
- The skill map carries optional metadata blocks (`grade8_demo_subset_proposal` and others) that a loader may ignore; AC-06.4 requires the demo subset to be a data file.

## Options considered
### Option A: Versioned YAML directories, JSON Schema validation at startup, loader API with read-only slices
- Pros: human-reviewable diffs; already how the learning-designer authors; fails fast; no database; matches AC-11.1 to AC-11.4.
- Cons: YAML typing pitfalls (mitigated by schema); whole version loaded in memory (small, fine).
- Cost: free.
### Option B: Database-backed curriculum with admin UI
- Pros: editing UI.
- Cons: persistence and tooling not needed; hides history from git; educator tools are Later.
- Cost: free but wasted effort.
### Option C: Curriculum as Python or TypeScript modules
- Pros: type checking.
- Cons: violates "data, not code"; needs a code change per version (fails AC-11.4).
- Cost: free.

## Decision
Option A.

- Layout: `curriculum/vX.Y/` holds `skill-map.yaml`, `glossary.yaml`, `misconceptions.yaml`; recommended additions owned by the learning-designer: `demo-subset.yaml` (D-12, AC-06.4), `personas.yaml` (machine-readable synthetic personas for AC-18.1, with scenario scripts for the mock provider), `problems/` (problem and quiz items with canonical answers, distractor to MC-ID maps, and artifact template mapping, D-9). `curriculum/CHANGELOG.md` records each version. `ladder-config.yaml` is versioned with the curriculum at `curriculum/vX.Y/ladder-config.yaml` (Amendment 1 below; the original text kept it unversioned at the curriculum root), and every session records its `ladder_config_version` next to the curriculum version.
- Schemas: JSON Schema files in `curriculum/schema/` (one per file type, with a `schema_version` field), versioned with the data contract. Optional metadata blocks are declared as allowed but not interpreted. Changing a domain list, track list or `strands` is a data change plus a schema enum edit.
- Loader (`amt.curriculum.loader`, called at startup and by the validator CLI): parse, validate against schema, then run cross-file checks (every `skill_ids`, `replaced_by`, `prerequisites`, `glossary_terms`, MC ID resolves; no prerequisite cycles; deprecated skills never appear in an active skill's prerequisites; `source` forms per AC-11.7; non-empty `name_he` and `name_en`; each glossary term's `he` or `he_plural` occurs in the misconception `name_he`). Failure aborts startup with a readable error that names file, ID and rule. Counts are reported, never hardcoded (AC-11.3). The same checks run as a CLI (`python -m amt.curriculum.validate`) for QA and CI.
- Selection: config `curriculum.version` (env `CURRICULUM_VERSION`), default the highest semantic version directory. The session records the version (AC-11.2); the teacher view shows it per skill row with the source label derived from `source` (AC-10.9; a skill with only `grade8-spec` or `unverified` never gets the MoE label).
- Access: a read-only `Curriculum` object offers `skills_for(grade, include_deprecated=False)`, `prerequisites(skill)`, `demo_subset(grade)`, `glossary_terms(ids)`, `misconceptions_for(skill)`, `track_note(skill, track)`. Agents and the planner receive slices from this API only; prompts get terms and notes as data. The glossary is also the input of the QA terminology gate.
- Verification flags: `verified` is never written by code or agents (hebrew-math-rtl authority rules); the loader only reads it.
- Hot reload is not provided; a restart picks up a new version (AC-11.4).

## Consequences
- Positive: curriculum updates are data changes; validation catches broken references before a demo; QA and the app share one validator.
- Negative / trade-offs: the schema files are one more artifact to maintain; unversioned `ladder-config.yaml` can drift from a curriculum version (mitigated by recording its version per session); the new files (`demo-subset.yaml`, `personas.yaml`, `problems/`) do not exist yet and must be authored by the learning-designer before Build.
- Follow-ups: learning-designer to create the files above (see PRD impact in the cycle report); developer builds loader and validator; QA adds a fixture-version swap test (AC-11.4) and the demo-subset swap test (AC-06.4).

## Privacy impact
Curriculum data contains no student data. Personas are synthetic by rule (PR-7); the persona file must hold codes and labels only, never a real person's name. Nothing from sessions is written back to curriculum files.

## Cost impact
None.

## Amendment 1 (2026-12-01, cycle 13): ladder config is versioned with the curriculum
Status of this ADR is still Proposed, so the Layout bullet above was edited in place to point here; this section records why. Once the ADR is Accepted, any further path change needs a new ADR that supersedes it.

Reason: architecture risk A-R4 (unversioned `ladder-config.yaml` drifts from a curriculum version). The learning-designer already created `curriculum/v0.3/ladder-config.yaml` (`ladder_config_version: "0.3"`, `bound_curriculum_version: "0.3"`, v0.2 numbers unchanged, new blocks `mastery` and others added). The root file `curriculum/ladder-config.yaml` (v0.2) is left untouched as history.

Changes to the Decision:
- Path: the ladder config for a session is `curriculum/<selected version>/ladder-config.yaml`. The loader reads it from the same directory as the skill map; there is no root-level fallback. A version directory without the file fails startup (readable error naming the directory), so a curriculum version cannot silently run on another version's thresholds.
- Schema: `curriculum/schema/ladder-config.schema.json` (new, one more file type). Required: `ladder_config_version`, `bound_curriculum_version`. Cross-file check: `bound_curriculum_version` must equal the directory's curriculum version (mismatch fails startup). The session records `curriculum_version` and `ladder_config_version`; both appear in the teacher view (AC-11.9, AC-10.9).
- `curriculum/ladder-config.yaml` (root, v0.2) is not loaded by the application. It is kept only as a historical copy until the learning-designer removes it; the validator warns if it is present and differs in version from the selected one, and ignores it.
- Documents that said `curriculum/ladder-config.yaml` (ADR-0002, ADR-0003 allow-list sentence, `docs/architecture.md`) now mean `curriculum/vX.Y/ladder-config.yaml`; the event allow-list is read from `logging.events` of the selected file. This is a path rename, not a change of those decisions.
- Follow-up for the PRD: the PRD header and several ACs name `curriculum/ladder-config.yaml` (v0.2); the product-manager should repoint them (see cycle 13 report).

Options for the amendment: (A) keep unversioned root file and record its version (original decision; rejected, drift risk A-R4 and no way to run an older curriculum with its own thresholds); (B) version per curriculum directory (chosen; costs one copy per curriculum version, which is the intent because thresholds are tuned per version); (C) separate `ladder/vA.B/` tree with its own selector (rejected: two selectors, more mismatch cases for no gain at this scale).

## Amendment 2 (2026-12-02, cycle 15): v0.4 data, artifact blocks, event names and reason codes
Status is still Proposed; this section records the change. The reference version is now `curriculum/v0.4/` (the current directory with `ladder-config.yaml`, `demo-subset.yaml`, `personas.yaml`, `problems/`); `v0.3` stays as history and the loader still selects the highest version by default.

- **Ladder config blocks the schema must cover** (`curriculum/schema/ladder-config.schema.json`, `ladder_config_version` 0.4): `logging.events` (allow-list; the loader builds the Pydantic event models from it, `extra=forbid`), `artifact_events` (`template_id_values`, `source_values`, `kind_values`, `result_values`, `reason_code_values`, `field_rules`, `forbidden_fields`, `signal_effects`, `rung_policy`), `teacher_view_row_types`, `long_pause_rules`, plus the v0.3 blocks (`mastery`, `check_question_selection`, `stepping_stone_definitions`).
- **Event names.** The allow-list kinds in `logging.events` are the only event names. For artifacts they are `artifact_shown`, `artifact_event` and `artifact_failed`. The manifest `opened` event of the first ADR-0007 text does not exist (ADR-0007 Amendment 1). Teacher-view rows are derived from these names through `teacher_view_row_types.rows[].from_events`; a row type that names an event absent from `logging.events` fails startup.
- **Reason codes.** `artifact_events.reason_code_values` is the closed list for `artifact_failed.reason_code`: `render_error`, `params_invalid`, `template_not_allowed`, `mode_not_allowed_at_rung`, `answer_leak_guard`, `load_timeout`. Confirmed by the architect (ADR-0007 Amendment 1, which also maps the gateway's internal failures onto them). Stepping-stone reason codes (`step_failing`, `prerequisite_gap`, `low_confidence_pattern`, `not_used`) stay in `easier_question` and `stepping_stone_definitions`.
- **New cross-file checks** (in addition to the list in the Decision): (1) `template_id_values` equals the template IDs in `app/shared/artifact-schemas/manifest.yaml` and the frontend registry; (2) every `kind_values` entry is a manifest event kind and the reverse; (3) every manifest mode declares `reveals_solution` and `reveals_method` and `reveals_solution` implies `reveals_method`, and `rung_policy` of the config agrees with the manifest flags; (4) every skill `artifact_templates` ID and every problem `artifact.template` resolves to a registry template, the problem's `params` validate against that template's schema, and the template's spec lists the skill (otherwise a warning, for example the Q-E listing of `equation-balancer` on `alg-8-inequality-1var`); (5) every `teacher_view_row_types` event exists in `logging.events`; (6) `forbidden_fields` never appears as a field name in `logging.events`; (7) `stepping_stone.enter_when.max_guided_steps_used` equals `min_guided_steps - 1` (already in `stepping_stone_definitions`); (8) `long_pause_rules` keys parse and `suspended_while` values are known timer states.
- **Hebrew UI labels for tutoring behavior** (rung names, row labels, reasons) are string-table entries marked `verified: false`, not glossary terms (learning-designer review F-7); the loader does not look for them in the glossary.
- **Data-owner requests** (learning-designer): add `rung_policy.reveals_method_min_rung: 2` (v0.5); remove `equation-balancer` from `alg-8-inequality-1var` if Q-E is answered (b).

## Amendment 3 (2026-12-04, cycle 19): active reference version is v0.5
Editorial; no change to the Decision or to Amendments 1-2. Docs now point to `curriculum/v0.5/` (copy of v0.4 with the OQ-31 skill-map change, two glossary terms, one check item, ladder config values unchanged, version fields 0.5; see `curriculum/CHANGELOG.md`). Amendment 2 above is kept as written and describes the v0.4 state. The loader selects the highest version directory, so no code change follows.
