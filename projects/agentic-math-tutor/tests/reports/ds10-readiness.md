# Demo readiness report: DS-10 status (D-G44-05, AC-14.5), cycle 51

Build: curriculum v0.9, ladder config 0.9, mock provider only. No real model call was made for this report. Not a release gate run (the full gate gets its own cycle). No code changed.

## DS-10 status (the one line AC-14.5 requires)

**DS-10: not verifiable on the mock provider.**

This build has only run on the mock provider. DS-10 is not reported as passed and must not be claimed as passed anywhere (PRD AC-14.5, OQ-23, R-14).

## What DS-10 and AC-14.5 require

- DS-10 (PRD section 13): a teacher types their own problem or reply in Hebrew and gets a sensible, live, unscripted tutoring response. It can be shown only with a real provider, so it depends on the OQ-01 cap.
- On the mock, the free try is limited to bank problems (AC-14.4) and DS-10 is reported as "not verifiable on the mock provider".
- AC-14.5: a readiness report states DS-10 as exactly one of "verified" (real provider, manual checklist item signed by the presenter) or "not verifiable on the mock provider". A mock-only build never reports DS-10 as passed.
- AC-14.1 treats DS-10 as a manual checklist item with this reporting rule.
- D-G44-05 (gate `release-gate-2026-12-05-fad1244.md`, blocking): "No demo readiness report stating the DS-10 status (AC-14.5)". This file is that report.

## Evidence that exists now (mock provider)

| Evidence | Source | Result |
| --- | --- | --- |
| Free-try matcher and planner: 33 spec rows, grade/track/demo-subset filter, string-table reply for unmatched or out-of-scope input, no echo, no computed value, no step or answer for typed text | `app/backend/tests/test_freetry.py`, `tests/evals/test_free_try_qa.py`, `app/frontend/tests/freeTry.test.tsx`, `tests/e2e/free_try_browser.mjs`; slice report `free-try-matcher-planner-slice.md` (PASS for D-G44-01) | Re-run this cycle: 109 passed (free-try QA, `test_freetry.py`, `test_aggregate.py`). Browser e2e and frontend tests are from the slice report, not re-run. |
| Live provider refused at startup | `test_live_provider_is_refused_and_free_try_is_still_scripted`; probe this cycle: `AMT_PROVIDER=live` gives `ConfigError: only AMT_PROVIDER=mock is implemented; a live provider needs the ADR-0010 gate (Q-TERMS)` | PASS |
| Scripted-mode indicator and AI disclosure (AC-20.2, AC-16.8) | frontend retry/state tests, string-table tests | PASS (a DOM test for 1280x720 visibility in a free-try session is still listed as a gap in TEST_PLAN AC-16.8) |
| Provider failure fallback (AC-14.2, AC-20.1) | `test_provider_failure_becomes_a_content_free_error_event`, frontend retry tests, mock reply under 1 s | PASS (gate run) |
| Artifact render-failure fallback (AC-20.4) | `ArtifactFallback.test.tsx` (5 templates x he/en), `test_quiz_wiring.py::test_render_failed_*`; `artifact-render-fallback-slice.md` | PASS at component level; the injector is dev-only, so not demonstrable in the built demo (D-QA-47-02) |
| Cohort aggregate lock and minimum group (AC-15.2, AC-15.3) | `test_aggregate.py`; `cohort-aggregate-privacy-gate.md` | PASS (re-run this cycle, in the 109) |
| Config locks and no egress path in the backend | gate G11 | PASS (gate run, not re-run) |

These show the mock free try is honest and bounded. They say nothing about the quality of a live Hebrew tutoring reply.

## What cannot be verified yet, and why

