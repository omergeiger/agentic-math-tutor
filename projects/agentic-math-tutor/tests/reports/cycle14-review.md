# Cycle 14 QA review

Date: 2026-12-02 · Reviewer: qa-engineer · Skills applied: minors-privacy, hebrew-math-rtl, artifact-template-spec
Scope: (1) PRD v0.7 against N-2, N-3, N-4 of `tests/reports/prd-v0.6-cycle12-review.md`; (2) `docs/adr/0007-artifact-template-library.md` and `docs/ui/wireframes.md` (v0.1, being edited concurrently by architect and learning-designer; this review is of the file state at review time, 457 lines, review note still "pending").
Not a release gate run.

## 1. PRD v0.7 re-verification

| Finding | Verdict | Evidence |
| --- | --- | --- |
| N-2 stale ladder-config path | CLOSED | AC-11.9 (line 174) now reads `curriculum/vX.Y/ladder-config.yaml`, expects "0.3" and `bound_curriculum_version` equal to the loaded curriculum. `curriculum/v0.3/ladder-config.yaml` has `ladder_config_version: "0.3"` and `bound_curriculum_version: "0.3"` (lines 8-9). No remaining reference to the unversioned file except the history rows (v0.3 row, kept as written, and the v0.7 note that calls it legacy). Test as written now loads the right file. |
| N-3 OQ numbering | CLOSED | OQ-21 (Web Speech as product option) and OQ-22 (default if no recorders) are now PRD rows (lines 563-564), matching ADR-0006 (which cites OQ-21) and architecture.md. DS-10 is OQ-23 and reload and k=10 is OQ-24. The v0.7 change-log row gives the old-to-new mapping; row 0.6 still says OQ-21 and OQ-22 by design ("kept as written for history"). Acceptable. |
| N-4 AC-09.3 third-party retention | CLOSED | AC-09.3 (line 144) now has (a) disk snapshots including the OS temp and user cache dirs (this also fixes N-11 on 6(a)), (b) no audio bytes or transcript text in logs and events, (c) loopback-only socket guard for the local provider, and for Web Speech replaces (c) and marks third-party retention as documentary only, never a test. It does not answer OQ-03, OQ-15 or OQ-21. Testable. |

Residual, non-blocking (PRD, to the PM):
- P-1 The PRD header (line 5) is stale: it says `docs/ui/wireframes.md` "does not exist yet" and lists ADRs 0001 to 0004 only. Both now exist (ADRs 0001 to 0007, wireframes v0.1).
- P-2 AC-19.2 lists five row types and omits "artifact interaction" (raised by both ADR-0007 section 5 and the wireframe open items). Add the row type or state artifact events are not shown in the demo. Needed before the AC-19.2 test is written.
- P-3 The v0.7 header says reworded ACs are "pending a QA spot-check": the three above are spot-checked and pass. AC-09.1 and AC-03.2 rewordings were not re-read in this cycle.

## 2. ADR-0007 (artifact library), testability and traceability

Verdict: ACCEPTABLE for Architecture exit. No blocking defects. Traceability to AC-08.1 to 08.5, 16.2, 17.3, 20.4, 21.3, 13.6 is present. Counts in the section 2 table (27 + 11 + 9 + 10 + 3 = 60) match the template usage in `curriculum/v0.3/problems/` exactly (I counted `template:` entries). Glossary ids used as i18n keys exist (`number-line` = ציר המספרים; inequality = אי-שוויון).

Non-blocking findings:
- A-1 The five spec files in `docs/artifacts/` do not exist yet (ADR follow-up 1). AC-08.3 and the per-template tests cannot be written against a spec. Blocks the start of Build for any template, not the Architecture exit.
- A-2 Event vocabulary mismatch: the manifest example lists `events: [opened, answer_submitted, step_completed, reset]`, while the `artifact_event` allow-list says `kind: interaction, answer_submitted, step_completed, reset`. `opened` versus `interaction` and `artifact_shown` need one list, otherwise the allow-list schema test (AC-04.5) cannot be fixed.
- A-3 AC-08.2 says the tutor responds on the next turn; ADR section 5 says each event resets `long_pause` and a wrong submit counts toward `wrong_streak`. Good, but the test needs the config key for "committed interaction" and an injected-event persona scenario (P02 number line). I will add it to the TEST_PLAN.
- A-4 Fallback text for `source: inline` (free try, live provider) is "generated from the problem's statement", but there is no problem item in free try. AC-20.4 behavior is undefined there. Ask the architect.
- A-5 The leak guard scans params for answer values before rung 4. This is a testable rule, but also test the reverse: for student-acting modes the client payload (SSE `artifact` part and DOM) must not contain `solution` fields. Test: serialize the SSE part and assert no answer-key value. Add to the template tests.
- A-6 Privacy: `POST .../artifact-events` carries `answer` and `option_id`. This is only safe if request bodies are never logged (same rule as ADR-0006). Add a test: run a session with a sentinel answer value and scan logs, events, the teacher view model and storage for it. This is a conditional privacy gate item for Build.
- A-7 "Mobile width" appears as a requirement (section 7 and the spec skill rule 5) but W12 is pending and there is no AC with a number. Treat as advisory until a width is named.
- A-8 Number-line and grapher negative signs: SVG `<text>` is allowed for digits and Latin letters. State whether the minus uses U+2212 or ASCII hyphen, because the rendering fixtures and the AC-03.2 geometry assertions depend on it.
- A-9 Time estimates ("1 to 3 days per template") are not testable and not a defect. No finding.

