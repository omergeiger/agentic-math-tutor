# Architect turn (cycle 2)
- Wrote docs/feasibility-notes.md: ASR spike plan (Web Speech API, local Whisper, optional Hebrew Whisper fine-tune; free only), harness design (audio outside repo, in-memory, no new audio files), scoring (80% first-pass exact match on at least 60 adult utterances, 3+ speakers; TTS dry run does not count), KaTeX RTL rendering plan with 8 risks, suggested latency targets.
- Web Speech API sends audio to a browser vendor, which conflicts with PR-4 for product use; local option preferred.
- Human inputs needed: who records, local folder, Q-A, Q-B, final demo subset (OQ-09). No ADRs or code (phase is PRD).
