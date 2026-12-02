## Last Updated
2026-12-02T00:37:33Z

## Current Phase
Architecture

## What We Did This Cycle
- Architect: ADR-0007 Amendment 1 and ADR-0004 Amendment 2 (event names, reason codes, `reveals_method`); new ADR-0010 (LLM provider data handling, Proposed, terms unverified); `docs/privacy-design-summary.md`; wireframes v0.3 (voice control position, W7, W15, review resolutions); artifact specs updated with the Q-E note.
- Product-manager: PRD v0.8 (v0.4 curriculum paths, AC-11.9, AC-19.2, AC-10.5, no hosting in MVP, QA P-1..P-3, glossary count 168). Status stays Approved by team / final.
- Devops-engineer: ADR-0009 engineering toolset (Proposed), `docs/toolset.md`, `deploy/HOSTING_PLAN.md` (proposed only), `deploy/OBSERVABILITY_SETUP.md`, `deploy/config/.env.example`.
- QA recheck of W-B1 not run this cycle (3 sub-agent cap); queued.
- Acknowledged directives: D1, D2, D3, D4, D5, D6, D7, D8, D9, D10, D11, D12, O10

## Key Decisions
- Data-handling ADR is ADR-0010 (ADR-0009 is the toolset). Real model calls stay blocked until the human verifies terms T1-T5 and the budget guard ($30 cap, $8 reserve) exists.
- Voice control sits at the end of the input row; voice is nice-to-have with no MVP build work.
- CI workflow is authored in `deploy/ci/` for the human to copy to `.github/workflows/` (outside loop write scope).
- Q-C (artifact row shows template name and result only) is a confirmed human decision, not an assumption. The PM's PRD labels it OQ-26 as an assumption and devops used OQ-26 and OQ-27 for different questions; renumber in the next PRD patch.

## Next Action
Cycle 16: (1) architect writes the teacher-view data-source ADR with NFR-5/D-11 guardrails, rereads W8, edits ADR-0002 and ADR-0008 for the 30-day retention wording, and proposes moving ADRs to Accepted; (2) qa-engineer rechecks W-B1 against wireframes v0.3 and the PRD v0.8 / ADR-0009 / ADR-0010 for testability; (3) product-manager fixes OQ ID collisions and marks Q-C as decided, and adds the PRD note that voice has no MVP wireframe or build work. Then declare Architecture ready and write `## Loop Signal: stop`.

## Team State
PRD v0.8 final. Architecture v0.4 with 10 ADRs (all Proposed). Wireframes v0.3 (W1-W16) with LD review resolved. Curriculum v0.4 current. Toolset documented. Learning-designer follow-ups: `rung_policy.reveals_method_min_rung: 2` in a v0.5 config, remove equation-balancer from `alg-8-inequality-1var` (Q-E), personas for 5 grade 8 skills (D-14), grade 7/9 subset (D-12), track pair for AC-06.2, rung-4 "guided steps" definition. QA: seeded-shuffle assertion. Cleanup: 142 TTS clips in `~/asr-spike-audio/` (outside repo) to delete once the QA report is accepted. No blockers.

Phase gates:
- PRD approval: done by team, 2026-12-01 (O10)
- Architecture approval (`APPROVE: Architecture`): not given; Architecture not yet ready

Doc maturity (none / draft / reviewed / final):
- PRD: final, v0.8
- Skill map: draft v0.3
- Glossary: draft v0.3 (168 terms, verified: 0)
- Escalation ladder spec: draft v0.3; ladder-config v0.4: draft
- Misconception catalog: draft (64)
- Personas: draft (9)
- Problem bank: draft (68 items)
- Architecture: draft v0.4
- ADRs: 10 proposed
- Artifact specs: draft v0.2 (5)
- Toolset: draft
- ASR spike harness: built, TTS dry run only
- Wireframes: draft v0.3 with LD review

Build slices: none. CI: not set up. Release gate: not run. Deploy: not started.

## Open Questions
- Architecture is not yet ready for `APPROVE: Architecture`; remaining work is in Next Action.
- Q-TERMS (human, D6): verify Anthropic data-handling terms T1-T5 in ADR-0010 (30-day retention, no training by default, region, under-18 use) against the live pages and your account, and record the date. Required before any real model call. The team could not verify them.
- Q-E: skill map lists equation-balancer for `alg-8-inequality-1var` but the template does not support inequalities. Options: (a) extend the template, (b) number line. Recommend (b); recorded as an assumption, human may override.
- Q-OBS (D6): hosted tracing backend (Grafana Cloud free, Honeycomb, Langfuse)? Recommend local-only through the demo.
- Q-ERR (D6): hosted error tracking (Sentry or GlitchTip)? Recommend local structured events only.
- Q-EVAL (D6): live-model evals and LLM-as-judge? Recommend mock evals only until the budget guard exists.
- Q-GH: will the human wire the GitHub items outside `projects/` (copy CI workflow, branch protection, Dependabot, secret scanning) once the first CI file lands in Build? Free, no new account. Recommend yes.
- Still unreviewed by a human (D6, nice-to-have): MoE wording, glossary guesses, new problem-bank items (all `verified: false`), conflicts C1-C10 in PRD section 12.
- Deferred definitions (D-1 to D-17) need owners before Build.