## 3. Wireframes v0.1 (state at review time)

Scripted check (`AC-22.2` style): every `AC-nn.n` and `US-nn` cited in the file exists in PRD v0.7 (0 missing). Each of W1 to W11 cites at least one US ID and one AC ID. AC-22.1 coverage claim (UI-1 to UI-8 and the five key states) is true on inspection. AC-22.3 holds: W2 (he) and W3 (en), other screens Hebrew. Hebrew terms used (ציר המספרים, אי-שוויון, פונקציה לינארית, מערכת צירים, נקודה) are in `curriculum/v0.3/glossary.yaml`. Persona labels are synthetic. W7 shows the catalog ID only in an LTR `<bdi>` isolate, which is correct under hebrew-math-rtl. W8c shows nothing of an ended session, correct for minors-privacy.

Blocking for the Architecture exit (known, in progress, not a defect of the content):
- W-B1 AC-22.5: the learning-designer review note is "pending", with no status or date. AC-22.5 and `APPROVE: Architecture` cannot be declared ready until it is filled. W7 and W8 are marked "awaiting review". Since the file is being edited right now, recheck at the end of the cycle.

Non-blocking:
- W-1 Voice control position contradicts itself. W5 legend says the control sits "at the start of the input row in the page direction (left side in Hebrew RTL as in W2)". In RTL the start is the right. W2's drawing puts the mic at the right end next to send, W5 state 1 draws it at the left, and W3 (LTR) puts it at the left. Pick one rule so the DOM-order test (AC-17.3) can assert it.
- W-2 No test hooks. Regions are named A to I, S, M, P only in ASCII. For AC-19.1 ("headings visible at 1280x720") and AC-22.4 the developer should expose stable region attributes (for example `data-region="summary|misconceptions|path"`, `data-testid="scripted-badge"`). Request it in the Build notes. Not a wireframe defect.
- W-3 Vertical budget at 1280x720: 56 + 40 + message list 440 to 500 + 120 (W11). The artifact drawing area proposal is about 300 px plus caption and controls, so the message list shows little other content while an artifact is open. AC-21.3 only requires no clipping, so this passes, but the QA fit test should include "artifact plus last tutor message visible" as an advisory check.
- W-4 W7 and W8 omit the artifact interaction row in the AC-19.2 list (see P-2). The wireframe labels it "proposal", which is the correct treatment.
- W-5 W15 (worked-example indicator) and W13 (teacher view in English) are pending. AC-19.4 (toggle) has no English teacher frame yet, so its rendering test has no reference layout.
- W-6 D-10 numbers (18 px body, 16 px teacher view, 4.5:1, 40 px targets) remain proposals. QA will fix them after the rendering spike (carried over from N-10). Until then AC-21.2 has no pass line.
- W-7 W5 state 3 Hebrew sample "x גדול מ-מינוס 3": a hyphen joins a Hebrew prefix and a Hebrew word here, which is fine, but the spoken-math normalization (to `x > -3`) is an ASR post-processing rule that is not specified anywhere. Needs a rule and 5 fixtures before voice tests.

## 4. Summary of follow-ups

| To | Items |
| --- | --- |
| PM | P-1, P-2 |
| Architect | A-1, A-2, A-4, A-8, W-1, W-2 (note for Build), W-7 |
| Learning-designer | W-B1 (review note), the AC-19.2 row-type decision with the PM |
| Developer (Build) | A-5, A-6, W-2 |
| QA (next cycle) | Add A-3, A-5, A-6, W-3 and the W-6 numbers to `tests/TEST_PLAN.md`; N-9 unit tests from the previous review |

## 5. Verdicts

- PRD v0.7 N-2, N-3, N-4: all CLOSED. No blocking gaps.
- ADR-0007: acceptable, 0 blocking, 8 non-blocking.
- Wireframes v0.1: acceptable content, 1 blocking item for the Architecture exit (W-B1 review note pending), 7 non-blocking. Recheck after the concurrent edits land.
