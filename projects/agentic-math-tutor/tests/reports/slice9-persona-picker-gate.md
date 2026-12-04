# Slice 9 gate: persona picker (W1, W14)

Date 2026-12-05. Mock provider only, synthetic personas only, no network. Applied: loop-plugin:hebrew-math-rtl, loop-plugin:minors-privacy. Slice gate only; other release-gate items not run. App code not modified; nothing committed or pushed.

## Verdict: PASS (0 blocking, 0 major, 1 minor defect, 2 observations)

## Evidence
- `make check` from `projects/agentic-math-tutor/`: exit 0, final line `check: OK`. Backend pytest 132, vitest 409 (10 files), QA suites (evals, terminology, privacy) 266, all pre-commit hooks passed (ruff, prettier, eslint, secrets scan). Before QA additions: vitest 395, QA suites 258.
- Diff reviewed: `PersonaPicker.tsx`, `App.tsx`, `api.ts` (`getPicker`), `TutorChat.tsx` (params, `onBack`), `routes.py` (`/api/personas`), `loader.py` (`grades`, `tracks`), `app.css`, i18n tables and `strings.meta.json`.

## Review against criteria
| Item | Result |
| --- | --- |
| AC-18.1 cards from persona file, not hardcoded (id, label, grade, track, language, synthetic mark) | PASS. Backend lists scripted personas in file order; frontend renders exactly what it is given (9-persona and empty-list tests) |
| AC-18.2 persona start presets grade, track, language, personaId | PASS. `onStart` and App-level test assert `created_params` |
| AC-18.3 no text input, no name or id field, labels synthetic | PASS. Only radios and buttons, no `form`, no textarea, select or contenteditable; labels match `synthetic: true` entries (pattern: invented first name plus optional "(EN UI)" tag; no digits, contact or surname); label rendered as text, not markup |
| AC-18.5 keyboard reach, no horizontal scroll | PASS (jsdom Tab order: EN, עב, cards in data order, then free-try radios). CSS grid `auto-fill` wraps. Pixel check at 1280x720 not done in jsdom: needs the browser e2e pass |
| AC-01.3 no sign-in or personal detail, coarse selectors | PASS. Grade, track, language radios only |
| AC-14.4 mock notice vs live notice, mutually exclusive | PASS. `scripted` comes from `provider.is_scripted`; exactly one notice node. Reply-script check of AC-14.4 belongs to a later slice |
| AC-22.1 / W1 / W14 conformance | PASS with wording note O-S9-01. Order EN switch, title, heading, cards, free try; synthetic mark; English variant LTR |
| hebrew-math-rtl: dir and lang | PASS. `.picker` gets `lang` and `dir`; `documentElement` follows; persona label has its own `lang`/`dir` (Omar `ltr`, others `rtl`); id forced `ltr`. No math or formulas on this screen; chrome strings contain no hand-typed glossary term (existing i18n test, green) |
| Logical CSS only | PASS. `css-logical.test.ts` green (uses `margin-inline-*`, `inline-size`, `min-block-size`) |
| Language switch keeps focus and order | PASS (new test). Focus stays on the pressed switch, cards are not remounted, Shift+Tab returns to EN, chosen free-try grade and track survive the switch |
| minors-privacy: storage | PASS (new test). `Storage.setItem` never called, `localStorage`/`sessionStorage` empty, `document.cookie` empty after browsing and starting both ways |
| minors-privacy: network and payload | PASS (new tests). Client calls only `/api/personas`, `no-store`, `credentials: omit`, no body or query. Payload keys closed to `personas`, `options`, `scripted`; no scenario text (turns, opening, intents, utterances), no session id, no Set-Cookie, no client cookie; query string content not logged by the app |
| Data-driven options | PASS. `grades` equals active skill-map grades, `tracks` equals ladder-config track keys (tests read the YAML independently); card values are within the option lists; frontend honors a reduced option list and defaults sensibly (grade 8, else first; standard, else first) |
| String table and `strings.meta.json` | PASS. `aiDisclosure` and `aiDisclosureScripted` are `"human"` in both languages with the 2026-12-04 Q-AI-DISCLOSURE ref (new test), he/en keys match, no empty strings; `pickerLoadError` is `false` (teacher review pending) with a proposal ref, consistent with other unverified keys |

## Defects
- **D-S9-01 [minor]** Unknown grade or track key blanks the whole picker. Repro: the backend sends `options.grades` from the skill map and `options.tracks` from ladder-config; `PersonaPicker` builds `L(\`grade_${g}\`)` / `L(\`track_${k}\`)` and `t()` throws `missing string key: grade_10`, an uncaught render error (confirmed with a render probe; it aborts the run, so the committed test characterises the `t()` throw instead). Latent today (7 to 9 and 3 tracks only), but it contradicts "options are data driven" the moment a grade 10 skill or a fourth track is added, and there is no error boundary. Suggested fix: filter the options to keys present in the string table (or add a fallback label), and add an error boundary in `App`. Card start is also silently a no-op for a persona grade outside 7 to 9 (`isGrade`).

## Observations (not defects)
- O-S9-01 `freeTryMockNotice` says "choose a problem from the list", but the picker has no problem list (wording copied from W14). Confirm with the learning-designer that the chat offers the bank list (AC-14.4) or reword when the matching rule lands.
- O-S9-02 `freeTryLiveNotice` is marked "only after Q-TERMS" in meta; it is reachable only on a live provider, which the build does not have. Keep it out of any real-student use until reviewed.
- O-S9-03 Card labels come out as "Omar (EN UI)" per the data file, wireframe shows "Omar". Fine, data owned by the learning-designer.
- O-S9-04 The free-try language radio does not change the UI language until Start, and once chosen it no longer follows the EN/עב switch. Acceptable; noting for the demo script.
- Not covered here: real-browser layout at 1280x720 and 1920x1080 and visual RTL check (needs the e2e/screenshot pass).

## QA additions
- `tests/privacy/test_slice9_picker.py` (new, 8 tests): payload closed shape, no content leak, headers and cookies, synthetic labels, file order and count, options equal curriculum data, stateless listing, no content in logs.
- `app/frontend/tests/PersonaPickerQA.test.tsx` (new, 14 tests): storage and cookie silence, no identity inputs, HTTP client calls, card payload keys, 9 and 0 persona lists, markup-safe labels, string coverage, D-S9-01 characterisation, focus and order under language switch, state kept across switch, label dir, meta `human` flags for the AI disclosure strings.
- Existing 12 developer tests for the picker and routing all pass.

## Defect state
- D-S9-01: OPEN (minor, latent; does not block the demo).
