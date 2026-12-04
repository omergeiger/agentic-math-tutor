# QA turn: slice 9 gate

- Result: PASS (`tests/reports/slice9-persona-picker-gate.md`); `make check` exit 0 (pytest 132, vitest 409, QA 266).
- Added 8 backend privacy tests and 14 frontend adversarial tests.
- Defect D-S9-01 (minor): an unknown grade or track key from the backend crashes the picker (missing string key, no error boundary). Latent today.
- Observations: mock notice mentions a problem list the picker lacks; `freeTryLiveNotice` gated by Q-TERMS; card labels show "(EN UI)"; free-try language radio stops following the switch once chosen.
- Not verified: real-browser layout at 1280x720 (needs e2e/screenshot pass).
