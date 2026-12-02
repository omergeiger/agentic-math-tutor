# Architect, cycle 13: ADR-0004 amendment, ADR-0007, wireframes v0.1

- ADR-0004 Amendment 1: ladder config is versioned, `curriculum/vX.Y/ladder-config.yaml` (resolves A-R4). Root v0.2 copy no longer loaded.
- ADR-0007 (Proposed): artifact library. Hand-written SVG/React templates; shared JSON Schemas plus manifest; five templates in two tiers (Tier 1: quick-quiz, number-line, function-grapher; Tier 2: geometry-construction, equation-balancer; Tier 2 slip means "text only" per AC-11.8). Tutor sends only `show_artifact`; a gateway validates and falls back to text. Solution-revealing modes only at rung 4 or worked-example mode; answers stay server-side. Content-free events (`artifact_shown`, `artifact_event`, `artifact_failed`). Canvas is dir=ltr.
- architecture.md v0.3. `docs/ui/wireframes.md` v0.1: W1-W11 done, citations checked against the PRD. W12-W15 and three template frames pending; learning-designer review note empty (AC-22.5).
- PRD impact: AC-19.2 needs an artifact-interaction row decision; D-9 and OQ-08 notes; ladder-config v0.4 must add the three artifact events to the logging allow-list.
- Follow-ups: write `docs/artifacts/<id>.md` specs; equation-balancer must cover two-equation systems.
- Proposed questions: artifact row in teacher view (rec: yes); presenter rung toggle (rec: no).
