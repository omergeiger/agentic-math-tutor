# Architect turn - RTL ADR, voice ADR, ASR spike harness (cycle 12)

- Wrote ADR-0005 (RTL and math rendering: custom segmenter, bundled KaTeX, math in dir=ltr spans, logical CSS, about 30 DOM/geometry fixtures as the gate) and ADR-0006 (voice pipeline and ASR spike gate; pass bar OQ-04 (a) + OQ-14 (a): 80% first-pass exact on at least 60 real adult utterances from at least 3 speakers). Both Proposed. architecture.md now v0.2; ADR README updated.
- Built the spike harness in `tests/spike/asr/` (71 expressions, normalizer, scorer, CLI, Web Speech probe page, 7 unit tests).
- Dry run on macOS TTS (Carmit he_IL) with local faster-whisper small: first-pass exact 71.8%, one-edit 80.3%, algebraic equivalence 84.4%. TTS does not decide OQ-04. Real speakers, Web Speech probe in a browser and larger models were NOT run.
- Side effects: faster-whisper and sympy installed into the repo .venv; model cached in the shared HF cache; audio kept in ~/asr-spike-audio/tts-dryrun/ (outside repo, none committed).
- PRD impacts: AC-09.3 untestable for Web Speech; AC-09.1 should show editable transcript plus rendered preview; ASCII math typing syntax proposed; AC-03.2 reading (DOM/geometry assertions); D-10 starting values (18px, 1.1em, 4.5:1).
- Proposed OQ: Web Speech API allowed as product option? default if no recorders? (renumbered in consensus to avoid ID clash).
