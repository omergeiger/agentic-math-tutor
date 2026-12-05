# O13 demo autofill - QA report (2026-12-05)

Verdict: PASS (no blocking defects; 2 non-blocking notes). Mock provider, synthetic personas only.

## Commands
- `make check`: PASS ("check: OK"). 767 QA-suite tests (evals, terminology, privacy) pass; pre-commit hooks all pass. Run before adding the new test file.
- `make e2e`: PASS, 0 of 10 scripts failed. `o13_autofill_browser` reports "failed: 0".
- New `tests/privacy/test_o13_autofill_privacy.py`: 3 passed (EN and HE walk of P05, real-provider guard). ruff clean.

## Criteria
| # | Criterion | Result | Evidence |
|---|-----------|--------|----------|
| a | Composer read-only and pre-filled via GET next-reply?lang= in scripted mock persona sessions; empty and disabled after last turn; never in free practice or a real provider | PASS | test_demo_autofill.py (walk to script end, 9 replies, read is idempotent, free practice 404, AMT_DEMO_AUTOFILL off 404, unknown sid 410); e2e script-end checks; new test forces `is_scripted=False` and gets 404 |
| b | Hebrew word answers from demo_reply (verified:false) | PASS | test_word_answers_have_hebrew_values; math-only answers unchanged in HE; P14 turn 5 uses glossary term (sss) |
| c | Artifact inputs locked in persona sessions; quiz pre-selected and locked; free practice interactive | PASS | e2e: artifact-locked count > 0, P08 quiz turns 2 and 3 pre-selected, Send waits for Check; free practice box editable, no locked artifacts, send enabled (EN, HE) |
| d | Cue with misconception tooltip, presenter-only (not in transcript, tutor input, telemetry, logs) | PASS | e2e: transcript lacks cue and misconception names, turn POST bodies only `lang,text`, no cue text in any request or URL; backend: events/telemetry unchanged by next-reply; new privacy test: neither reply text nor cue text nor session id in logs, stdout/stderr, telemetry, or coded events (EN and HE) |
| e | e2e walks P01, P05, P08 in EN and HE by send/submit only | PASS | o13_autofill_browser: 6 walks, typing in the read-only box changes nothing, cue pattern per turn matches personas.yaml |

## Skill checks
- minors-privacy: next-reply is `Cache-Control: no-store`, no text in URL, no event, no telemetry, no log; student text enters the transcript only via the ordinary turn POST. No file writes. Synthetic personas only.
- hebrew-math-rtl: cue label "טעות מכוונת" present in he.json; word answers Hebrew; math strings (x > -3, x >= 4, AB) unchanged and LTR. Hebrew spot-check done on data and e2e, no visual screenshot review this pass.

## Defects
- none blocking.
- D-O13-1 [non-blocking] demo_reply Hebrew strings are verified:false (by design); they need teacher/learning-designer sign-off before any claim of terminology approval. Gender differs by persona (P07 feminine, P08 masculine), which matches the persona definitions.
- D-O13-2 [non-blocking] Autofill is enabled by default (AMT_DEMO_AUTOFILL=1) and gated only by the scripted provider; safe today because check_locks allows mock only, but if a live provider is later enabled the `is_scripted` guard is the single protection (now covered by a test).

## Files changed
- projects/agentic-math-tutor/tests/privacy/test_o13_autofill_privacy.py (new)
- projects/agentic-math-tutor/tests/reports/o13-autofill-qa.md (new)
