# Architect: architecture outline (cycle 3)

- Wrote `docs/architecture-outline.md` (draft, non-binding). No ADRs, no code.
- Recommended stack S1: Python FastAPI backend plus React/Vite SPA with KaTeX. Alternative S2: all-TypeScript.
- Covers agent topology (deterministic ladder orchestrator, mock-first LLM provider), curriculum-as-data, PII-free session model, content-free event log, RTL approach, ASR spike reference (free options, 80 percent bar, TTS dry run), artifact library, teacher view data, and 12 planned ADRs.
- Needs human: OQ-01, OQ-02, OQ-14 to OQ-16, and the stack choice (S1 or S2).
