# Architect, cycle 14: artifact specs, hosting ADR, wireframes W12-W16

- New `docs/artifacts/README.md` plus specs for quick-quiz, number-line, function-grapher, equation-balancer, geometry-construction (JSON Schemas checked against problem-bank params; server-only fields per mode).
- New ADR-0008 (Proposed): local single-process run on 127.0.0.1, mock provider default, live model only for the free try, refused at startup until OQ-01 cap and data-handling ADR exist; presenter-selected switch to mock, never silent.
- `docs/architecture.md` v0.4; `docs/adr/README.md` index; wireframes W12-W15 done, W16 holds the three template frames.
- Open: learning-designer to confirm selection hints and skill-to-template mapping (D-9; inequality skill lists equation-balancer which v0.1 does not support); ADR-0007 `opened` event vs allow-list kinds; PM AC-19.2 and "no hosting" wording; W15 has three open points.
