# ADR index

| Number | Title | Status |
| --- | --- | --- |
| 0001 | Technology stack (S1: Python FastAPI + TypeScript React/Vite) | Proposed |
| 0002 | Agent topology, deterministic orchestrator and LLM provider abstraction with mock | Proposed |
| 0003 | Student model and privacy (session-scoped, no PII, no audio, anonymized aggregates) | Proposed |
| 0004 | Curriculum storage, validation and version selection (Amendments 1-2: ladder config versioned per curriculum; v0.4 blocks and checks) | Proposed |
| 0005 | RTL/LTR and math rendering (segmenter, KaTeX, isolates, fixture spike) | Proposed |
| 0006 | Voice pipeline (push-to-talk, free Hebrew ASR candidates, spike gate, live voice out of MVP) | Proposed |
| 0007 | Artifact template library (SVG/React templates, parameters-only insertion, content-free events; Amendment 1: event names, reason codes, `reveals_method`) | Proposed |
| 0008 | Hosting and deployment (local run, offline mock fallback, real model only for the free try) | Proposed |
| 0009 | Engineering toolset (D12: CI, lint, tests, evals, OpenTelemetry content-off, scanning, logging, config; free first, paid items pending human) | Proposed |
| 0010 | LLM provider data handling (Anthropic API terms, what may be sent, gate before the first real call) | Proposed |

Pending (not yet written; see `docs/architecture.md` section 12): teacher view data source details, safety guardrails (NFR-5, D-11).
