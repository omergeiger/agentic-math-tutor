# Developer turn: slice 9, persona picker (W1/W14)

- New `PersonaPicker.tsx`: cards from persona data (label, grade, track, language, synthetic mark), tab order per AC-18.5, free-try radios (grade, track, language; no text input), mock/live notice, retryable load error.
- `App.tsx` routes picker -> `TutorChat`; choice held in memory only; `TutorChat` gained `params` and `onBack`; ended screen has "to start screen".
- Backend: `GET /api/personas` extended with `scripted` and `options`; loader gained `Curriculum.grades` and `tracks` (data-driven).
- Tests: 15 vitest, 1 pytest. `make check` passed.
- Flagged: aiDisclosure strings were unverified in `strings.meta.json` (orchestrator set them to `human` per the 2026-12-04 answer); no chat-to-picker button in W1.
