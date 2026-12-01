---
name: qa-release-gate
description: Pass/fail release gate for the Agentic Math Tutor demo build, with its report format. Apply when the qa-engineer gates a build (leaving Build, throughout the QA phase, and before Deploy), and when the orchestrator decides whether to advance the phase.
---

# qa-release-gate - Demo Release Gate

A single, fixed checklist that decides whether a build may advance toward the demo. The orchestrator advances from Build to QA to Deploy only on a gate report from this skill.

## Gate checklist

Each item is PASS, FAIL or N/A (with reason). Items marked **(blocking)** must PASS.

| # | Item | Evidence |
| --- | --- | --- |
| G1 | Unit and integration tests pass; CI green on the build commit **(blocking)** | test run output, CI status |
| G2 | Every MVP acceptance criterion (PRD AC IDs) has at least one passing test or a documented manual check **(blocking)** | traceability table in TEST_PLAN.md |
| G3 | Escalation ladder evals pass for every synthetic persona: no full solution or final answer before rung-4 entry conditions; correct escalation on each signal; reinforcement after rungs 2 and 4 **(blocking)** | eval transcripts summary |
| G4 | Adaptation by level/track observable across personas of different tracks | eval summary |
| G5 | Curriculum loaded from `curriculum/vX.Y/` data, no curriculum content hardcoded in prompts or code (grep check) **(blocking)** | check output |
| G6 | Glossary conformance: every Hebrew math term shown is in the glossary **(blocking)**; unverified term count and list reported (informational, not blocking) | conformance test output |
| G7 | RTL/LTR rendering checklist from `hebrew-math-rtl` passes in chat, input, every artifact and the teacher view **(blocking)** | test output / snapshots |
| G8 | Each MVP artifact template passes its spec tests in Hebrew and English | test output |
| G9 | Teacher view shows session summary, detected misconceptions and teaching path with escalations for persona sessions **(blocking)** | test output / screenshot description |
| G10 | Privacy checklist from `minors-privacy` passes **(blocking)** | checklist results |
| G11 | App runs with the mock LLM provider and no secrets present; no secrets in the repo **(blocking)** | run log, secret scan |
| G12 | Voice: push-to-talk works per ADR, or is cleanly disabled with the decision recorded | test / ADR reference |
| G13 | `deploy/RUNBOOK.md` followed from scratch by QA succeeds (required before Deploy completes) | smoke-test log |
| G14 | Demo success criteria (PRD DS IDs) each demonstrable with a named persona script | mapping table |

## Report format

Write `projects/<active_project>/tests/reports/release-gate-<YYYY-MM-DD>-<build-ref>.md`:

```markdown
# Release gate - <build ref> - <date>
Result: PASS | FAIL
Blocking failures: <IDs or none>

| # | Result | Notes / evidence |
| G1 | PASS | ... |
...

## Unverified glossary terms
<count and list>

## Defects
- <ID> [blocking|major|minor] <title> - <repro>

## Recommendation
<advance / return to Build with the list of fixes>
```

## Rules

- Result is PASS only if every blocking item passes. Non-blocking failures are listed with a recommendation.
- Never mark an item PASS without evidence from this run; stale results from earlier cycles do not count.
- A FAIL returns the phase to Build; the orchestrator schedules the fixes.

## When to Apply

- qa-engineer: run the full gate at the end of Build, on every QA-phase build, and before Deploy is marked complete (including G13).
- Orchestrator: advance Build to QA, QA to Deploy, and Deploy to Done only on a PASS report.