| Item | Blocked by |
| --- | --- |
| DS-10 itself: sensible live response to an unscripted Hebrew teacher input | Needs a real provider: ADR-0010 gate items 1.1 to 1.4 below |
| Hebrew terminology and tutoring quality of live replies against `glossary.yaml` | Live calls; also all 187 glossary terms are still unverified by a teacher (OQ-20) |
| Ladder rules (no full solution before rung 4, escalation, reinforcement question) under a real model | Live calls; the mock evals prove the engine, not the model's behavior |
| `freeTryLiveNotice` (external-service notice) shown and correct on the live path | Live path does not exist; string is marked "only after Q-TERMS" |
| No student identifiers in the request body; GenAI content capture off | Spend guard and provider client are not implemented (ADR-0010 follow-up 2); tests for these (follow-up 3) cannot be written against absent code |
| $22 spend stop | Guard not implemented; nothing to test yet |
| Retention terms T1 to T5 | Human only (Console retention check, Q-TERMS). The agent never marks them verified. T5 (minors) and OQ-06 legal review also stay with the human |

## Verdict for G2

AC-14.5 is now satisfied in form: this report exists and states "not verifiable on the mock provider". D-G44-05 is closed by this report once the orchestrator updates TEST_PLAN row AC-14.5 from GAP to P (QA made no edit to it this cycle, to keep the change to one file).

G2 parts closed (evidence in the slice reports above, since the fad1244 gate): D-G44-01 (AC-14.4, AC-06.4, AC-06.6, AC-06.1 free-try part), D-G44-03 (AC-15.2, AC-15.3), D-G44-04 (AC-20.4, component level), D-G44-05 (AC-14.5, this report), D-G44-02 (AC-07.1, AC-07.2 descoped to Next in PRD v0.10).

G2 parts that remain (none of them are DS-10):
- D-G44-06 [major] AC-23.4 answer checker: `3 < x` vs `x > 3` marked wrong, no correct-equivalent class. No closure evidence found.
- D-G44-07 [major] AC-06.3 (no tutor move to an easier or harder skill), AC-07.6 (`threshold_adjusted` only emitted by the P04 script), AC-07.7 (no test for `restart_after_return`).
- D-G44-08 [minor] AC-11.8: five grade 8 demo-subset skills have no persona script.
- AC-14.1: `deploy/RUNBOOK.md` now exists, but it has no DS-10 manual checklist line; add one that quotes the status line above.
- TEST_PLAN "Build exit traceability" totals (P 95, GAP 9, PART 7) are stale relative to the rows already changed; recount at the next gate.

The real-model half of G2 for DS-10 stays open and is not closable on the mock. Overall G2 is still FAIL until the remaining items above are closed or descoped; DS-10 itself does not block it, because AC-14.5 permits "not verifiable on the mock provider".

## Exact steps to close the rest

Human steps (agents cannot do these):
1. Check T1 to T5 in the Anthropic Console and the live privacy pages against ADR-0010 (retention within 30 days with exceptions, no training by default, ZDR availability, account and region, use by minors). Record "verified" with the date in ADR-0010; Status moves to Accepted by the human's answer (Q-TERMS). Legal review of minors (OQ-06) is separate.
2. Confirm the budget cap in writing: $30 total, $8 reserve, live calls stop at $22 cumulative (OQ-01, OQ-23 option (c)). Mock-only until steps 1 and 2 are both recorded.
3. Provide `ANTHROPIC_API_KEY` in the process environment only, and set `llm.allow_remote_content=true`. Re-check model id and prices at the time of the first call.

Developer steps (after step 1 and 2 are recorded):
4. Implement the live provider client behind the existing interface, the spend guard (blocks the call that would cross $22, persists only the running total in the experiment log), the startup gate that refuses live without items 1.1 to 1.3, and the "input goes to an external service" notice on the free try.
5. Add the experiment log `tests/reports/model-experiments.md` entry (date, model, settings, prompt and config version, scenarios, metrics, cost, conclusion).

QA steps (after step 4):
6. Write tests with a faked transport first (no spend): live refused without the gate flags, guard stops at $22, no identifier in the request body, content capture off, notice visible.
7. Run a small capped live batch (adult-typed or synthetic Hebrew inputs only, never student data): ladder conformance, glossary conformance of replies, privacy of logs. Log cost per run.
8. The presenter runs the DS-10 manual checklist item on the live provider and signs it. Only then does the next readiness report state "verified". Until then every readiness report keeps the line "not verifiable on the mock provider".

Non-DS-10 G2 closure (can proceed now, mock only): D-G44-06, D-G44-07, D-G44-08, the RUNBOOK DS-10 line, and a TEST_PLAN recount.
