# ADR-0005: RTL/LTR and math rendering (segmenter, KaTeX, isolates, fixture spike)

Status: Accepted (accepted by human, 2026-12-04, with the Architecture phase; the R-1 fixture spike runs before any chat UI work)
Date: 2026-12-01
Deciders: architect (proposal); learning-designer (glossary and terminology rules); qa-engineer (testability)
Related: PRD US-02, US-03, US-08, US-17, US-19, US-21; AC-03.1 to AC-03.3, AC-14.3, AC-16.1, AC-17.1 to AC-17.3, AC-19.4, AC-21.1 to AC-21.3; D-10; R-1; skill `hebrew-math-rtl`; ADR-0001 (S1: React/Vite, KaTeX), ADR-0002 (tutor output contract), ADR-0006 (voice transcript preview)

## Context
- Hebrew text (RTL) and math (LTR) are mixed in chat bubbles, student input previews, artifact captions and the teacher view. Rendering errors are the most visible demo risk (R-1).
- The `hebrew-math-rtl` skill fixes the rules: `dir` per message from its language, every expression an isolated LTR unit, expressions written left to right as in Israeli textbooks, minus sign attached on the left, sentence-final punctuation at the visual left end, no line break inside an expression, Latin variables, coordinate systems and number lines never mirrored, fonts with Hebrew glyphs and math symbols.
- The tutor output contract (ADR-0002) is: math only inside `$...$` or `$$...$$`, everything else text. Replies stream token by token (SSE), so a bubble is often rendered while a math span is still open.
- The demo must work offline on a laptop and projector at 1280x720 (AC-14.3, AC-21.1); no third-party scripts or CDN fonts (PR-6).
- Testability: AC-03.2 requires DOM and Unicode assertions plus a screenshot fixture; pixel-only checks are fragile across machines.

## Options considered
### Option A: Small custom segmenter plus KaTeX, math isolated in an LTR wrapper
A pure TypeScript function splits a message into text and math segments (`$...$`, `$$...$$`, escaped `\$`), a React component `MathText` renders text runs in the bubble direction and each math segment with `katex.renderToString` inside `<span class="math" dir="ltr">` (display math in a block with `dir="ltr"`). KaTeX is bundled; fonts are bundled.
- Pros: one small, unit-testable function owns the contract; handles an unterminated `$` during streaming (render the open tail as plain `<code dir="ltr">` until it closes); no Markdown dependency to configure; synchronous rendering, fast, offline; KaTeX output is DOM and MathML (`htmlAndMathml`) for DOM assertions and screen readers.
- Cons: we own the segmenter (about 100 lines) and must keep it in step with the tutor output contract; KaTeX covers less LaTeX than MathJax (enough for grades 7-9).
- Cost: free (KaTeX, MIT; Heebo, OFL).
### Option B: remark-math plus rehype-katex Markdown pipeline
- Pros: standard ecosystem, full Markdown for free.
- Cons: tutor output is not Markdown beyond paragraphs and bold; the pipeline re-parses on every streamed chunk and handles unterminated math poorly; more dependencies to pin; `dir` isolation and the streaming fallback still need custom plugins, so it saves little.
- Cost: free.
### Option C: MathJax 3 (SVG or CHTML output)
- Pros: broadest LaTeX coverage, accessibility extras.
- Cons: larger bundle, asynchronous typesetting causes flicker while streaming, slower first paint on a projector laptop; SVG output makes DOM-order assertions harder.
- Cost: free.
### Option D: Plain Unicode math (no typesetting, `2x + 3 = 7` as text in an LTR span)
- Pros: trivial.
- Cons: fractions, roots, exponents and inequalities look wrong or ambiguous; fails the "textbook look" demo bar and the formula-preview requirement.
- Cost: free.

## Decision
Option A, with these rules (the contract for the `rendering/` module and for QA):

1. Direction and language
   - `lang` and `dir` on the document root follow the session language (AC-17.1). Each bubble sets its own `lang` and `dir` from the message's language field (the Orchestrator stamps tutor messages with the session language; for student text, the language is the session language unless more than half of its letters outside math are Latin). Existing bubbles keep their `dir` when the language switch changes (AC-17.2).
   - Layout uses CSS logical properties only (`margin-inline-start`, `text-align: start`, `inset-inline-*`); a stylelint rule bans physical `left`/`right` properties outside artifact internals. This gives the mirror layout of AC-17.3 without a second stylesheet.
2. Math isolation
   - Every math segment renders inside `<span class="math" dir="ltr" style="unicode-bidi: isolate; white-space: nowrap">`, display math in a `<div class="math-display" dir="ltr">` that is centered and may scroll horizontally inside itself (`overflow-x: auto`, never the page).
   - Math is written left to right as in the source TeX. The minus sign is attached to its operand by KaTeX (`-5`, `x-3`); a leading minus after a Hebrew word stays inside the isolate.
   - Sentence-final punctuation after a formula is a text node outside the isolate, so in an RTL paragraph it lands at the visual left end (skill rule 5). A segment that begins a line is still an isolate, so the paragraph direction is unaffected.
   - Latin runs of two or more letters that are not math (for example "Pythagoras", catalog IDs such as `MC-neg-bigger-is-greater`, skill IDs) are wrapped in `<bdi dir="ltr">` in RTL text. Teacher view IDs always use `<bdi dir="ltr">`.
3. Math content rules
   - Hebrew letters never appear inside a math segment (variables are Latin letters). A validator rejects `\text{...}` with Hebrew; the segment then falls back (below) and the event `render_fallback` is logged with the segment's length only (no content, PR-2).
   - KaTeX configured with `throwOnError: true` (caught by our code), `trust: false`, `strict: "error"` in tests and `"ignore"` in the demo, no user macros, `output: "htmlAndMathml"`.
   - A malformed or unterminated segment renders as `<code dir="ltr">` showing the raw source; the bubble never breaks.
   - A literal dollar sign in running text is written `\$` by the tutor and by the student input converter; the segmenter treats `\$` as text.
