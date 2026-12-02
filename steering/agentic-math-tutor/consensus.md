## Last Updated
2026-12-02T00:30:31Z

## Current Phase
Architecture

## What We Did This Cycle
- Learning-designer created `curriculum/v0.4/` with `ladder-config.yaml` (three artifact events in the logging allow-list, teacher-view row types, long-pause rules), retired the root v0.2 ladder-config, and fixed QA N-5/N-6/N-8 in the problem bank (68 items, checker passes, 0 errors). It also appended its wireframe review to `docs/ui/wireframes.md` (accepted with changes).
- Architect wrote `docs/artifacts/` (README plus five template specs), ADR-0008 (local hosting and deployment, Proposed), architecture.md v0.4, and wireframes W12-W16 (all 16 now exist).
- QA wrote `tests/reports/cycle14-review.md`: PRD v0.7 closes N-2/N-3/N-4; ADR-0007 has no blocking defects; one blocking item for the Architecture exit (W-B1: AC-22.5 review note was pending at review time, since landed, needs recheck).
- Acknowledged directives: D1, D2, D3, D4, D5, D6, D7, D8, D9, D10, D11, D12, O10

## Key Decisions
- Ladder config is versioned with the curriculum (`curriculum/v0.4/`); the unversioned root file is gone.
- ADR-0008 (Proposed): MVP runs locally on 127.0.0.1, mock provider by default, live model only for the teacher's free try, refused at startup until the budget cap and a data-handling ADR exist; fallback to mock is presenter-selected and always labeled.
- Spec choices to settle: artifact event names follow the logging allow-list kinds, not the ADR-0007 manifest `opened` event.

## Next Action
Cycle 15: (1) architect updates ADR-0004 and ADR-0007 (reason codes, event names, `reveals_method` flag), reconciles W2/W5 voice control position and W15 open points, and records the data-handling ADR needed before any real call (PR-6) plus `docs/privacy-design-summary.md` if missing; (2) product-manager patches PRD to v0.8 (AC-11.9 and section 7 versioned path, AC-19.2 and AC-10.5 artifact row, "no hosting in MVP", QA P-1..P-3); (3) devops-engineer produces the D12 toolset ADR and `docs/toolset.md`; QA rechecks W-B1 afterwards. Then declare Architecture ready.

## Team State
PRD v0.7 final (approved by team); v0.8 patch pending. Architecture v0.4 draft with 8 ADRs (Proposed). Wireframes complete (W1-W16) with learning-designer review; QA recheck of W-B1 pending. Curriculum v0.4 current. Learning-designer follow-ups: personas for 5 grade 8 skills (D-14), grade 7/9 subset (D-12), a track pair for AC-06.2, rung-4 "guided steps" definition, confirm template selection hints and skill-to-template mapping (D-9; inequality skill vs equation-balancer). QA: seeded-shuffle assertion for choice order. Cleanup: 142 TTS clips in `~/asr-spike-audio/` (outside repo) to delete once the QA report is accepted. No blockers.

Phase gates:
- PRD approval: done by team, 2026-12-01 (O10)
- Architecture approval (`APPROVE: Architecture`): not given; Architecture not yet ready

Doc maturity (none / draft / reviewed / final):
- PRD: final, v0.7
- Skill map: draft v0.3
- Glossary: draft v0.3 (168 terms, verified: 0)
- Escalation ladder spec: draft v0.3; ladder-config v0.4: draft
- Misconception catalog: draft (64)
- Personas: draft (9, YAML added)
- Problem bank: draft (68 items in v0.4, keys checked)
- Architecture: draft v0.4
- ADRs: 8 proposed
- Artifact specs: draft (5)
- ASR spike harness: built, TTS dry run only
- Wireframes: draft v0.2 with LD review

Build slices: none. CI: not set up. Release gate: not run. Deploy: not started.

## Open Questions
- Architecture is not yet ready for `APPROVE: Architecture`; remaining work is listed in Next Action.
- Human answers already given and applied (OQ-01 $30 cap, OQ-02 local only, OQ-06, OQ-16/22 voice nice-to-have, OQ-20 human content review, OQ-21, OQ-23, OQ-24, OQ-25, Q-C, Q-D); no longer open.
- Q-E: the skill map lists equation-balancer for `alg-8-inequality-1var`, but template v0.1 does not support inequalities. Options: (a) extend the template, (b) use number-line for inequalities. Recommend (b).
- Still unreviewed by a human (D6, nice-to-have): MoE wording, glossary guesses, new problem-bank items (all `verified: false`), conflicts C1-C10 in PRD section 12.
- Deferred definitions (D-1 to D-17) need owners before Build.
