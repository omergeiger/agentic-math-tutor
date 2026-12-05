## Last Updated
2026-12-05T12:20:50Z

## Current Phase
Deploy

## What We Did This Cycle
- Developer implemented Q-OTEL (a): local OpenTelemetry tracing and metrics (`app/backend/src/amt/telemetry/`) for tutor turns, model calls, ladder transitions and errors. Exporter is `none` (default), `console` or `file` (gitignored `app/backend/.otel/`); network exporters are refused at startup.
- Privacy: attribute allow-list enforced at span and metric level, exception messages never recorded, GenAI content capture forced off, session ID exported only as a per-process salted pseudonym. 11 new tests (`test_telemetry.py`) incl. a marker-string test that no message text reaches exported files.
- Resolved D-G44-10: `opentelemetry-api` and `opentelemetry-sdk` pinned to 1.46.0 (matches FastAPI 0.164.0's API). `make check` passed (767 tests); docs edits (OBSERVABILITY_SETUP.md, .env.example, ADR-0009) came after that run.
- QA not run this cycle (D13). Q-AC145 stays as recommended, no objection received.
- Acknowledged directives: D1-D13, O11, O12

## Key Decisions
- Q-OTEL option (a) implemented on the standing recommendation, local only, default off so the demo and mock tests are unaffected.
- Session pseudonym is exported (per-process salt, not linkable across runs); ADR-0009 and the setup doc updated to say so instead of "never exported".
- Q-AC145: treated as accepted (RUNBOOK checklist line is the manual check) unless the human overrides.

## Next Action
qa-engineer verifies the telemetry slice: run `make check`, confirm allow-list and content-capture-off tests, run `make e2e`, and check the privacy rules (no content, no PII in `.otel/` output) with the file exporter on. Then, if no blockers and the human has answered Q-RUNBOOK ("runbook accepted"), write `## Loop Signal: done`.

## Team State
Slices 1-15, queued fixes and the telemetry slice built; release gate PASS (demo build v0.9) predates telemetry, so the telemetry QA pass is pending. Runbook verified except [HUMAN STEP] items. CI authored in `deploy/ci/`, not installed. Non-blocking defects: AC-14.5 (accepted as manual check), AC-06.3, D-G44-09 (360 px teacher view clip), D-G44-03-B, P02 number-line mismatch, `problem_started` lacks role, free-try F-1/F-2, stale TEST_PLAN rows. Telemetry limits: cost always 0 (mock only), no OTLP/Jaeger, one process-wide instance. Known leftovers: `docs/artifacts/geometry-construction.md` line 153 old `gc.title.pairs` text; sc-P05 English replies unchanged. Cleanup: 143 TTS clips in `~/asr-spike-audio/tts-dryrun/` (outside repo) can be deleted. Unverified: clean `npm ci`, DS-10. No blockers.

## Open Questions
- Q-RUNBOOK (human): do the [HUMAN STEP] items in `deploy/RUNBOOK.md` (Wi-Fi off run, projector at 1280x720, reading the Hebrew and math rendering), or accept them as documented. Reply "runbook accepted" to let the loop finish.
- OQ-32 (human, assumed a): free try holds at rung 2 under repeated answer-seeking, no abandon outcome; options (b) add `abandoned`, (c) allow rung 3.
- O12 done: please remove it from human_directives.md. Other Hebrew review findings are left for your triage.
- Optional (human): record the ASR spike per `tests/spike/asr/RECORDING.md`; indicative only.
- Unreviewed by a human (nice-to-have): MoE wording, glossary (0 of 187 verified), cue lists and thresholds, free-try strings, problem-bank items, scenario wording, conflicts C1-C10, and most UI and artifact strings.
