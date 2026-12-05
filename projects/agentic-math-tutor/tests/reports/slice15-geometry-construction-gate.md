# Slice 15 gate: geometry-construction template, last Tier 2 artifact (re-gate after D-S15-01, -02, -03)

## Re-gate (2026-12-05, after developer fixes and rulings 10 and 11): PASS

Verdict: PASS for slice 15. D-S15-01, D-S15-02 and D-S15-03 are CLOSED. No new defects. Mock provider only, synthetic data only. No app source edited; nothing committed or pushed.

Numbers:
- `make check`: `check: OK` (ruff, ruff-format, mypy, prettier, eslint, secret scan, ADR index pass). Backend pytest 751 passed; vitest 566 passed (20 files, was 561); QA suites (tests/evals, terminology, privacy) 692 passed, 0 failed.
- Frontend dist was stale (built 05:45, sources newer); rebuilt with `npm run build` before the browser runs.
- Slice 15 browser e2e (real Chromium, he and en, 1280x720 and 360x740): 394 PASS, 0 FAIL (was 284 PASS, 10 FAIL). Server log (297 lines, DEBUG root logger): 0 hits for the sentinel name, phone number and the sentinel marker.
- Regression browser scripts: slice 10 g8 52 PASS / 0 FAIL; slice 11 teacher view 147 / 0; slice 12 number line 108 / 0; slice 13 function grapher 784 / 0; slice 14 equation balancer 244 / 0.

Defect closure:
- D-S15-01 CLOSED: the 8 clipped and overlap FAILs are gone at he/en, 1280/360. Tags are on the stroke, at least 22 px across, not clipped, not overlapping labels or each other.
- D-S15-02 CLOSED: the strict Test 6 check passes with no allowance for role tags. The SVG text set is only vertex letters, digits, `?`, `a`, `b`, `c`; tags are exactly the letters a, b, c; the HTML legend has three rows outside the SVG, inherits the page dir, and names the roles in the UI language.
- D-S15-03 CLOSED: new browser test for ruling 11 (label and pairing variants, he/en, 1280/360): 40 interaction events, then a 41st is sent; the mark or pair stays visible, no error element and no console error; Check sends the full role map (3 entries) or pair set, is graded correct and the figure locks. 16 new PASS lines.

Test changes (QA file `tests/e2e/slice15_geometry_browser.mjs`), to match rulings 10 and 11:
- The old spec encoded Hebrew or English role words in tags (ruling 7). Replaced by: tags are exactly the Latin letters a, b, c; strict no-Hebrew check; SVG text-set check; tag size at least 22 px; HTML legend checks (three rows at `show_solution`, none and no tag before any mark at rungs 1-3, one tag and one legend row after the first mark).
- The tag overlap check no longer counts a tag's own letter as another label (it was a false positive once tags became text inside the tag group).
- Added the 41st-mark test (ruling 11).

Carried: CI not installed (devops); real-model run not approved, none made; all glossary terms unverified; no persona script attaches a balancer; slice 1 e2e not re-run this cycle. Minor and untested: rulings 10(d) (tag sliding or figure scaling on very short sides) is covered only through the bank items prob-py-01, prob-py-02 and prob-tc-03.

---

# Earlier gate (cycle 42, superseded by the re-gate above)


Date: 2026-12-05. Skills applied: `loop-plugin:artifact-template-spec`, `hebrew-math-rtl`, `minors-privacy`, `escalation-ladder`, `qa-release-gate` (slice scope). Mock provider only, no real model calls, synthetic data and sentinel strings only. No app source edited; nothing committed or pushed. QA files touched: `tests/TEST_PLAN.md`, this report, and `tests/e2e/slice13_function_grapher_browser.mjs` (stale Reset step, see "Test fix").

## Verdict: FAIL for slice 15 (one blocking-for-sign-off visual defect, D-S15-01 major, plus a spec conflict D-S15-02). No privacy, ladder or leak defect.

I rate D-S15-01 major, not blocking the build: the figure grades and locks correctly, but the rung-4 worked figure (the P03 demo moment is rung 2, but rung 4 is a demo path) is visibly broken in English at both widths and clipped off-screen at 360 px. Orchestrator may waive; the developer fix is small.

## Results

- `make check`: `check: OK`. Backend pytest 751 passed; vitest 561 passed (20 files); QA suites (tests/evals, terminology, privacy) 692 passed, 0 xfailed, 0 failed; ruff, ruff-format, mypy, prettier, eslint, secret scan, ADR index pass. `@pytest.mark.xfail` markers in repo: 0. CI still not installed (carried).
- Slice 15 QA file `tests/evals/test_slice15_geometry_qa.py` (already in the tree): 50 passed.
- Browser e2e (real Chromium, he and en, 1280x720 and 360x740, built SPA, mock provider):
  - slice 15 geometry: 284 PASS, 10 FAIL (all in `show_solution` of `prob-py-01`, see D-S15-01 and D-S15-02).
  - slice 14 equation balancer: 244 PASS, 0 FAIL (was 6 FAIL).
  - slice 13 function grapher: 784 PASS, 0 FAIL after the test fix below (script crashed before: it clicked Reset after a correct answer).
  - slice 12 number line: 108 PASS, 0 FAIL. Slice 11 teacher view: 147 PASS, 0 FAIL. Slice 10 g8: 52 PASS, 0 FAIL.

## Slice 14 defects

