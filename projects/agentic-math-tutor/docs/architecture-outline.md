# Architecture Outline (DRAFT, non-binding)

Status: DRAFT outline for human review during the PRD phase. Not `docs/architecture.md`, not an ADR. Nothing here is decided; every choice becomes binding only through an ADR written after the PRD is approved. Inputs: `docs/PRD.md` v0.2, `docs/feasibility-notes.md`, skills `minors-privacy`, `hebrew-math-rtl`, `artifact-template-spec`.

## 1. Candidate stacks and recommendation

Constraints: free and local-first, demo on a teacher laptop (OQ-02 a), small team, mock LLM provider because OQ-01 budget is unset, KaTeX offline, no third-party scripts, session state in memory only.

| Option | Shape | Pros | Cons | Cost |
| --- | --- | --- | --- | --- |
| S1 (recommended) | Python FastAPI backend + TypeScript React/Vite SPA, SSE streaming, in-memory sessions, KaTeX | One process on the laptop; Python suits YAML/JSON-Schema loading, local Whisper (faster-whisper) and eval scripts; React suits artifact components | Two languages | Free |
| S2 | Full TypeScript: Node (Fastify/Hono) + React/Vite | One language, shared types | Local Whisper integration is clumsier (whisper.cpp bindings); eval scripting less handy | Free |
| S3 | Next.js full-stack | Fast to scaffold, one repo | Heavier, server-component and bidi complexity, tempts toward hosted deploy and serverless state | Free locally, paid if hosted |
| S4 | Cloud-hosted (Workers or similar) | Shareable link | Conflicts with OQ-02 (a), OQ-10, ephemeral memory model, privacy review | Possible cost |

Recommendation: S1. Reason: Python owns the curriculum loader, schema validation, ASR harness and QA evals; the SPA owns RTL/KaTeX/artifacts. S2 is the close runner-up if the team is TypeScript-only. Final choice is the stack ADR.

## 2. Agent topology

```
Browser SPA  <-- SSE/HTTP -->  Session service (in-memory)
                                  |
          Orchestrator (deterministic state machine: ladder, signals, D4/D9 modes)
             |-- Tutor agent       (conversation, rung-appropriate reply, artifact choice)
             |-- Diagnostic agent  (misconception ID, mastery estimate; off critical path)
             |-- Planning agent    (next skill/question by grade, track, mastery)
                                  |
                          LLMProvider interface
                    (MockProvider | ClaudeProvider | later others)
```

- The ladder, frustration thresholds, worked-example mode and check-question rules are code in a deterministic orchestrator reading config data (per-track keys). The LLM writes the turn within the rung it is handed. This makes AC-04.6 and AC-05.3 testable without a model.
- Diagnostic and planning run after the first token or in parallel, to protect NFR-2 latency.
- Prompts are templates that receive curriculum slice, glossary terms and rung instructions as data; no curriculum text in code.
- `LLMProvider` interface (sketch): `stream(messages, tools, params) -> token/tool-call events`, `complete(...)` for structured diagnostic output, `info()` returning provider ID and data-handling flags. Output contracts: math only in `$...$`/`$$...$$`, artifact calls as schema-validated tool calls.
- MockProvider: scripted, keyed by persona scenario and orchestrator state; deterministic; under 1 s; also used as the AC-14.2 outage fallback and in all CI tests. No paid call happens until OQ-01 gets a number; ClaudeProvider stays behind config, default off.
- Math correctness (R-8): deterministic answer checking (a small symbolic checker) for problems from the skill map, not LLM judgment.

## 3. Curriculum-as-data

- Layout: `curriculum/vX.Y/{skill-map.yaml, glossary.yaml, misconceptions ref, CHANGELOG}`; tracks, domains and grades are loaded enumerations (OQ-12 is a data change).
- Loader validates against JSON Schema at startup (every skill has one of three domains, grade 7-9, resolvable prerequisites, no cycles); fails fast with a readable error.
- Version selected by config/env (`CURRICULUM_VERSION`, default latest); loaded version recorded on the session and shown in the teacher view (AC-11.2); a new version directory needs only a restart (AC-11.4).
- Agents get a read-only, per-grade/track slice via the loader API; the glossary is injected as data and also used by the QA terminology check.

## 4. Student model and logging (minors-privacy)

- Student model = per-session in-memory object: random session ID (CSPRNG, not derived from time or client), grade, track, language, per-skill mastery estimate, ladder state, preference category, event list. Discarded at session end or TTL; no database in the MVP, no disk writes of session content.
- Event log (session-scoped, content-free): type, skill ID, rung, misconception ID, reason code, outcome, bucketed time. This single stream feeds the diagnostic agent, the teacher view and QA evals (AC-04.5, AC-07.5).
- Application logs: structured, event types and IDs only; a redaction layer on the logger; content logging not compiled or configurable in the demo build (AC-13.5). No IP logging (server bound to localhost).
- Retained aggregate schema (US-15, design only): per skill ID counts of attempts/correct/rung reached/misconception IDs, bucketed time, coarse grade/track/language, with a minimum group size k before write; feature flag `cohort_learning=false`, enforced off in the demo build; no per-session rows ever.
- Third parties: none in the browser; only the LLM endpoint (if enabled) receives content, under its own ADR with data-handling terms.

