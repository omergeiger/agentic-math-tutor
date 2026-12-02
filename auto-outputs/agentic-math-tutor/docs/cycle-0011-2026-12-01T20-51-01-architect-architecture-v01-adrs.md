# Architect: architecture v0.1 and ADRs 0001-0004 (cycle 11)

Deliverables (all under `projects/agentic-math-tutor/docs/`):
- `architecture.md` v0.1 (overview, component diagram, data flow, module layout, PRD-to-component map, risks, pending list)
- `adr/0001-stack.md` (S1: FastAPI + React/Vite, KaTeX, in-memory sessions; assumed, human may override)
- `adr/0002-agent-topology-and-llm-provider.md` (deterministic orchestrator, LLMProvider interface, MockProvider default, no paid API)
- `adr/0003-student-model-and-privacy.md` (in-memory sessions, content-free events, reload = end, teacher view 410 after end, k=10; resolves D-6, D-7)
- `adr/0004-curriculum-storage-and-versioning.md` (versioned YAML, JSON Schema, startup validation)
- `adr/README.md` (index and pending list)
All ADRs are Proposed. No checks were run on the files.

PRD gaps raised by the architect:
1. DS-10 (live unscripted teacher try) cannot run on the mock provider; needs OQ-01 cap or a PRD note.
2. No problem and answer-key bank in the curriculum (needed for free try, quiz distractors, answer checker).
3. No machine-readable `demo-subset.yaml` or `personas.yaml` (AC-18.1, AC-06.4).
4. `ladder-config.yaml` is unversioned; session records both versions.
5. PRD change log says 136 glossary terms; body says 158.
6. PRD should record the D-6 and D-7 resolutions.
7. Long-pause detection method (AC-05.1) is unspecified.
8. Architecture exit needs wireframes (D11) and learning-designer review.

Proposed questions: Q-A (DS-10 required in demo?), Q-B (reload ends session; k=10).

Next: RTL ADR, voice ADR and ASR spike harness (TTS dry run), artifact library ADR, wireframes, hosting ADR.
