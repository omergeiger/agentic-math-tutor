---
name: adr-template
description: Architecture Decision Record format and lifecycle for docs/adr/. Apply when the architect (or the developer or devops-engineer, for implementation-level decisions) records a technical decision, and when anyone checks whether a decision has been made.
---

# adr-template - Architecture Decision Records

Keeps every significant technical decision in one comparable format, with privacy and cost impact explicit, so the human can review and approve the architecture and later cycles never silently relitigate a decision.

## Template

File: `projects/<active_project>/docs/adr/NNNN-<kebab-slug>.md`, with `NNNN` the next free 4-digit number (0001, 0002, ...).

```markdown
# ADR-NNNN: <decision title>

Status: Proposed | Accepted | Superseded by ADR-MMMM | Rejected
Date: <YYYY-MM-DD>
Deciders: <roles>
Related: <PRD US/AC IDs, other ADRs>

## Context
<the forces at play: requirements, constraints (privacy for minors, Hebrew/RTL, curriculum-as-data, demo setting), what is unknown>

## Options considered
### Option A: <name>
- Pros:
- Cons:
- Cost: free | paid (<what, roughly how much>)
### Option B: <name>
...
(at least two real options)

## Decision
<the chosen option and the reason in 2-5 sentences>

## Consequences
- Positive:
- Negative / trade-offs:
- Follow-ups: <spikes, tasks, revisit triggers>

## Privacy impact
<what data this touches; confirm no persistent minor PII and no stored audio, or explain>

## Cost impact
<none, or the paid service and the Open Question ID raised for it>
```

## Rules

- At least two genuine options; a "do nothing" option counts only if it is truly viable.
- A decision that requires a paid service, real student data or a legal judgment stays `Proposed` and must reference an Open Question ID; it becomes `Accepted` only after the human answers.
- Never edit the Decision of an `Accepted` ADR. Write a new ADR and mark the old one `Superseded by ADR-MMMM`.
- Keep `docs/adr/README.md` as an index table: number, title, status.
- Minimum ADR set before the Architecture phase can be offered for approval: stack, agent topology, LLM provider abstraction, student model and privacy, curriculum storage and versioning, RTL/LTR rendering, voice pipeline (ASR spike or deferral, live voice in or out), artifact template library, hosting/deployment.

## When to Apply

- architect: for every architectural decision.
- developer / devops-engineer: for implementation decisions with lasting impact (library choices, CI layout, hosting details).
- Orchestrator and qa-engineer: when checking that code matches an Accepted ADR.
Compliant = all sections present, two or more options, privacy and cost impact filled, index updated.
