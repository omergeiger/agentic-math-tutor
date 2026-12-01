---
name: prd-template
description: Fixed section skeleton and rules for the Agentic Math Tutor PRD (docs/PRD.md). Apply when the product-manager writes or edits the PRD, and when any sub-agent or the orchestrator checks PRD completeness or readiness for approval.
---

# prd-template - Agentic Math Tutor PRD

Keeps `docs/PRD.md` in one stable shape across cycles so the human can review diffs and approve it, and so engineers and QA can trace every requirement to a story ID.

## Template

Write `projects/<active_project>/docs/PRD.md` with exactly these sections, in this order. Keep every heading even when a section is still thin; write `TBD - <what is missing>` rather than deleting it.

```markdown
# Agentic Math Tutor - PRD

Version: <semver, e.g. 0.3> · Status: Draft | Ready for approval | Approved

## 1. Problem and goals
<the problem for Israeli grades 7-9 students; product goals; non-goals>

## 2. Users
<primary: grades 7-9 students in the Israeli formal system, by track (הקבצה); secondary: teachers via the teacher view; later: educators and strategy builders>

## 3. Demo context
<audience (a school's math teaching staff), setting (teacher laptop / projected screen), synthetic personas only, what the demo must prove>

## 4. Scope
| Area | MVP | Next iteration | Later |
| --- | --- | --- | --- |
<languages, platform, input modes, users, adaptivity, artifacts, teacher view>

## 5. User stories
### US-<NN> <title>
As a <user>, I want <capability>, so that <benefit>.
Priority: Must | Should | Could · Phase: MVP | Next | Later
Acceptance criteria:
- AC-<NN>.<n> Given <context>, when <action>, then <observable result>.

## 6. Pedagogy requirements
<escalation ladder, frustration signals, adaptation per level/track; reference docs/pedagogy/* rather than duplicating them>

## 7. Curriculum and language requirements
<MoE grades 7-9 alignment, skill map version, glossary authority, Hebrew/English, RTL/LTR rendering>

## 8. Privacy and data requirements
<no persistent minor PII, anonymized aggregated signals only, voice audio never stored, synthetic demo data>

## 9. Non-functional requirements
<performance, browser/device support, accessibility, reliability for a live demo>

## 10. Demo success criteria
- DS-<n> <measurable criterion the teaching staff can observe>

## 11. Risks and assumptions
| ID | Risk / assumption | Impact | Mitigation / validation |

## 12. Open questions
| ID | Question | Options | Recommendation | Status |

## 13. Change log
| Version | Date | Change | Reason |
```

## Rules

- Story IDs (`US-NN`) and acceptance-criteria IDs (`AC-NN.n`) are permanent; never renumber. Retire a story by marking it `Dropped` with a reason.
- Every MVP story has at least one testable acceptance criterion. QA maps tests to AC IDs.
- Scope must match `docs/brainstorm-summary.md`. Arabic, native apps and educator content tools never appear in the MVP column. Any deviation needs a change-log entry and an open question for the human.
- Demo success criteria are observable in a 20-30 minute session by a teacher, not internal metrics.
- Hebrew terms in the PRD come from the glossary.
- Bump the version and add a change-log row on every edit.
- Set Status to `Ready for approval` only when no section is `TBD` and every architecture-blocking open question is listed. Only the human's `APPROVE: PRD` makes it `Approved`.

## When to Apply

- product-manager: every time it creates or edits `docs/PRD.md`.
- Orchestrator: when judging whether to tell the human the PRD is ready for approval.
- architect and qa-engineer: when tracing requirements (by US/AC IDs).
Compliant = all 13 sections present in order, IDs stable, scope consistent with the brainstorm, change log updated.
