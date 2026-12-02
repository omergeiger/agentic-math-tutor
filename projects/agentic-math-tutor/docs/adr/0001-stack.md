# ADR-0001: Technology stack (S1: Python FastAPI + TypeScript React/Vite)

Status: Accepted (cycle 16, architect proposal: free tooling, no paid service, real data or legal judgment, no open dependency; OQ-17 remains "assumed, human may override", so a human override would be a superseding ADR)
Date: 2026-12-01
Deciders: architect (proposal); human may override
Related: PRD OQ-17, OQ-02, NFR-1, NFR-2, NFR-6, US-03, US-11, US-14; `docs/architecture-outline.md` section 1; ADR-0002, ADR-0003, ADR-0004

## Context
- Demo runs on a teacher's laptop (OQ-02 a), 20-30 minutes, 1280x720, possibly offline, with a mock provider because the OQ-01 cap is a placeholder (no paid call).
- Small team, quick build. Free and local-first tooling preferred (NFR-6).
- The backend must load and validate YAML against JSON Schema, run a deterministic ladder state machine, run a symbolic answer checker (R-8), host the later ASR spike harness (local Whisper) and QA eval scripts.
- The frontend must render Hebrew RTL around isolated LTR math (KaTeX), stream tutor tokens, and host interactive artifacts as components.
- Privacy: sessions live in memory only; no third-party scripts; no IP logging (minors-privacy rules 1, 2, 6, 7).

## Options considered
### Option A (S1): Python FastAPI backend + TypeScript React/Vite SPA
- Pros: Python fits YAML and JSON Schema loading (PyYAML, jsonschema), sympy for answer checking, faster-whisper for the spike, pytest eval scripts and the existing consistency scripts in `tests/scripts/`. React fits artifact components and KaTeX. FastAPI gives typed request and event models (pydantic) that can forbid unknown fields, which backs the content-free event schema (AC-04.5). One local process serves API and built SPA.
- Cons: two languages; API types are duplicated unless generated from the OpenAPI schema (mitigation: generate TS types from the schema).
- Cost: free.
### Option B (S2): full TypeScript (Node with Fastify or Hono + React/Vite)
- Pros: one language, shared types, one toolchain.
- Cons: local Whisper via whisper.cpp bindings is clumsier; symbolic checking is weaker than sympy; QA eval scripting and the existing Python scripts would be rewritten.
- Cost: free.
### Option C (S3): Next.js full stack
- Pros: fast scaffold, single repo.
- Cons: server components and bidi complexity, pulls toward serverless hosting and shared state that conflicts with in-memory sessions; heavier.
- Cost: free locally, paid if hosted.
### Option D (S4): cloud-hosted (Workers or similar)
- Pros: shareable link.
- Cons: conflicts with OQ-02 (a), OQ-10 (presenter-led), the in-memory session model and the privacy review (OQ-06); not needed for the demo.
- Cost: possible paid hosting (human decision, D6).

## Decision
Use Option A (S1), as the PRD assumption OQ-17 recommends.
- Backend: Python 3.11+, FastAPI, uvicorn (single worker, bound to 127.0.0.1, access log off), pydantic v2, PyYAML plus jsonschema, sympy for answer checking, pytest.
- Frontend: TypeScript, React, Vite, KaTeX (bundled, offline) with a bundled OFL Hebrew font (for example Heebo), vitest, Playwright for DOM and screenshot checks.
- Transport: JSON over HTTP; tutor tokens stream as `text/event-stream` in the response body of a POST (read with `fetch` streaming, so no session ID is placed in an EventSource URL).
- Run: one command starts the API and serves the built SPA from the same origin; no CDN, no analytics, no third-party scripts (PR-6).
- TypeScript API types are generated from the FastAPI OpenAPI schema.
If the human prefers Option B, ADR-0002 to ADR-0004 stay valid (they are language-neutral); only module layout and tooling change.

## Consequences
- Positive: curriculum validation, evals, symbolic checks and the ASR harness share one language; one process on the laptop; no paid service.
- Negative / trade-offs: two toolchains to install on the demo laptop (mitigated by a prebuilt SPA bundle in the demo build and a runbook step); type generation step.
- Follow-ups: devops-engineer adds the runbook and CI; developer fixes exact versions in lockfiles; revisit if the team turns out to be TypeScript-only.

## Privacy impact
No data stored by the stack choice itself. Choices that support the privacy rules: in-process memory store, no database, localhost bind, access logging disabled, no third-party scripts, fonts and KaTeX bundled. No persistent minor PII; no audio touched here.

## Cost impact
None (all components free and open source). Hosted deployment (Option D) would be a paid decision; no Open Question is raised because it is not proposed (OQ-02 paid hosting stays with the human).
