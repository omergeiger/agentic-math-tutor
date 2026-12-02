## Last Updated
2026-12-01T21:12:09Z

## Current Phase
Architecture

## What We Did This Cycle
- Architect amended ADR-0004 (ladder config is versioned: `curriculum/vX.Y/ladder-config.yaml`), wrote ADR-0007 (artifact template library, Proposed), updated architecture.md to v0.3, and wrote `docs/ui/wireframes.md` v0.1 (W1-W11, English LTR chat variant included, citations checked against the PRD).
- Product-manager patched the PRD to v0.7: open-question IDs reconciled (DS-10 is now OQ-23, reload and group size is OQ-24), AC-09.1, AC-09.3 and AC-03.2 reworded to measurable checks, ASCII math typing syntax table plus AC-16.7 (assumed, OQ-25), ladder-config paths versioned. Status stays "Approved by team".
- QA reviewed cycle 12 output (`tests/reports/prd-v0.6-cycle12-review.md`): no blocking defects, 11 non-blocking findings. Problem bank keys all correct; ASR harness tests 7/7; no audio in the repo.
- Acknowledged directives: D1, D2, D3, D4, D5, D6, D7, D8, D9, D10, D11, O10

## Key Decisions
- Artifact library (ADR-0007): hand-written SVG/React templates, five templates in two tiers (quick-quiz, number-line, function-grapher first; geometry-construction and equation-balancer second, text-only fallback if they slip). The tutor only requests `show_artifact`; a gateway validates and falls back to text. Correct answers stay server-side until rung 4 or worked-example mode. Proposed.
- Ladder config is versioned per curriculum (ADR-0004 Amendment 1, Proposed).
- QA findings N-2, N-3, N-4 are expected to be resolved by PRD v0.7 (written concurrently); verification pending.

## Next Action
Cycle 14: (1) learning-designer reviews wireframes (teacher view, ladder flow; AC-22.5), builds ladder-config v0.4 with the three artifact events in the logging allow-list, retires the root v0.2 ladder-config, and covers QA N-5/N-6/N-8 in the problem bank; (2) architect writes `docs/artifacts/<id>.md` specs, the hosting/deployment ADR, and wireframes W12-W15 plus the three template frames; (3) qa-engineer re-verifies PRD v0.7 against QA N-2/N-3/N-4 and reviews ADR-0007 and the wireframes for testability. The product-manager decides AC-19.2 (artifact row in teacher view) as a follow-up.

## Team State
PRD v0.7 final (approved by team). Architecture v0.3 draft with 7 ADRs (Proposed). Wireframes v0.1 (11 of 15 plus template frames), review note empty. Pending: artifact template specs, hosting ADR, learning-designer review, QA recheck of v0.7. Learning-designer follow-ups carry over: personas for 5 grade 8 skills (D-14), grade 7/9 subset (D-12), a track pair for AC-06.2, rung-4 "guided steps" definition. Cleanup: 142 TTS clips in `~/asr-spike-audio/` (outside repo) to delete once the QA report is accepted. No blockers.

Phase gates:
- PRD approval: done by team, 2026-12-01 (O10)
- Architecture approval (`APPROVE: Architecture`): not given; Architecture not yet ready

Doc maturity (none / draft / reviewed / final):
- PRD: final, v0.7
- Skill map: draft v0.3
- Glossary: draft v0.3 (168 terms, verified: 0)
- Escalation ladder spec: draft; ladder-config.yaml v0.3: draft
- Misconception catalog: draft (64)
- Personas: draft (9, YAML added)
- Problem bank: draft (60 items, QA-checked keys, no wrong key)
- Architecture: draft v0.3
- ADRs: 7 proposed
- ASR spike harness: built, TTS dry run only
- Wireframes: draft v0.1

Build slices: none. CI: not set up. Release gate: not run. Deploy: not started.

## Open Questions
- OQ-01: paid-API budget cap is a placeholder; mock provider only until you give a number.
- OQ-02 (paid hosting), OQ-06 (Israeli privacy law for minors), OQ-16 (at least 3 adult recorders for the ASR spike, and a folder outside the repo), OQ-20 (named teacher reviewer): need your decision (D6).
- OQ-21: may the browser Web Speech API be a product option, given the vendor receives the audio? Recommend (a) no, local Whisper only.
- OQ-22: if no adult recorders are available before Build, what is the default? Recommend (a) voice moves to Next (AC-09.5).
- OQ-23 (was Q-A): is DS-10 (live unscripted teacher try) required in the demo? Recommend (c) real provider for the free try only with a small one-session cap, else (b) drop it.
- OQ-24 (was Q-B): reload ends the session, aggregate minimum group size 10 (ADR-0003). Recommend accept; assumed, human may override.
- OQ-25: is the ASCII math typing syntax in PRD section 7 right for students? Assumed, human may override.
- Q-C: should artifact interactions get their own row in the teacher view? Recommend yes (template name and result only). Q-D: presenter rung-visible toggle? Recommend no for the demo.
- Assumed, human may override: OQ-12, OQ-13, OQ-14, OQ-15, OQ-17 (stack S1), OQ-18, OQ-19, grade 8 demo subset (8 skills).
- MoE vs grade8-spec conflicts C1-C10 are in PRD section 12 (MoE wins); please skim.
- Teacher check: MoE wording, vertex spelling, glossary terms (three guessed: pattern, zero-product property, equals sign; 10 more new guesses), problem wording, natural spoken Hebrew forms in the spike list.
- Deferred definitions (D-1 to D-17) need owners before Build.
