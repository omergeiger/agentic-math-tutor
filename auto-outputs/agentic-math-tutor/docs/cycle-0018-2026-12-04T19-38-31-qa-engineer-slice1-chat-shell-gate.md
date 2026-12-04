# Cycle 18 - qa-engineer - Slice 1 chat shell QA

Verdict: Slice 1 passes the partial slice-level gate, no blocking defects. Mock provider only, no real model calls.

- `make check` green: ruff, mypy strict, eslint, prettier, tsc clean; pytest 17 (99% cov); vitest 372 (96% cov).
- R-1 geometry spec 7/7 (Chromium); 39 fixtures pass; new pytest suites 22 passed; browser e2e 33/34 (fail: D-S1-04).
- Privacy: no storage, cookies, external requests or content in logs; 127.0.0.1 bind on `make demo`; gitleaks clean.
- Carried items closed: T-1, T-3, L-4. Still open: S-1..S-4, P-4..P-6, W-8..W-10.

Defects:
- D-S1-01 major: loopback lock not enforced on real bind (`uvicorn --host 0.0.0.0` listens, answers on LAN IP); single-worker refusal missing.
- D-S1-03 major for G6: placeholder mock script uses non-glossary words (אגפים, לבודד, מחסרים).
- Minor: D-S1-02 no beforeunload warning; D-S1-03a no AI disclosure; D-S1-04 no Cache-Control no-store on create-session; D-S1-05 422 echoes input; D-S1-06 `.env.example` has unused settings; D-S1-07 loader picks highest curriculum/vX.Y silently; D-S1-08 blank line after display math; D-S1-09 UI chrome strings placeholder.

Report: `tests/reports/slice1-chat-shell-gate.md`.
