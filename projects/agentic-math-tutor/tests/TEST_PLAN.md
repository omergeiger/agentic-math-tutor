# Test plan - Agentic Math Tutor

Owner: qa-engineer. Status: started with Slice 1 (chat shell). Rows for later slices are placeholders until those slices land.
Rules: synthetic personas and sentinel strings only; mock provider only (`AMT_PROVIDER=mock`); no real model call until the ADR-0010 gate is met (Q-TERMS).

## Suites and how to run

| Suite | Location | Command (from `projects/agentic-math-tutor/`) |
| --- | --- | --- |
| Backend unit and API | `app/backend/tests/` | `make check` (pytest, coverage) |
| Frontend unit, DOM rendering, R-1 fixtures (39) | `app/frontend/tests/` | `make check` (vitest, coverage) |
| R-1 geometry (Chromium) | `app/frontend/tests/geometry/r1-geometry.spec.ts` | `cd app/frontend && npm run test:geometry` |
| Slice 1 browser e2e on the built SPA | `tests/e2e/slice1_chat_e2e.mjs` | start the demo server, then `BASE=http://127.0.0.1:<port> node tests/e2e/slice1_chat_e2e.mjs` |
| Privacy (backend) | `tests/privacy/` | `uv run --project app/backend pytest -c app/backend/pyproject.toml tests/privacy --no-cov` |
| Terminology and no-hardcoded-curriculum | `tests/terminology/` | `uv run --project app/backend pytest -c app/backend/pyproject.toml tests/terminology --no-cov` |

Coverage floors (ADR-0009 T-5, accepted for the first Build slice): 85 percent on `privacy/`, `curriculum/`, `session/`, `api/`; 70 percent overall.

## Slice 1 traceability (chat shell)

| PRD item | Test | Status 2026-12-04 |
| --- | --- | --- |
| AC-16.1 controls visible at 1280x720 | e2e (all controls inside viewport, no page scroll, no voice placeholder) | pass |
| AC-16.3 live preview, LTR isolate | e2e + vitest FormulaPreview/TutorChat | pass |
| AC-16.4 thinking indicator | e2e (<= 200 ms) + vitest | pass |
| AC-16.5 no internals in chat DOM | e2e DOM text scan | pass |
| AC-16.6 end session clears data | e2e (DOM, 410 after end) + vitest + backend | pass (UI-1 return is a "new conversation" screen; persona picker is a later slice) |
| AC-16.7 ASCII typing table | vitest `typedInput`, `asciiToTex` | pass (unit) |
| AC-17.1, 17.2 language switch, per-bubble dir | e2e + vitest | pass |
| AC-17.3 mirrored layout, formulas unmirrored | e2e screenshots (reviewed by eye) | pass (visual) |
| AC-03.2 / ADR-0005 rendering rules | R-1 fixtures (DOM, 39) + geometry (7) + real-chat punctuation check in e2e | pass |
| AC-13.1, AC-13.6, PR-1..PR-6, NFR-5 (shell scope) | `tests/privacy`, e2e storage and network checks | pass, see report findings |
| AC-12.1 glossary conformance | `tests/terminology` | partial: see D-S1-03 |
| AC-16.2, 18.x, 19.x, 20.x (artifacts, picker, teacher view, error states beyond retry) | not in Slice 1 | not run |

## Carried items (owner and status are tracked in `tests/reports/slice1-chat-shell-gate.md`)

S-1..S-4 quiz shuffle (needs quiz slice), T-1..T-4 toolset privacy, L-1..L-5 live provider (not built), W-8..W-10 wireframe doc hygiene, P-4..P-6 PRD hygiene.

## Slice 2 traceability (tutor agent and ladder on the mock provider)

Suite: `tests/evals/test_slice2_pedagogy_eval.py` (all nine personas, he and en, student turns read from `curriculum/v0.5/personas.yaml`).
Run: `uv run --project app/backend pytest -c app/backend/pyproject.toml tests/evals --no-cov`. `xfail(strict=True)` marks an open defect (D-S2-xx); fixing it turns the run red until the marker is removed. `make check` now runs these suites (`make qa-suites`) and the pre-commit hooks (`make precommit`, no git hook installed).

| Rule (escalation-ladder, D4, D9, privacy) | Test | Status 2026-12-04 |
| --- | --- | --- |
| Events and rung per turn match the persona file | `test_events_and_rung_follow_the_persona_file_turn_by_turn` | pass (18 runs) |
| No final answer before rung 4 or D4 | `test_no_final_answer_before_rung_four_or_d4`, artifact-mode test | pass |
| Rung 4 only with entry conditions; first help_request never rung 4 | `test_p05_rung_four_entry_conditions_hold`, `test_first_help_request_...`, `test_personas_without_rung_four_conditions_...` | pass; load-time enforcement missing (D-S2-06) |
| Check after success posed, last, with C-9 divider | `test_check_question_follows_every_close_...`, divider test | pass except P08 (D-S2-03) |
| Transitions explained by a signal | `test_every_escalation_carries_its_trigger_signals` | pass except P08 (D-S2-04); 4 to 3 not logged (D-S2-05) |
| Stepping-stone choice and reason logged | `test_stepping_stone_choice_and_reason_are_logged` | pass |
| D4 events, order, no D4 without explicit statement | `test_d4_*` | pass; event lag (D-S2-08) |
| Adaptation by track / preference (G4) | `test_threshold_adjustments_...`, `test_tracks_are_observable_...` | pass (engine thresholds identical per OQ-12) |
| Events carry no content; coded values only; logs and stdout clean | `test_events_are_coded_and_never_contain_message_content` | pass |
| Loopback on a wide bind (real socket) and single worker | `test_wide_bind_...`, `test_launcher_refuses_...` | pass; clean message missing (D-S2-07) |
| AI disclosure | vitest `TutorChat.test.tsx` + string test | pass |
| Glossary conformance of persona scripts (G6) | `test_persona_scripts_type_no_math_words_outside_the_glossary` | FAIL (D-S2-01) |

## Open test debts

- Teacher view (G9) and artifact templates (G8): N/A until those slices. The persona picker is not in the UI yet, so persona sessions are verified through the API only (no browser run of a persona session).
- The mock tutor never reads student text, so the eval proves script conformance, not a ladder engine (D-S2-09). Re-run the same eval against the live-provider engine when it exists.
- Artifact template spec tests (G8) and teacher view (G9): N/A until those slices.
- CI is authored but not installed (`deploy/ci/`); G1 "CI green" cannot be evidenced yet.
- Screenshot baselines are advisory (ADR-0005); geometry and DOM assertions are the gate.
