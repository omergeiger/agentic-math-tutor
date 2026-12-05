# Release gate - demo build, curriculum v0.9, mock provider - 2026-12-05
Result: PASS
Blocking failures: none

Scope: the demo build on the mock provider (curriculum v0.9 pinned). No real model call was made; every non-mock provider is refused at startup (G11). Everything below comes from this run: `make check`, nine e2e scripts, config-lock probes, log scans, `make demo` smoke. Nothing is carried over from earlier gates. The working tree was clean before and after the run (no app-written files).

| # | Result | Notes / evidence |
| --- | --- | --- |
| G1 | waived (human, 2026-12-05), CI deferred | Local half run anyway and PASS: `make check` exit 0 (6m36s): ruff, ruff-format, prettier, eslint, mypy (39 files, no issues), tsc, backend pytest 877 passed at 97% coverage, vitest 593 passed (22 files), QA suites 767 passed (evals, terminology, privacy), pre-commit hooks all passed (secrets, large files, merge conflicts, whitespace, ruff, prettier, eslint, ADR index). |
| G2 | PASS | `tests/TEST_PLAN.md` "Build exit traceability" covers all 126 ACs. Open rows after this run: AC-07.1, AC-07.2 are Phase Next since PRD v0.10 ("not a Build or release-gate item"), so out of G2. AC-14.5 and AC-06.3 are classified below as non-blocking. AC-14.1 row still says "RUNBOOK does not exist": stale (RUNBOOK exists, G13). AC-01.4, AC-09.1 to 09.5, AC-20.3 are NA (real provider / voice Next). TEST_PLAN header totals are stale (P 98 etc. versus the row statuses); QA housekeeping, not a product defect. |
| G3 | PASS | `tests/evals` in the 767-test QA run: 9 personas x he/en; no final answer before rung 4 or before the D4 worked-example switch; rung 4 only with entry conditions; first help request never rung 4; escalation on each signal with trigger signals logged; check question after rungs 2 and 4 and after a solved problem (D9, wrong first check answer 3 to 1 once); stepping-stone choice and reason logged; D4 events `mode_switch`, `worked_example_shown`, `followup_result`, `mode_return` in order. Caveat (known): the mock never reads student text, so persona replays prove script conformance; typed-answer logic is proven by signal-engine tests on synthetic input. |
| G4 | PASS (caveat) | Track and grade observable across personas (basic P02/P06/P08 scaffolds, advanced P04 preference path; `test_tracks_are_observable_across_personas`). Caveat carried: P01 (standard) and P06 (basic) are on different skills, so DS-5 same-topic comparison is not shown. |
| G5 | PASS | `test_no_curriculum_hardcoded_in_backend_or_frontend_code` plus my grep: no skill-id pattern in `app/backend/src` or `app/frontend/src`. Curriculum read from `curriculum/v0.9/`. |
| G6 | PASS (blocking part) | `tests/terminology` green inside the QA run (0 unresolved `{term:id}` placeholders). Limit: glossary defines no `forbidden_variants`, so that check is vacuous. 187 of 187 terms unverified (informational). |
| G7 | PASS | R-1 DOM fixtures and Chromium geometry inside vitest and `test:geometry`; browser runs in he and en at 1280x720, 1920x1080, 360x640: slice 1 36/36; slices 10 to 15 FAILS 0 (formulas LTR, canvases not mirrored, geometry vertices identical in he and en); teacher view (slice 11) no stray English in the Hebrew panel. Teacher view at 360 px is D-G44-09 (non-blocking). |
| G8 | PASS | Five templates, he and en: quick quiz (browser 52, api 48), number line (108), function grapher (784), equation balancer (244), geometry (394). All FAILS 0. |
| G9 | PASS | Slice 11 browser script 147 PASS, 0 FAIL: P05, P07, P08 in he and en, summary, misconceptions, teaching path with escalation and de-escalation, stepping stone, check, worked-example rows; 410 after end session. Backend teacher-view tests green in the 877. |
| G10 | PASS | See privacy table. |
| G11 | PASS | Live probes: `AMT_PROVIDER=live` and `anthropic` refused ("a live provider needs the ADR-0010 gate"), `AMT_LOG_CONTENT=1`, `AMT_PERSISTENCE=sqlite`, `AMT_HOST=0.0.0.0`, `WEB_CONCURRENCY=2` all refused with content-free messages. No `ANTHROPIC`/`OPENAI` variable in the environment; `.env.example` has `ANTHROPIC_API_KEY=` empty; regex secret grep over the project (key shapes, private-key headers) found nothing; no tracked `.env`; detect-secrets hook passed. `make demo` ran with no secrets: root 200 and `POST /api/sessions` ok on 127.0.0.1:8000 only. |
| G12 | PASS | Voice is Next (ADR-0006 Amendment 1), control absent (slice 1 e2e), no audio files in the tree. |
| G13 | PASS (smoke) | `deploy/RUNBOOK.md` exists. Smoke this run: `make demo` (SPA build, then Uvicorn on 127.0.0.1:8000), root 200, session created. Not a from-scratch `make setup` on a clean laptop (offline/Wi-Fi-off step and fresh `make setup` not re-executed in the time box); required before Deploy completes, so repeat the full from-scratch pass then. |
| G14 | PASS (partial DS mapping, not blocking) | DS-1 to DS-9, DS-11 to DS-15 each map to a persona script and e2e as in the prior gate; no change in mapping this run. DS-10 is "not verifiable on the mock provider" and stated in RUNBOOK (see AC-14.5). DS-5 same-topic caveat as G4. |

