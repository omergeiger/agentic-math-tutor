# Architecture recheck: W-B1, PRD v0.8, ADR-0009, ADR-0010

Date: 2026-12-02 (cycle 16) · Reviewer: qa-engineer · Skills applied: minors-privacy, hebrew-math-rtl
Inputs: `docs/ui/wireframes.md` v0.3 (721 lines), `docs/PRD.md` v0.8, `docs/adr/0009-engineering-toolset.md`, `docs/adr/0010-llm-provider-data-handling.md`, `docs/artifacts/quick-quiz.md`, `curriculum/v0.4/problems/FORMAT.md`. Not a release gate run. No other docs edited.

## Verdict

Blocking gaps remaining: **0**. W-B1 is CLOSED. No other blocking finding was open from `cycle14-review.md` (its only blocking item was W-B1). The Architecture exit is not blocked by QA; the items below are non-blocking and are owned by Build-phase testing or doc tidy-ups.

## 1. W-B1 (AC-22.5) - CLOSED

AC-22.5 needs a learning-designer review note with status and date before `APPROVE: Architecture`.

| Check | Result | Evidence |
| --- | --- | --- |
| Review note present with reviewer, status, date | Pass | wireframes.md line 650 ("Review note (AC-22.5)"): reviewer learning-designer, status "accepted with changes", date 2026-12-02; full review at line 654 (cycle 14, skills and directives listed) |
| Findings resolved or listed | Pass | "Resolution of review comments" (line 704) maps F-1 to F-10, C-1 to C-11, D |
| Status table agrees | Pass | "Review" row says Landed 2026-12-02 |
| AC-22.1 | Pass | UI-1 to UI-8 all mapped; key states W2/W6, W5, W7, W9 |
| AC-22.2 (script) | Pass | 70 AC, 17 US, 8 UI, 3 OQ IDs cited, 0 missing from PRD v0.8; W1 to W16 each cite at least one US and one AC |
| AC-22.3 | Pass | W2 (he) and W3 (en); other screens Hebrew |
| AC-22.4 | Pass | per-wireframe legends |
| W-1 (voice control position) | Closed | control at end of input row after send in W2, W3, W5 (line 23, resolution table) |
| minors-privacy | Pass | no session ID, clock time, student text or real names; W8c shows nothing of an ended session |
| hebrew-math-rtl | Pass | formulas as isolated LTR units, canvases not mirrored, catalog IDs in LTR isolate; teacher-view labels are string-table entries marked `verified: false` |

Residual (non-blocking, owner architect unless noted):
- **W-8** Status table row W8 still reads "awaiting learning-designer review" while the review note's scope lists W7 and W8; the resolution table says "W8 not reread this cycle". Location: wireframes.md line 31 and line 721. Fix: the learning-designer reads W8 (3 short frames, no ladder content) and the row is set to "Done v0.3, reviewed", or the note states W8 is out of its scope.
- **W-9** Stale paths: `curriculum/v0.3/` at wireframes.md lines 9, 16, 538 (and `docs/artifacts/README.md` once); PRD v0.8 moved to v0.4. Fix: replace with `curriculum/v0.4/`. A path-existence test would still pass (v0.3 stays as history), but the glossary check must use v0.4.
- **W-10** Header line 3 still carries "Owner: architect" with version note text for cycle 15; the Architecture exit checklist in `architecture.md` line 175 still says "QA recheck of W-B1 pending". Fix: update to "closed, `tests/reports/architecture-recheck-wb1.md`".
- Carried, still open and non-blocking: W-2 test hooks (`data-region`, `data-testid`) for the developer, W-3, W-6 (D-10 numbers), W-7 (spoken-math normalization rule and 5 fixtures; only needed if voice is built).

## 2. PRD v0.8 testability

Verdict: testable, no blocking gaps. Header says QA spot-check of AC-09.1 and AC-03.2 rewordings is pending (P-3 from cycle 14).
- Checked this cycle: AC-11.9 (`curriculum/v0.4/ladder-config.yaml`, version "0.4"), AC-09.3, AC-19.2 (artifact interaction row now included, closes P-2), AC-10.5 (artifact row shows template display name and result only), AC-22.1 to 22.5. All have a concrete observable.
- Not re-read: AC-09.1, AC-03.2. Fix: QA reads both next cycle (QA action, not a PM gap).
- **P-4** [non-blocking] PRD header line 5 still lists the older ADR range and was flagged as stale in cycle 14 (P-1); confirm it now names ADR-0001 to 0010 and `docs/ui/wireframes.md` as existing. Owner PM.
- **P-5** [non-blocking] No AC covers answer-option shuffling (see section 5). Add to AC-08.5 and AC-23.5, or a new AC-08.6. Owner PM.
- **P-6** [non-blocking] ADR-0009 and ADR-0010 are cited by OQ-26 to OQ-29 and OQ-01; no AC states the live-call gate or the spend guard (they exist only as ADR follow-ups). Fix: PM adds one AC under US-14 or NFR-6: "live provider refuses to start unless ADR-0010 gate flags are set; guard stops at the configured cumulative cap". Without an AC, the QA test is traceable only to an ADR (Proposed).

