# QA engineer - slice 15 (geometry-construction) gate

Verdict: FAIL (two geometry defects; no privacy, ladder or leak defect).
Report: `projects/agentic-math-tutor/tests/reports/slice15-geometry-construction-gate.md`.

- `make check` OK: backend 751, vitest 561, QA suites 692, 0 xfail.
- Slice 15 QA file 50 passed. Browser e2e: slice 15 284 PASS / 10 FAIL; slices 10-14 all 0 FAIL.
- D-S14-01, 02, 03 closed; D-S14-04, 05 rulings implemented.
- D-S15-01 (major, developer): rung-4 worked figure role tags for prob-py-01 overlap labels; at 360 px the BC tag is off-viewport (8 of 10 FAILs).
- D-S15-02 (minor, learning-designer then developer): ruling 7 (text role tags in SVG) conflicts with spec line 80 / Test 6 (no Hebrew text in SVG) (2 FAILs).
- D-S15-03 (minor, developer): over-cap client reaction has no browser test.
- QA fixed slice13 e2e script (Reset disabled after correct answer) and added a slice 15 section to TEST_PLAN.md.
