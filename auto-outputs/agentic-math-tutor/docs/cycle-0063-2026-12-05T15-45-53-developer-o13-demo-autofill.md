# Developer turn - O13 demo autofill

Delegated: implement O13 (a)-(f). Result: implemented, `make check` PASS (pytest 897, vitest 601, evals/terminology/privacy 767), `make e2e` 10 of 10.

- Backend: `amt/tutor/autofill.py` (new), `agent.next_reply()`, `GET /api/sessions/{sid}/next-reply?lang=` (read-only; 404 outside autofill sessions, 410 for gone sessions), `demo_autofill` setting (`AMT_DEMO_AUTOFILL=0` disables), `loader.persona_turn()`.
- Frontend: `TutorChat.tsx`, `QuickQuiz.tsx`, `api.ts`, styles, `deliberateMistake` string (he/en, verified: false). Non-quiz artifacts wrapped in `inert`.
- Data: `demo_reply {he, en, verified: false}` on word-reply turns of P02-P09 and P14; CHANGELOG updated.
- Tests: `test_demo_autofill.py`, `demoAutofill.test.tsx`, e2e `o13_autofill_browser.mjs` (P01, P05, P08, EN and HE). Four older e2e launchers pass `demo_autofill=False`.
- Privacy: next-reply endpoint records no event and calls no telemetry; cue text and misconception names stay in the presenter UI; transcript bodies hold only `text` and `lang`.
- Leftovers: P05 turn 8 flagged via `wrong_streak` rule; Hebrew replies unverified; free-practice artifacts not covered in the new browser e2e; nothing committed by the developer.
