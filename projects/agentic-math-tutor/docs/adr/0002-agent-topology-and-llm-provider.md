# ADR-0002: Agent topology, deterministic orchestrator and LLM provider abstraction with mock

Status: Accepted (accepted by human, 2026-12-04; the real provider is gated by ADR-0010, which is Accepted for demo scope only since 2026-12-05 (Amendment 2: local loopback, adult-typed or synthetic input, $5 per day and $22 cumulative caps); real classes stay blocked (Q-TEL-1, OQ-06); mock remains the default provider and the one used by tests and CI)
Date: 2026-12-01
Deciders: architect (proposal), learning-designer (ladder behavior review)
Related: PRD US-01, US-04, US-05, US-06, US-07, US-08, US-14, US-20, NFR-2, NFR-4, NFR-5, NFR-6, R-3, R-7, R-8, R-9, OQ-01, OQ-02; D-2, D-3, D-11; `curriculum/ladder-config.yaml`; ADR-0001, ADR-0003, ADR-0004

## Context
- The PRD demands testable pedagogy: no answer value before rung 4 (AC-04.1, AC-04.6), threshold timing (AC-05.3), decisions that accept only signal ids and counters (AC-05.2), content-free ordered events (AC-04.5).
- All ladder numbers are data in `curriculum/ladder-config.yaml` (single source of truth).
- No paid API call until OQ-01 has a cap (NFR-6): CI, the demo fallback (AC-14.2, AC-20.2) and all automated evals must run on a scripted mock.
- Latency ceiling 10 s to first token (AC-01.1), targets in NFR-2; diagnostic and planning must not sit on the critical path.
- LLMs make math and pedagogy errors (R-8).

## Options considered
### Option A: Deterministic orchestrator plus three LLM-backed agents behind a provider interface
The ladder, signals, worked-example mode, check-question rules, mastery and answer checking are code reading config data. The tutor, diagnostic and planning agents are prompt templates over an `LLMProvider`. The tutor LLM only writes the turn inside the rung and mode the orchestrator hands it.
- Pros: AC-04.x and AC-05.x are testable without a model; behavior follows config; mock provider is a drop-in; model can be swapped.
- Cons: more code than letting one prompt run the whole conversation; the orchestrator must stay in step with `docs/pedagogy/escalation-ladder.md`.
- Cost: free (mock); paid only if a real provider is enabled (OQ-01).
### Option B: One LLM agent with the ladder described in its system prompt
- Pros: least code.
- Cons: ladder order, no-early-answer and threshold timing become probabilistic and untestable offline; thresholds would be embedded in prompts (violates the config rule); cannot run without a model.
- Cost: paid at runtime.
### Option C: Agent framework (for example a multi-agent library)
- Pros: ready-made routing and tracing.
- Cons: new dependency and learning curve for a small team; tracing features conflict with content-free logging unless disabled; adds little over Option A for three fixed roles.
- Cost: free, but dependency and privacy review cost.

## Decision
Option A.

Topology (details in `docs/architecture.md`):
- Orchestrator (code, no LLM): per student event, updates signal counters, applies `transitions` from the ladder config, handles de-escalation, stepping stone, check question, worked-example mode and return, applies stated-preference threshold changes within `ranges`, and emits content-free events. Its decision functions take only signal ids and counters (AC-05.2). Time comes from an injectable `Clock` (AC-05.1).
- Planner (agent role, deterministic first): selects the next skill and problem from the curriculum filter (grade, non-deprecated, demo subset, prerequisites, mastery). Selection is a pure function over the loaded curriculum and the in-session mastery estimate; an LLM is used only to phrase or vary a problem, never to choose skill eligibility.
- Tutor agent: renders a prompt template with a TurnPlan (rung, mode, allowed behaviors, curriculum slice, glossary terms, language, preference flags) and streams the reply. Output contract: math only in `$...$` or `$$...$$`; artifacts only as schema-validated tool calls. After generation a deterministic guard checks the reply against the problem's answer key before rung 4 (leak guard); a failing reply is regenerated once, then replaced by a templated rung-appropriate reply.
- Diagnostic agent: runs after the first token, off the critical path. Deterministic first: the answer checker plus the distractor to MC-ID maps classify the student's answer; an LLM structured call (`complete_structured`) is a fallback only. Emits `misconception_detected` per the detection rule in `docs/pedagogy/misconceptions.md`.
- Answer checker (code): sympy-based canonical comparison for problems that carry an `answer` field; the LLM never judges correctness where a checker applies (R-8).
- Prompts are templates (Jinja2) under `backend/src/amt/agents/prompts/`, receiving curriculum slice, glossary entries and rung instructions as data. No curriculum text and no threshold numbers appear in prompt files or code.

