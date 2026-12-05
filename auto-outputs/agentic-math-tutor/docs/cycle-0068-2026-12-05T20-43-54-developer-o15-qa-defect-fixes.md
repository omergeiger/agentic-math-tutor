# Developer turn - O15 QA defect fixes (cycle 68)

Source: developer sub-agent report, synthesized by the orchestrator.

- D-O15-01 (major) fixed: `UrllibClient.post` in `app/backend/src/amt/llm/http.py` now uses `http.client` with one total deadline over connect, headers and body. A watchdog timer shuts the socket at the deadline; a stall raises `HttpError("transport")`. A `_conn_cls` seam allows plain HTTP on loopback in tests; the https guard is unchanged.
- D-O15-02 (minor) fixed: the shared `_relation_leak` guard in `schema.py` now handles `>=`/`<=`, bidi marks, English number words 0-20, and "or more"/"or less". The Hebrew "גדול או שווה" was already caught; a test was added. All 6 xfails are now plain passing tests.
- Tests: slow-drip test now uses a real local socket server; added a never-answers-server test and false-positive guards. `make check` (mock): backend 974, vitest 601, qa-suites 795, 0 failed, 0 xfail.
- Remaining gaps: English-only number words; DNS resolution inside connect is not interruptible; TLS path not exercised against a real socket.
- No real API call, no key read.
- QA re-verification is NOT done this cycle (D13).
