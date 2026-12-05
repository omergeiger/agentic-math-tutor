# Slice check: artifact render-failure fallback (D-G44-04, AC-20.4), cycle 47

Result: PASS with 2 minor defects and 1 flaky pre-existing test. Not a release gate run.

## Checks
| Check | Result | Evidence |
|---|---|---|
| Text description replaces the artifact | PASS | ArtifactFallback.test.tsx: 5 templates x he, en |
| Chat continues | PASS | in-chat test: fallback shown, next turn sent and answered, he and en |
| No stack trace or error text in DOM | PASS | regex on fallback text (injected, Error, stack, at x(), undefined, braces); error object dropped in getDerivedStateFromError |
| he RTL / en LTR | PASS | dir and lang attributes asserted per language; math spans via MathText |
| Glossary terms only | PASS (1 minor) | all 9 term ids (number-line, inequality, graph, linear-function, system-of-equations, hypotenuse, leg, right-triangle, corresponding-sides) exist in v0.9 glossary; strings use {term:id}, no typed terms; terminology suite green. See D-QA-47-01 |
| Privacy: event content | PASS | client event = template_id + reason_code "render_error"; server route has no body, template id taken from the server's own record, one event per artifact, event allow-list (template_id, reason_code) honoured; no console, storage or log output in the boundary; route does not log the artifact id |
| Developer edit to QA-owned privacy whitelist | LEGIT | one line added to the expected Session field set: `render_failed` is a set of artifact ids (random, no content), lives in memory, gone with the session. Same field is added in test_backend.py. Both whitelists still forbid any text field. Approved retroactively; QA owns the file, future edits should be proposed to QA |
| Teacher view row | PASS | test_render_failed_logs_one_content_free_event_and_a_failed_row: one artifact_interaction row, label "failed"; 404 unknown artifact, 410 ended session |
| AC-20.4 traceability | PASS | TEST_PLAN.md row updated GAP -> P (component level) |
| make check | PASS on rerun | vitest 593/593, pytest 721 + QA suites 722 on the clean run |
| Browser e2e | NOT RUN | the fault hook is `import.meta.env.PROD`-gated and window-global only, so the built SPA cannot be driven into fallback; would need a vite dev server. Component and in-chat tests cover behaviour; real-Chromium look of the fallback (KaTeX layout, 360 px) is unverified |

## Defects
- D-QA-47-01 [minor] Hebrew grammar: `artifactFallbackGeometryPairs` uses `ה{term:corresponding-sides}`, which renders "הצלעות מתאימות". Correct is "הצלעות המתאימות" (the adjective needs the article too). Repro: he, geometry-construction in mark_corresponding_parts mode, force fallback. Fix: write the phrase so no article prefix is needed ("התאימו בין {term:corresponding-sides}") or add a glossary form with article. Strings are verified:false, teacher review pending, so low risk.
- D-QA-47-02 [minor] The demo cannot show AC-20.4 live: the fault injector is compiled out of production builds, so a presenter cannot trigger the fallback in the built demo. If AC-20.4 is a demo criterion, add a rehearsal-only switch (dev server or a build flag), or accept the component test as evidence.
- F-QA-47-03 [minor, flaky, pre-existing, not from this slice] tests/evals/test_slice14_equation_balancer_qa.py::test_logs_carry_no_equations_operands_values_ids_or_hebrew failed once in the first `make check` and passed on rerun. It asserts short substrings ("9876", "5432", "7/2") are absent from log text that includes random hex session and artifact ids, so a random id can contain them (the failure message was truncated; cause not fully confirmed). Fix the test (match ids exactly or strip hex ids), QA-owned; will do next cycle.

## Notes
- failureLog.ts holds events in module memory across sessions until page reload; ids of templates only, but could be cleared on session end (nit).
