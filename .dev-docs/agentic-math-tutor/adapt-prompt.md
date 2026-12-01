# /adapt prompt — Agentic Math Tutor

Paste the block below into a Claude Code session at the repo root
(branch `domain/agentic-math-tutor`).

```
/adapt Build a product-development team called agentic-math-tutor that takes a new agentic product from brainstorm to a deployed demo. Read .dev-docs/agentic-math-tutor/brainstorm-summary.md first: it is the source of truth for the product (an adaptive, chat-based math tutor for Israeli grades 7-9, Ministry of Education curriculum, Hebrew and English, responsive web MVP, demo for a local school's math teaching staff).

Roles (all sub-agents):
- product-manager: turns the brainstorm into a PRD (users, user stories, MVP scope vs. later, acceptance criteria, demo success criteria) and keeps it current; owns open questions and scope calls.
- learning-designer: pedagogy and curriculum expert; maps the MoE grades 7-9 curriculum into a versioned skill map, specifies the tutoring escalation ladder (Socratic -> guided walkthrough -> easier reinforcement question -> full solution only as last resort) and frustration signals, adaptation per level/track (hakbatza), the Hebrew/English math glossary, a misconception catalog and synthetic student personas for the demo.
- architect: system and agent architecture (tutor, diagnostic and planning agents; curriculum-as-data; student model with no persistent minor PII; voice pipeline; interactive artifact template library; teacher view; RTL/LTR math rendering); records decisions as ADRs and chooses the tech stack with justification.
- developer: implements the web app, agents, artifact templates and teacher view per the PRD and architecture, with unit tests.
- qa-engineer: test plans and automated tests; Hebrew terminology and RTL/math rendering checks; pedagogical evaluation scenarios run against the synthetic personas; privacy checks; gates every release.
- devops-engineer: CI, environment config and deployment of the demo build, plus a short runbook for running the demo.

Each cycle advances the lifecycle by one concrete, reviewable step. Phases: PRD, Architecture, Build, QA, Deploy. Advancing out of PRD and out of Architecture requires my explicit approval in human_directives.md; until then the team refines the current phase.

Deliverables under projects/agentic-math-tutor/: docs/PRD.md, docs/architecture.md, docs/adr/, curriculum/ (skill map and glossary as versioned data), the app source, tests/, and deploy/ (runbook and config).

Conventions to package as skills: a PRD template, an ADR template, the tutoring escalation ladder protocol, the Hebrew math glossary and RTL rendering rules, the artifact-template spec, the minors' privacy rules, and a QA release gate.

Hard constraints:
- Scope follows the brainstorm doc: Arabic, native apps and educator content tools are out of the MVP; live voice conversation is a nice-to-have the team may defer.
- No persistent personal data about minors; keep only anonymized, aggregated signals; never store voice audio.
- The curriculum is versioned data aligned with the MoE grades 7-9 curriculum, never hardcoded into prompts; Hebrew terms must match the glossary.
- The tutor never leads with a full solution; it follows the escalation ladder.
- The demo uses synthetic personas only, and includes the teacher view (session summary, detected misconceptions, teaching path taken).
- Anything that needs real student data, a paid service or a legal/privacy judgment goes to Open Questions for my decision.
```
