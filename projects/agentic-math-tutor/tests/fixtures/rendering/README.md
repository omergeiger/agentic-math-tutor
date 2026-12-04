# Rendering fixtures (R-1, ADR-0005)

`fixtures.json` is the shared fixture set for the R-1 rendering spike. All text is synthetic. Hebrew math terms are
written as `{term:<glossary id>}` and resolved from `curriculum/vX.Y/glossary.yaml` (via the generated terms table),
never typed here. Used by:

- `app/frontend/tests/rendering/r1-spike.test.tsx` (jsdom DOM and Unicode assertions, runs in `make check`)
- `app/frontend/tests/geometry/r1-geometry.spec.ts` (Playwright Chromium geometry assertions, `npm run test:geometry`)

Fixture fields: `id`, `group`, `lang` (`he` | `en`), `text` (tutor output contract: math only in `$...$`/`$$...$$`),
`math` (expected inline math units), `display` (expected display blocks), `trailing` (sentence-final punctuation that must
be a text node outside the isolate), `bdi` (expected `<bdi dir="ltr">` texts), `fallback` (expected render_fallback
reason), `open` (expected unterminated tail), `width` (optional narrow viewport for geometry), `student_ascii`
(optional typed input run through `typedToMessage`).