## 3. ADR-0009 (toolset) testability and privacy

Verdict: acceptable, 0 blocking.
Testable as written: allow-list span processor test (no attribute outside the allow-list, no string equal to any message text), log scan after a persona session, content capture env var set in code and in `.env.example`, no file written by the app, secret scan in CI, `make check` equals CI.
Findings (non-blocking, Build):
- **T-1** (ADR-0009 decision 9) Structured log fields include "IDs". Session ID is stated as not exported in spans (decision 6) but not stated for logs. minors-privacy rule 1 and ADR-0003 allow an in-memory random ID, but a log line carrying it ties lines into a per-student trail. Fix: state "session ID is not logged; use per-request correlation ID that does not persist across a session", or accept it and add a test that log lines contain no session ID after the session ends. QA will test for the stated rule.
- **T-2** (decision 4) Playwright artifacts (screenshots, traces, videos) are written to disk. Safe because CI uses synthetic personas on the mock, but the rule is not stated. Fix: one line: "e2e runs never use the live provider and trace/video upload is off". QA test: `AMT_PROVIDER=live` refused when the e2e env flag is set.
- **T-3** (decision 6) `otlp` exporter to localhost: add a socket-guard test that no non-loopback connection is opened in the demo build (same technique as AC-09.3(c)).
- **T-4** (decision 5) `promptfoo` "with telemetry and sharing turned off" has no check. Fix: only adopt with a CI test that its config disables them, or drop it.
- **T-5** (decision 4) Coverage floors (85 percent on `engine/`, `events/`, `privacy/`, `curriculum/`, 70 percent overall) are proposals for QA. QA accepts them for the first Build slice and will record them in `TEST_PLAN.md`.
- **T-6** (decision 8) The hosted error tracker is pending human; if adopted the scrubber test is required. Not applicable to the demo build.

## 4. ADR-0010 (LLM data handling) testability and privacy

