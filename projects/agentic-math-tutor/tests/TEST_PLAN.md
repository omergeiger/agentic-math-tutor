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

## Open test debts

- Pedagogical evals (ladder, personas): no tutor agent yet, N/A until the tutor slice.
- Artifact template spec tests (G8) and teacher view (G9): N/A until those slices.
- CI is authored but not installed (`deploy/ci/`); G1 "CI green" cannot be evidenced yet.
- Screenshot baselines are advisory (ADR-0005); geometry and DOM assertions are the gate.
