## Last Updated
2026-12-04T19:38:31Z

## Current Phase
Build

## What We Did This Cycle
- qa-engineer ran Slice 1 (chat shell with RTL rendering): partial slice-level gate PASS, no blocking defects. `make check` was green on the slice as delivered; R-1 fixtures and geometry spec pass; privacy checks hold on the `make demo` path. Report: `tests/reports/slice1-chat-shell-gate.md`. Defects: D-S1-01 (major, loopback lock not enforced on a real `--host 0.0.0.0` bind, single-worker refusal missing), D-S1-03 (major for G6, placeholder mock script uses non-glossary words), plus minors D-S1-02, 03a, 04..09.
- learning-designer: curriculum v0.5 (equation-balancer removed from `alg-8-inequality-1var`, number-line only; Next item recorded), real UI string table (he/en, 150 keys, 14 Hebrew strings `verified: human`), proposed AI-disclosure strings, and real mock scenarios for P01-P09 (rungs 1-4, D9 checks, D4 worked-example mode), 2 new glossary terms, 1 new bank item, two new check scripts.
- Side effect: the learning-designer's string change leaves one frontend test failing (`app/frontend/tests/TutorChat.test.tsx:197`, old banner text), so `make check` is currently red on the working tree. This needs a developer fix first next cycle.
- No developer ran this cycle (D8: one step); no real model calls.
- Acknowledged directives: D1, D2, D3, D4, D5, D6, D7, D8, D9, D10, D11, D12, O11

## Key Decisions
- Slice 1 is QA-passed. It is marked done only once the tree is green again: the developer fixes the failing test and D-S1-01, D-S1-03 first (every slice runs `make check` before it is done).
- The app now serves curriculum v0.5. D-S1-07 (loader silently picks the highest vX.Y) is to be fixed by pinning the version in config.
- W8 and E1 strings were marked `verified: human` because the human supplied the exact text on 2026-12-02.

## Next Action
Build cycle 3: developer fixes the red test, D-S1-01 (enforce loopback bind and single worker), D-S1-02 (leave-page warning), D-S1-04, D-S1-07, and wires the AI disclosure and the new strings; then the next vertical slice: tutor agent with ladder on the mock provider, reading `scenarios` from `mock_replies.yaml` (selection by persona, multi-message steps, `{item:id}` resolution, C-9 divider). qa-engineer runs the slice the same cycle (3-agent cap: developer, qa-engineer, plus one of PM or architect for the carried doc items).

## Team State
Slice 1 chat shell: QA-passed, tree red (1 frontend test). Curriculum v0.5 and UI strings in place; scenarios authored, not wired. CI: authored, not installed. Release gate: not run (would fail G3, G6, G8, G9, G13, G14 because those features are not built). Deploy: not started. Carried items: PM to reflect voice Next, Q-E closed and the AI-disclosure AC in the PRD; architect to add the AI disclosure to W2/W3, update wireframe W8 ("סשן ניסיון") and repoint docs from `curriculum/v0.4/` to v0.5, and confirm the symmetric student language rule (ADR-0005); devops to confirm the Makefile edit and write RUNBOOK and `.env.example` (D-S1-06); QA S-1..S-4, P-4..P-6, W-8..W-10; stale placeholder-status test in `tests/i18n.test.ts`. Cleanup: 143 TTS clips in `~/asr-spike-audio/tts-dryrun/` (outside repo) to delete once the QA report is accepted. No blockers.

## Open Questions
- Console retention check (Q-TERMS, human): T1-T5 were verified on 2026-12-04. Still pending: confirm in the Anthropic Console (Settings > Privacy Controls > Data retention period) that the key's organization shows 30 days, then record "Console retention check: done" in human_directives.md. Until then no real model call and `live` stays refused.
- Q-CI (human): Slice 1 passed QA. Install the CI workflow and Dependabot from `deploy/ci/` into the private repo? Free on the private repo; gitleaks stays local.
- Q-AI-DISCLOSURE (human): confirm the Hebrew and English AI-disclosure wording proposed in `he.json` / `en.json` (`aiDisclosure`, `aiDisclosureScripted`).
- Optional (human): record the ASR spike per `tests/spike/asr/RECORDING.md`; indicative only.
- Pre-commit is not installed on this machine: run `brew install pre-commit gitleaks` and the install line in `deploy/config/README.md` if you want the hooks.
- Still unreviewed by a human (nice-to-have): MoE wording, glossary guesses (170 terms, 0 verified), problem-bank items, scenario wording, conflicts C1-C10.
