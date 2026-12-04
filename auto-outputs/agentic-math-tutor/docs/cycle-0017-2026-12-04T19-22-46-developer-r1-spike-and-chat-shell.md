# Developer: R-1 rendering spike and chat shell (O11d)
- R-1: 39 fixtures, 0 needed MathJax; wide inline formula in RTL bubble scrolls (tutor must use display math for long formulas). Report in tests/reports/r1-rendering-spike.md.
- Chat shell: FastAPI backend (mock provider, in-memory sessions, content-free logging) plus React/KaTeX SPA, he RTL / en LTR.
- make check: OK (pytest 17, 99% cov; vitest 372, ~96%). Geometry spec 7/7 in Chromium (separate). make audit clean.
- Spec gaps: symmetric language rule needs architect confirmation; UI strings placeholder; mock script wording is placeholder; FastAPI telemetry disabled due to otel version crash.
- Status: implemented, awaiting QA (not run this cycle, 3-agent cap).
