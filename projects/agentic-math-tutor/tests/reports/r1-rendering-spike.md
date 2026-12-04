# R-1 rendering fixture spike (ADR-0005) - outcome

Date: 2026-12-04 · Owner: developer · Status: ran before any chat UI code; result PASS with one finding.

## What was run
- Custom segmenter (`app/frontend/src/rendering/segmenter.ts`), KaTeX wrapper (`katexRender.ts`), `MathText` component, `asciiToTex` and typed-input converter.
- 39 synthetic fixtures in `tests/fixtures/rendering/fixtures.json` (groups: position, numbers, punct, mixed, english, display, escape, streaming, fallback, narrow, artifact caption, teacher row; both languages). Hebrew terms come from the glossary through `{term:id}` placeholders.
- DOM and Unicode assertions, jsdom, KaTeX `strict: "error"`: `app/frontend/tests/rendering/r1-spike.test.tsx` (about 250 assertions, runs inside `make check`). Per fixture: `lang` and `dir` on the bubble, every `.katex` inside a `dir="ltr"` isolate, no Hebrew code point inside `.katex`, expected inline and display counts, `nowrap` plus `unicode-bidi: isolate`, trailing punctuation as a text node outside the isolate, `<bdi dir="ltr">` only in RTL text and only for Latin runs of 2+ letters, open tail as `<code dir="ltr">`, fallback as `<code dir="ltr">` with a content-free `render_fallback` event (reason and length only).
- Geometry assertions, Playwright Chromium (headless shell 159, pinned by `package-lock.json`): `app/frontend/tests/geometry/r1-geometry.spec.ts`, run with `npm run test:geometry` from `app/frontend` (not part of `make check`; needs `npx playwright install chromium`). Result: 7 of 7 pass. No horizontal page overflow at 1280x720, 1920x1080 and 360x640; Heebo and KaTeX faces loaded and no fallback glyph for the fixture strings (canvas probe); glyph boxes of non-stacked formulas in increasing x order; sentence-final punctuation left of the formula in RTL and right of it in LTR; long inline formula does not wrap.
- Advisory screenshots (reviewed by eye, not a gate): `tests/reports/r1-screenshots/fixtures-{1280,1920,360}.png`, plus the chat screen at 1280 (`chat-he-1280.png`, `chat-en-after-switch-1280.png`). They look right: formulas read left to right inside Hebrew sentences, minus signs attached, final punctuation at the visual left end.

## Findings
1. Long inline formula at narrow width (fixture `he-long-inline`, 360 px): the formula never wraps and the page does not overflow, but the bubble scrolls horizontally and in an RTL bubble the scroll origin is at the right, so the start of the formula is hidden until the student scrolls. Mitigation already in ADR-0005 rule 7 (tutor prompt asks for display math when a formula is wider than the bubble); the prompt template slice must carry that rule. Not a blocker.
2. Constructs needing MathJax: 0 of 39 fixtures (ADR-0005 revisit threshold is more than 3). KaTeX is sufficient for the grade 7-9 subset covered.
3. Student-language rule: ADR-0005 says "session language unless more than half of the letters outside math are Latin". Implemented symmetrically (more than half Hebrew also yields `he`, so Hebrew typed into an English session is not rendered LTR). Smallest safe interpretation; the architect may confirm.
4. D-10 starting values are in the CSS and under test (body 18 px, formulas 1.1em). Contrast 4.5:1 is by choice of colors only, not measured; left to QA.
5. Snapshot baselines were not generated (screenshots are advisory per ADR-0005); QA decides whether to add `toHaveScreenshot` baselines.

## Not covered by this spike
Artifact captions and the teacher view are covered only as text fixtures (`he-artifact-caption`, `he-teacher-row`, `en-teacher-row`); the real components do not exist yet. Safari was not run (NFR-1 needs Chrome and Safari; Chromium only here).