4. Student input
   - The input is `dir="auto"` and accepts mixed Hebrew and math. Math in student input is typed as plain ASCII math (`2x+3=7`, `x^2`, `sqrt(16)`, `3/5`, `<=`). A small converter `asciiToTex` (same grammar as the canonical form of the ASR spike normalizer, so typed and spoken input share one parser) produces TeX for a live KaTeX preview under the field. Unparseable input shows the preview as `<code dir="ltr">` with the raw text and does not block sending. The preview component is also the confirmation view for voice transcripts (ADR-0006).
5. Artifacts and teacher view
   - Every artifact root sets `direction: ltr` on drawing areas (axes, number lines, coordinate systems, tick labels, numbers) and `dir` from the language only on Hebrew captions and instructions. Number lines run left to right with negatives on the left in both languages. Nothing in a drawing area uses logical-direction CSS.
   - The teacher view uses the same `MathText`, the same `dir` rules and the glossary-based string tables.
6. Terminology
   - Hebrew math terms in UI strings, prompts and artifacts come only from `curriculum/vX.Y/glossary.yaml`; i18n tables for terms are generated from it at build time, so QA's glossary conformance test compares rendered terms to the glossary.
7. Fonts and layout
   - Bundled OFL Heebo (Hebrew and Latin) for text, bundled KaTeX fonts for math; no CDN. A test asserts that no glyph falls back (document font loading check plus a canvas missing-glyph probe for the fixture strings).
   - Starting values for D-10 (proposals for QA to confirm): chat body 18 CSS px, formulas not smaller than the body (KaTeX `font-size: 1.1em` inside the bubble), contrast 4.5:1. Long inline formulas never wrap (`nowrap`); a bubble allows its own text to wrap around them. If an inline formula is wider than the bubble, the tutor prompt template asks for display math (`$$`) instead and the display block scrolls inside itself.
8. Streaming
   - The segmenter is incremental-safe: it renders closed segments with KaTeX and shows an open tail as plain text in `<code dir="ltr">` until the closing `$` arrives, then swaps. Formulas already rendered are not re-typeset on each token (memoized by segment source).

Verification (fixture spike R-1, before the chat UI): about 30 fixtures in `tests/fixtures/rendering/` cover the checklist of the skill (Hebrew sentence with an equation at start, middle and end; negatives, fractions, exponents, inequalities, parentheses, roots; sentence-final punctuation after a formula; mixed Hebrew and English; narrow width; both languages; artifact captions; teacher view rows). Assertions, in order of weight:
- DOM: `dir` and `lang` on root and bubble, every `.katex` inside a `dir="ltr"` isolate, no Hebrew code point inside `.katex`, trailing punctuation a sibling text node.
- Geometry (Playwright, Chromium): glyph boxes of a formula are in increasing x order for the source order (checks the "logical order equals displayed order" part of AC-03.2), the final punctuation box lies left of the formula's left edge in RTL, no horizontal overflow of the page at 1280x720, 1920x1080 and a narrow width.
- Screenshot snapshot per fixture with a small pixel tolerance, baselines generated on the pinned Playwright Chromium; snapshots are advisory (reviewed by eye), geometry and DOM assertions are the gate.

## Consequences
- Positive: one small module owns direction and isolation; rules are testable without eyeballing; streaming never shows broken math; offline; no new paid or third-party dependency; typed and spoken input share one preview.
- Negative / trade-offs: custom segmenter and `asciiToTex` converter are code we maintain; KaTeX lacks some LaTeX (no problem for the grade 7-9 subset, to be confirmed by the fixture set); bundled Heebo and KaTeX fonts add about 1 MB to the build; screenshot baselines depend on the pinned Chromium.
- Follow-ups: (1) developer builds the 30-fixture spike before any chat UI work (R-1; human-confirmed order, 2026-12-04: the R-1 fixture spike is the first Build task touching the frontend and the chat UI starts only after it has run); (2) qa-engineer owns the fixture list and the geometry assertions; (3) learning-designer confirms the typed ASCII math syntax for students is acceptable for ages 12-15 (PRD gap, see report); (4) D-10 font thresholds fixed by QA with the architect after the spike; (5) revisit the decision if more than 3 fixtures need a MathJax-only construct.

## Privacy impact
Rendering is client-side and touches message text only in memory. No data is stored; no third-party scripts, fonts or CDNs (PR-6). `render_fallback` events carry a segment length and a reason code, never content (PR-2, rule 6). Test fixtures are synthetic. No audio involved.

## Cost impact
None. KaTeX (MIT) and Heebo (OFL) are free. No Open Question needed.

## Amendment 1 (2026-12-04, cycle 19): student-language rule is symmetric (confirmed)
Clarifies the wording of section 1, "Direction and language"; the Decision is unchanged. The rule for the `lang` and `dir` of a student bubble is symmetric: count the letters outside math spans; more than half Hebrew gives `lang="he"` and `dir="rtl"`; more than half Latin gives `lang="en"` and `dir="ltr"`; otherwise (a tie, or no letters, for example a bare `2x+3=7`) the session language applies. Hebrew typed into an English session is therefore rendered RTL, and English typed into a Hebrew session LTR. Tutor messages keep the session language stamp. This confirms the implementation recorded in `tests/reports/r1-rendering-spike.md` (item 3); the one-sided wording in section 1 is read as this rule. Existing bubbles keep their `dir` on a language switch (AC-17.2). Test: the rendering fixtures include a Hebrew message in an English session, an English message in a Hebrew session and a math-only message.
