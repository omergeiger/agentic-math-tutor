# Developer: signal engine wired into turn route

- New `TutorAgent.observe()`; `default_stream` (unscripted sessions) calls it. Scripted persona sessions never call the engine (no double logging).
- 5 new `/turns` tests incl. a sentinel test showing no message content is logged or stored.
- Repo-root `.venv` cleaned (D-S3-02). `make check` OK (backend 122, frontend 381, QA 183).
- Gap: unscripted sessions have no expected answer, so `wrong_streak` cannot fire live until the real-provider slice passes `expected`; `new_step`, `new_problem`, `on_artifact_answer` hooks not yet called.
