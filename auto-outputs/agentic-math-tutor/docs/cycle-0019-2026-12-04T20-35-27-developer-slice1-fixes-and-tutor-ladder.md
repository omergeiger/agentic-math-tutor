# Developer turn - Slice 1 fixes and Slice 2 (tutor ladder on mock)

- Fixed red frontend test; D-S1-01 (python -m amt launcher, WEB_CONCURRENCY refusal, LoopbackOnly middleware), D-S1-02 (beforeunload), D-S1-04 (no-store), D-S1-07 (curriculum pinned to 0.5), AI disclosure strip, stale i18n test.
- Built app/backend/src/amt/tutor/: script loader with rule validation (D9, D4, ladder order), persona selection, SSE per-message bubbles, C-9 divider, ladder state, allow-listed content-free events.
- make check OK: backend 59 passed (99% cov), frontend 381 passed.
- Gaps: no persona picker in UI, artifacts not streamed, mock ignores student text, D-S1-05/06/08/09 untouched.