Verdict: acceptable as a gate, 0 blocking. The retention statement is truthful (up to 30 days, exceptions listed) and does not claim "no retention", which is correct under minors-privacy. The real call stays blocked until the human verifies T1 to T5 (QA never marks it verified).
Testable: live refuses to start without the gate flags; guard stops at $22 cumulative with a stubbed usage field; no identifier (session ID, persona name, IP, `user` or metadata field) in the captured request body; GenAI content capture off; no audio ever sent; thumbs not forwarded.
Findings (non-blocking, Build):
- **L-1** (decision 1.2) "with a safety margin" is unspecified, so the stop point cannot be asserted exactly. Fix: a named config key (for example `llm.budget.safety_margin_pct`) with a default, and the test asserts the call that would exceed `22 - margin` is blocked.
- **L-2** (decision 3) Free-try text is typed by an adult but could contain a name or other PII (the teacher might type a student's name). Decision 3 sends it unmodified. Fix: the visible notice states "do not type real student names or details" and a unit test asserts the notice shows before the first live send. Pre-send scrubbing is optional.
- **L-3** (decisions 1.3, 5) Test fixture needed: an HTTP stub that records the outgoing request body and headers, so the "no identifiers" test does not call the real API. Developer provides the injection point in the provider interface (ADR-0002).
- **L-4** The ADR's own text (and ADR-0002 line 50, ADR-0008 line 46) still says "no-retention and no-training terms recorded". ADR-0010 explicitly reinterprets this; to avoid a reader taking the old wording as a promise, add a one-line correction in ADR-0002 and ADR-0008. Owner architect. (QA greps the repo for "no retention" claims about the live path at gate time.)
- **L-5** Experiment log `tests/reports/model-experiments.md` does not exist yet. It is created when the first approved real run happens. QA checks it contains no raw student-like text and no key at gate time.

## 5. Follow-up: seeded-shuffle assertion (N-5)

Source: N-5 in `prd-v0.6-cycle12-review.md`, `curriculum/v0.4/problems/FORMAT.md` line 39 ("renderer must shuffle with a seeded RNG; QA asserts the correct option's displayed position is not fixed across items and across seeds"), `curriculum/CHANGELOG.md` line 12.

Status: data side done (correct choice is rotated at list index 0, 1, 2; check script fails on skew). Renderer side is NOT yet specified consistently:
- **S-1** [major for Build, non-blocking for Architecture] `docs/artifacts/quick-quiz.md` contradicts FORMAT.md: the manifest has `"shuffle": {"default": false}` and line 50 says "Order follows the item unless `shuffle` is true". FORMAT.md says the renderer must shuffle. Fix (architect): make shuffle always on for student-acting `multiple_choice`, with the seed supplied by the session (config key, default random, fixed in tests and in the scripted demo), and remove or reinterpret the `shuffle` flag.
- **S-2** Test 6 in quick-quiz.md is garbled ("two renders with the same seed removed"). Replace with the assertion below.
- **S-3** `option_id` is "a per-artifact random token". Random tokens are not reproducible, so a test can only assert on displayed position. Fix: say the token comes from the seeded RNG too (or that tests assert on position and the token-to-choice map only).
- **S-4** No AC exists (P-5 above). Owner PM.

Assertion QA will implement once S-1 to S-3 land (pytest on the quick-quiz render function, seed as input):
1. Determinism: the same item and seed give the same displayed order (twice).
2. Variation: for each of the 17+ multiple-choice items in v0.4, over seeds 0..99 the correct option appears at every displayed index 0 to n-1 at least once (no fixed position), and in no more than 60 percent of seeds at any single index (3 options: loose bound, set after first run).
3. Not authored order only: for a fixed seed set, the displayed index of the correct option is not equal to its authored index for all items (proves shuffle is applied, not passthrough).
4. Across items at one fixed seed: the correct option's displayed index takes at least 2 distinct values over the bank.
5. Mapping intact: the option marked correct server-side after shuffle equals the authored correct choice; each distractor keeps its `mc_id` (AC-08.5, AC-23.5).
6. Payload check: the SSE `artifact` part and DOM contain no `correct`, `mc_id`, `why` or answer-key field (existing test 2).
7. Hebrew fixtures: shuffled options with a negative number and a fraction keep the formula intact (hebrew-math-rtl rules 2 and 5).
8. Scripted demo and persona evals use a fixed seed so replays are identical; a persona transcript is compared by the quiz outcome (option content), not by position.

## 6. Defect and finding summary

| ID | Severity | Location | Fix |
| --- | --- | --- | --- |
| W-B1 | closed | wireframes.md line 650 and 654 | review note present, accepted with changes, 2026-12-02 |
| W-8 | minor | wireframes.md lines 31, 721 | learning-designer reads W8 or note states it is out of scope |
| W-9 | minor | wireframes.md lines 9, 16, 538; artifacts/README.md | `curriculum/v0.4/` |
| W-10 | minor | wireframes.md header; architecture.md line 175 | mark W-B1 closed |
| P-4 | minor | PRD.md header line 5 | confirm ADR range and wireframes existence |
| P-5 | minor | PRD AC-08.5, AC-23.5 | add the shuffle AC |
| P-6 | minor | PRD US-14 or NFR-6 | add live-call gate and spend-guard AC |
| T-1 | minor | ADR-0009 decision 9 | state whether session ID may be in logs |
| T-2, T-3, T-4 | minor | ADR-0009 decisions 4, 6, 5 | one-line statements plus tests |
| L-1 | minor | ADR-0010 decision 1.2 | named safety-margin config key |
| L-2 | minor | ADR-0010 decision 3 | no-real-names notice, tested |
| L-3 | minor | ADR-0010 / ADR-0002 | request-capturing stub in the provider interface |
| L-4 | minor | ADR-0002 line 50, ADR-0008 line 46 | correct "no-retention" wording |
| S-1 | major (Build) | quick-quiz.md manifest and line 50 | always shuffle, seeded; resolve FORMAT.md conflict |
| S-2, S-3, S-4 | minor | quick-quiz.md test 6, `option_id`; PRD | fix test text, seed the token, add AC |

Blocking: none. Next QA actions: create `tests/TEST_PLAN.md` entries for A-3, A-5, A-6, W-3, W-6, F-4 fake-clock cases, N-9, and the shuffle assertion above; read AC-09.1 and AC-03.2.