Provider interface (Python, sketch):
```
class LLMProvider(Protocol):
    def info(self) -> ProviderInfo        # id, kind (mock|local|remote), sends_content_off_device: bool,
                                          # retention_terms: str | None, paid: bool
    async def stream(self, req: LLMRequest) -> AsyncIterator[LLMEvent]   # token | tool_call | done | error
    async def complete_structured(self, req: LLMRequest, schema: dict) -> dict
```
- `MockProvider` is the default and the only provider implemented this phase. Scripted by scenario id, orchestrator state (rung, mode, step) and language, from YAML scenario files kept with the curriculum (see ADR-0004); deterministic; replies in under 1 s; supports fault injection (failure, timeout, delay) for AC-20.1 and an `is_scripted` flag that drives the "scripted demo mode" indicator (AC-20.2). For free try without a real provider it serves generic per-rung templates for the demo-subset skills and says so.
- `ClaudeProvider` (OQ-01 option a) is a stub behind config `llm.provider`, default `mock`. It is implemented only after the human sets the OQ-01 cap. Any provider with `sends_content_off_device=true` is refused at startup unless config `llm.allow_remote_content=true` and a data-handling ADR is recorded (PR-6, R-9); the demo build ships with it false. The provider's actual retention and training terms (as of ADR-0010: up to 30 days of provider-side retention, with exceptions; no "no retention" claim) are recorded in that ADR and verified by the human before enabling; zero data retention is not assumed.
- Failure behavior: provider error or timeout surfaces as an `error` event; the UI shows a string-table message and retry; the next send works without reload (AC-14.2, AC-20.1). Fallback to the scripted provider on failure is a presenter-selectable switch, never silent, and shows the scripted indicator.

## Consequences
- Positive: pedagogy evals, leak detection, event-schema checks and CI all run offline against the mock; swapping or adding providers is a config change; costs are zero until OQ-01 is answered.
- Negative / trade-offs: mock-only means real-model compliance (rung-1 questions, no-leak, Hebrew quality, latency AC-01.1 and AC-01.4) is unverified until OQ-01; DS-10 (live unscripted teacher try) cannot be met with a scripted provider beyond canned per-rung replies. The orchestrator duplicates ladder semantics in code and must be kept in step with the pedagogy doc by tests built from the config.
- Follow-ups: developer builds the orchestrator test-first from `ladder-config.yaml`; learning-designer fixes D-1, D-3, D-8 config keys; D-2 mastery default proposed in `docs/architecture.md` section 7; guardrail rules for NFR-5 (D-11) need a separate ADR with the learning-designer; revisit when OQ-01 is answered (Accept the provider part, add ADR for the real provider's data-handling terms).

## Privacy impact
Provider calls are the only place student content could leave the device. With the mock provider, nothing leaves the laptop. Prompts and responses are never logged; only event types and IDs (minors-privacy rules 1, 6). The interface carries `sends_content_off_device` and `retention_terms` so a remote provider cannot be enabled silently. Demo sessions use synthetic personas only (rule 8). No audio is involved. No persistent minor PII.

## Cost impact
None while the mock provider is the default. A real provider (OQ-01) is a paid service: it stays Proposed until the human sets a cap and accepts the data-handling terms; the Open Question is OQ-01 (budget cap and paid API) with OQ-06 for any real-student use.