## Privacy checklist (G10, `minors-privacy`)

| Check | Result | Evidence this run |
| --- | --- | --- |
| No identity or content in logs | PASS | Server logs of four launchers (606 lines, e2e runs in he and en incl. typed text): 0 Hebrew characters, only `127.0.0.1` (startup bind line). Line shapes: `session_created grade= lang= scripted_persona= track=`, `turn lang= n=`, `session_ended`, `artifact_answer result=`. No session ids. Console-clean checks in slices 10, 12, 13, 14. |
| Content capture off, not enableable | PASS | `AMT_LOG_CONTENT=1` refused (G11); privacy suite green in QA run. |
| No persistence | PASS | `AMT_PERSISTENCE` locked off; slice 1 and 11 e2e: no storage or URL holds a session id, 410 after end; `git status` clean after the run. |
| No audio | PASS | No audio-extension file in the tree; no microphone code. |
| No third parties | PASS | Slice 1 e2e: no external request; no CDN or analytics in the built SPA. |
| Events coded only | PASS | Allow-list tests across 9 personas; 422 bodies never echo input. |
| Synthetic data only | PASS | Persona labels and sentinel strings only. |
| Traces and metrics | N/A | None emitted (D-G44-10); privacy holds vacuously. |

## Unverified glossary terms
187 of 187 terms in `curriculum/v0.9/glossary.yaml` are `verified: false`. A pass proves consistency with the glossary only; DS-2 depends on teacher verification (Q-TERMS). Full list: the glossary file.

## Defects
Known and queued items, classified per this skill (blocking = fails a blocking gate item). None is blocking.

- AC-14.5 readiness statement [major, non-blocking] - Must/MVP. No automated test and no standalone "readiness report", so TEST_PLAN still reads GAP. Evidence for a documented manual check: RUNBOOK checklist line "DS-10 ... not verifiable on the mock provider ... never describe DS-10 as passed (AC-14.5)". That satisfies G2 ("test or documented manual check") only on a lenient reading of "readiness report". Needs a PM/orchestrator ruling that the RUNBOOK line is the report, or a small readiness-report generator. Recommend the ruling before Deploy.
- AC-06.3 mastery-driven skill moves [major, non-blocking] - PART: mastery computed and shown in the teacher view; tutor does not move to an easier/harder skill. The AC text says it "cannot be tested beyond the P03 prerequisite path" until D-2; that path has a passing test, so G2 is met. Track for Next or descope by PM.
- D-G44-10 OpenTelemetry not implemented [major, non-blocking] - privacy safe (nothing emitted). Needs human/orchestrator ruling on the 2026-12-01 directive. Repro: no `opentelemetry-sdk` in `app/backend/pyproject.toml`; a DeprecationWarning from FastAPI telemetry appears in every test run (2 warnings in each pytest summary).
- D-G44-11 `make e2e` missing [major process, non-blocking] - the nine e2e scripts are outside `make check`. I ran them by hand with the TEST_PLAN recipe (needs 4 launcher ports and a built SPA). Note: `timeout` is not available on macOS, so a launcher script must not depend on it.
- D-G44-09 teacher view at 360 px [minor] - panel 468 px wide, clipped and composer visible through it. Mobile is "if near-free"; required widths pass.
- P02 number-line mismatch [minor] - P02 `demo_role` promises a number line, the script attaches none.
- `problem_started` lacks `role` [minor] - teacher view reads role from `problem_closed`; no wrong output seen.
- D-G44-03-B [minor] - nothing wires `aggregate_min_group_size` and `cohort_learning` to the accumulator (unused in the MVP; startup refusal tested).
- W2 thumbs / AC-07.1, AC-07.2 [none for the gate] - descoped to Next in PRD v0.10; not a Build or release-gate item.
- F-1 [minor] - free-try lobby input placeholder reads "write the answer" with no problem open (source: `free-try-matcher-planner-slice.md`). Free try itself passes: browser script 32 PASS, 0 FAIL.
- F-2 [minor] - `test_freetry.py` and `freeTry.test.tsx` headers cite spec v0.1, spec is v0.2.
- QA housekeeping [minor] - TEST_PLAN totals and the AC-14.1 row are stale; some QA suites still read v0.7 data (results valid, versions differ only additively).

## Recommendation
Advance (Build to QA, and toward Deploy). Before Deploy completes: (1) get a ruling that the RUNBOOK DS-10 line satisfies AC-14.5, or build the readiness statement; (2) repeat G13 from scratch on a clean checkout including the Wi-Fi-off step; (3) decide on the OpenTelemetry directive (D-G44-10); (4) human teacher verification of glossary terms (Q-TERMS) before any claim for DS-2. CI (G1) remains waived and unevidenced until installed.
