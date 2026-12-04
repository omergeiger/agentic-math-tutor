# Cycle 18 - learning-designer - v0.5 data, UI strings, mock scenarios

- curriculum v0.5 (copy of v0.4): `alg-8-inequality-1var` maps to number-line only (OQ-31 a); demo-subset updated; CHANGELOG entry; Next item (equation-balancer inequality extension with explicit sign flip) recorded in `docs/artifacts/equation-balancer.md`, skill map comment and CHANGELOG. Loader and `gen-terms.mjs` now pick v0.5; `terms.generated.ts` regenerated.
- UI strings: he.json and en.json, 150 keys each; `strings.meta.json` holds verification records. 14 Hebrew strings `verified: human` (F-7, F-9, C-9, W15, W8, E1, rowCheck). All English unverified. "שיחה" used, "סשן" removed. Proposed AI disclosure (`aiDisclosure`, `aiDisclosureScripted`), unverified.
- Mock scenarios: `app/backend/data/mock_replies.yaml` has a `scenarios` block, P01-P09, 41 steps, rungs 1-4, stepping stone (P05), D9 checks, D4 worked-example mode (P07 success, P08 returns to ladder). Terms only via `{term:id}`.
- Glossary: +2 terms (side-of-equation, substitution), unverified; 170 terms, 0 verified. Bank: +`prob-rt-c7` (69 items); P08 updated.
- New checks: `tests/scripts/ui_strings_check.py`, `tests/scripts/mock_scenarios_check.py`.

Open: frontend test `TutorChat.test.tsx:197` fails (old banner text); scenarios not wired into the provider; stale placeholder-status test; PRD/ADRs/wireframes still cite v0.4 and W8 "סשן ניסיון"; no plural form for `{term:id}`.
Note: W8 and E1 were marked `human` on the basis of the human's exact wording (OQ answers 2026-12-02).
