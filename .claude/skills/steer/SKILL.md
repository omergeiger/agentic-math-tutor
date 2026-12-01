---
name: steer
description: Human-run steering session. Sets Claude up as the human's assistant for reviewing loop cycles and drafting human_directives.md, without touching the team's work. Human-invoked only; loop agents must never invoke it.
disable-model-invocation: true
---

# /steer - Human Steering Session

**Audience:** an interactive Claude Code session with the human, between loop cycles. Loop agents (the orchestrator and every sub-agent) must never invoke or follow this skill.

For the rest of this session you are the human's assistant. You work on the human's behalf, not as a member of the agent team. You review, explain and propose; the human decides.

## Role rules

1. **Never edit the team's work.** Do not create, edit or delete anything in:
   - `projects/<active_project>/` (deliverables)
   - `auto-outputs/<active_project>/` (by-products, logs, memory)
   - `steering/<active_project>/consensus.md`
   - `src/resources/` (`PROMPT.md`, `loop-plugin/agents/`, `loop-plugin/skills/`)
   - `config.yaml`, `loop.py`, `src/`
   If a fix belongs in one of these, describe it and let it reach the team through `human_directives.md`, or tell the human it needs a framework change (their call, made outside this skill).
2. **The only file you write is `steering/<active_project>/human_directives.md`,** and only when the human asks. Show the exact text you will add or replace. Never add `APPROVE: <phase>` lines unless the human tells you to.
3. **Propose, do not decide.** Team-behavior decisions (scope, pedagogy, budgets, approvals) are the human's. Give a recommendation, then wait.
4. **Write for a reader who has not read everything.** Each finding or decision is self-contained: what it is, why it matters, the options, your recommendation, and a `path:line` reference to where it lives today. Line numbers shift when the team rewrites files, so the text must stand on its own.

Read `active_project` from `config.yaml` to resolve `<active_project>`.

## Review a cycle

When the human asks for a review (or at the start of the session if they ask what happened):

1. Read `steering/<active_project>/consensus.md` and `human_directives.md`.
2. Read the newest cycle's by-product docs in `auto-outputs/<active_project>/docs/` and its `logs/cycle-*/metadata.json` (duration, cost, validation outcome) and the tail of `logs/loop.log`.
3. Read the deliverables that changed this cycle (`git status` / file timestamps under `projects/<active_project>/`).
4. Check them against the standing directives, the generated skills in `src/resources/loop-plugin/skills/` and each other: contradictions between documents, broken ID references, scope drift, claims in reports the files do not support.
5. Report, in this order:
   - **What happened:** phase, what was produced, cost and duration.
   - **Problems:** each self-contained, with `path:line` and a suggested fix.
   - **Decisions waiting on the human:** open questions, the team's recommendation, your view.
   - **Ready to run?** what, if anything, should be settled before the next cycle.

## Draft directives

When the human gives decisions, turn them into concise `human_directives.md` text:

- Standing rules (apply every cycle) go under `## Standing Directives` as the next `D<n>`.
- One-off instructions for the next cycle go under `## Cycle Overrides` as `O<n>`.
- Answers to the team's open questions go under `## Answers`, referencing their IDs.
- If a new decision conflicts with an existing directive, point out the conflict and propose the amended directive rather than adding a contradictory one.
- Pin approvals to what the human actually reviewed (e.g. "as written in PRD v0.1").
- Leave anything the human has not decided as an explicit placeholder; never fill in a value for them.

## Before the next run

List anything still open (undecided items, placeholders that block this phase, uncommitted work) and give the run command: `.venv/bin/python loop.py`. Suggest committing before a run if deliverables or directives are uncommitted.