| ID | Status | Evidence |
| --- | --- | --- |
| D-S14-01 worked sequence for `prob-sy-02` | CLOSED | QA test asserts `x=3` and `y=5` in the worked lines (passes); strict xfail removed, repo xfail count 0. |
| D-S14-02 equal sign alignment | CLOSED | slice 14 browser script 0 FAIL (the 6 alignment FAILs are gone) at he/en, 1280/360. |
| D-S14-03 (a) `result: none` read as no change, (b) distinct line names | CLOSED in source and DOM, (a) not exercised in a browser | Client handles `"none"` explicitly, `eb.group.lineFirst` differs from `lineSecond` (QA source test); browser 0 FAIL. Residual: the over-cap click path is still verified by source only. Minor, carried. |
| D-S14-04 answer row after cap | RULED and implemented | spec section 11; QA test: 8 steps, step 422, reset 422, answer graded correct. |
| D-S14-05 Hebrew teacher name | RULED and implemented | glossary v0.9 term `solving-equations` = "פתרון משוואות", `verified: false`; `teacher_strings.yaml` he updated. |

## Geometry-construction spec ACs and gate items

| Item | Result | Evidence |
| --- | --- | --- |
| Test 1-3 grading, partial with `mc_id`, lock, one hypotenuse (ruling 4), 40-interaction cap (ruling 5) | PASS | QA eval file (50 passed); 0 or 2 or 3 hypotenuses give 422 `params_invalid`, no event, not an attempt. |
| Test 4 no solution before rung 4 (escalation-ladder) | PASS | DOM and SSE contain no role, pair or value at rungs 1-3 in he and en (browser PASS lines); `show_solution` refused below rung 4, accepted at rung 4 and worked-example state; script validator refuses it earlier; labelling never yields `incorrect` so no wrong_streak feed; D9 check question still follows. |
| Test 5 labelling and pairing flows, keyboard, neutral feedback | PASS | Browser run: wrong then right flows, buttons at least 40 px at 360, Escape. |
| Test 6 not mirrored, canvas LTR and identical in he and en | PASS | Vertex x-order and transform identical across languages. |
| Test 6 "SVG contains no Hebrew `<text>`" | FAIL, D-S15-02 | Rung-4 role tags are Hebrew text in the SVG in he (["יתר","ניצב","ניצב"]); spec ruling 7 requires text tags but line 80 and Test 6 forbid Hebrew SVG text. |
| Ruling 7 role tags layout | FAIL, D-S15-01 | see defects. |
| hebrew-math-rtl | PASS except D-S15-02 | Terms via `{term:}`; labels Latin; formulas isolated LTR; page does not overflow. |
| minors-privacy | PASS | Events hold ids, kinds, results, counts only; server log (435 lines) has 0 hits for the sentinel name, phone number, side names, role words; no storage, cookies or IndexedDB; same-origin POSTs only; console clean; QA DEBUG scan passes. |
| Escalation ladder, adaptation | PASS / N/A | P03 scripted figure appears with nothing on the wire; no level or track branch in this template. |
| Glossary | PASS | `gc.*` strings via glossary terms; new term `geometric-drawing` unverified. All glossary terms remain unverified (informational). |

## Defects

- D-S15-01 [major, developer] OPEN: rung-4 role tags are mispositioned. Repro: run `tests/e2e/slice15_geometry_server.py` plus `slice15_geometry_browser.mjs`, or open `prob-py-01` with `show_solution`. English: tag text is the full glossary term "leg (of a right triangle)" (`gc.role.leg`), 3 tags wide, overlapping the "?" and "4" labels and each other at 1280 (bboxes 172..500 against SVG 225..745), and at 360 px the BC tag starts at x = -9 (off the viewport) and runs over the figure. Hebrew: tags overlap the length labels "4", "3" and "?" and the top tag touches the SVG edge. 8 FAILs (clipped and overlap checks, he and en, 1280 and 360). Screenshots: `tests/reports/slice15-screenshots/*prob-py-01_show_solution*`. Source: `GeometryConstruction.tsx` around line 330 (`outward(f, mid, 38)`). Fix: use a short tag (en "leg", "hypotenuse"; consider a dedicated short key or `short_en`), place tags farther along the outward normal with a halo, clamp to the viewBox.
- D-S15-02 [minor, learning-designer then developer] OPEN, spec conflict: ruling 7 (cycle 41) requires role text tags in the SVG, but the spec "i18n" section (line 80) and Test 6 say the SVG has no Hebrew `<text>`. The build follows ruling 7, so Hebrew ("ניצב", "יתר") is drawn inside the SVG; the browser's strict Test 6 check FAILs twice (he, 1280 and 360). Resolve either by amending Test 6 to allow glossary role tags, or by rendering tags as HTML overlaid on the canvas. The lenient check ("no Hebrew except role tags") passes.
- D-S15-03 [minor, developer] carried from D-S14-03: the over-cap client reaction is not covered by a browser test.

## Test fix (QA file)

`tests/e2e/slice13_function_grapher_browser.mjs` clicked the Reset button after a correct answer; since D-S13-01 was closed the button is disabled and the click timed out. It now asserts that Reset is disabled on a solved artifact. Slice 13 browser run: 784 PASS, 0 FAIL.

## Carried items

- CI not installed (devops); real-model run not approved, none made.
- All glossary terms unverified (187 incl. `solving-equations` and `geometric-drawing`); `eb.*` and `gc.*` strings `verified: false`.
- No persona script attaches a balancer; P03 attaches a geometry figure.
- Slice 1 e2e script not re-run this cycle; TEST_PLAN slice 15 section added.

## Recommendation

Do not advance slice 15 until D-S15-01 is fixed and the slice 15 browser script is re-run (expect only the D-S15-02 pair to remain until the spec conflict is ruled). Rulings needed from learning-designer on D-S15-02.