## 5. RTL/LTR rendering (hebrew-math-rtl)

- `dir` set per bubble from session language; math rendered with KaTeX inside `dir="ltr"` isolated spans; sentence punctuation outside the isolate; `nowrap` on inline math with scroll escape.
- Message pipeline: stream text, split into text/math segments, render math only when its closing delimiter arrives; malformed math falls back to `<code dir="ltr">` plain text.
- Hebrew terms only from the glossary; Latin variable and geometry labels; no Hebrew inside math.
- Fonts bundled (KaTeX plus an OFL Hebrew font such as Heebo) for offline demo.
- Artifacts: plotting layer forced LTR, captions RTL. Teacher view uses the same isolation rules, catalog IDs in `<bdi dir="ltr">`.
- Day-one rendering spike with about 30 fixtures in Chrome and Safari (R-1) before the chat UI (about 1 day).

## 6. Voice and ASR spike (reference: `docs/feasibility-notes.md` section 1)

- Not repeated here; the spike plan stands as written: free candidates only (C1 Web Speech API subject to OQ-15, C2 local Whisper, C3 Hebrew fine-tune if licensed), at least 60 real adult utterances, at least 3 speakers, 80 percent bar (OQ-04), primary metric first-pass exact match with one-edit secondary (OQ-14), adults only, audio kept outside the repo and deleted after acceptance.
- TTS dry run first (macOS `say` Hebrew voice or open-source TTS) to prove harness, normalizer and scorer; reported separately, never counted toward the bar. It can start before OQ-16 is answered.
- Production shape if it passes: push-to-talk records to an in-memory buffer, transcription, transcript shown for confirmation, buffer discarded; typed fallback (AC-09.4). The spike normalizer becomes the production normalizer.
- Live voice stays out of the MVP (OQ-05); recommended ADR says so.

## 7. Artifact template library (artifact-template-spec)

- React components registered in a template registry by ID; each has a spec file `docs/artifacts/<id>.md` and a JSON Schema for parameters. The tutor emits a tool call with parameters only; schema validation rejects bad input and falls back to text.
- Interaction events (`answer_submitted`, `step_completed`, ...) flow to the orchestrator as session events: input to the diagnostic agent and the teacher view path.
- Solution-revealing modes (e.g. balancer auto-solve) gated to rung 4 by the orchestrator, not by the template.
- Strings from i18n files using glossary terms; he and en; mobile and 1280x720 legibility.
- Proposed MVP set: ship `function-grapher`, `equation-balancer`, `quick-quiz` first (PRD OQ-08 a); `number-line` and `geometry-construction` as stretch. Rendering technology (SVG vs canvas vs a graphing lib) is an ADR question.

## 8. Teacher view data needs

- Reads only the content-free event stream plus the curriculum version; for the demo it reads pre-generated synthetic persona sessions (JSON fixtures marked synthetic).
- Needed fields: skills covered and per-skill result, misconception IDs (names from catalog in the chosen language), ladder escalations with triggering signal, stepping-stone reason codes, check-question results, D4 worked-example events, curriculum version, language, grade/track.
- Excluded by construction: message text, free text, any identity; fixtures carry persona codes (P01...), not names tied to real people.
- Real-class design is deferred (OQ-07, OQ-06).

## 9. ADRs to write after approval

| ADR | Question it answers |
| --- | --- |
| Stack choice | Which language/framework/runtime and why (S1 vs S2/S3), what does it cost, how is it run on a laptop? |
| LLM provider abstraction and mock | What is the provider interface, how does the mock script scenarios, and what are the data-handling terms before any real provider is enabled (OQ-01)? |
| Agent topology and orchestrator | Which logic is deterministic code vs LLM, how are diagnosis/planning kept off the critical path? |
| Curriculum loading and versioning | Schema, selection by version, validation, and restart behavior? |
| Session and student model | What lives in memory, ID generation, TTL, and how is persistence made impossible in the demo build? |
| Logging and signal retention | What do logs contain, how is redaction enforced, what is the aggregate schema and minimum group size, how is cohort learning kept off? |
| RTL/math rendering | KaTeX vs MathJax, isolation strategy, message segment pipeline, fonts? |
| Voice pipeline and MVP scope | Does push-to-talk stay in the MVP (spike result), which ASR, what data handling; does live voice stay out? |
| Artifact template library | Rendering technology, registry, schema and event contract, ladder gating? |
| Teacher view data source | How does the view read synthetic sessions and stay non-identifying; what is the path to real classes? |
| Demo fallback and deployment | Local run, offline behavior, and the fallback when the model service fails (OQ-02)? |
| Safety guardrails (NFR-5) | How are off-topic and unsafe inputs from a minor handled, jointly with the learning-designer? |

## 10. Open decisions for the human (from this outline)

- OQ-01: budget number (until then mock only).
- OQ-02: laptop-local vs hosted demo; this outline assumes local.
- OQ-14, OQ-15, OQ-16: ASR metric, Web Speech use in the spike, recorders and folder.
- Stack: confirm S1 (Python + React) or prefer all-TypeScript S2.
