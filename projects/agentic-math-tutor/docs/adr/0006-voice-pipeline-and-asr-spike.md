# ADR-0006: Voice pipeline (push-to-talk, free Hebrew ASR candidates, spike gate, live voice out of the MVP)

Status: Accepted (accepted by human, 2026-12-04; voice is Next for the MVP build, see Amendment 1; OQ-21 still applies to any product use of the browser Web Speech API, paid ASR is not approved, OQ-03)
Date: 2026-12-01
Deciders: architect (proposal); human for OQ-16 and OQ-21
Related: PRD US-09 (AC-09.1 to AC-09.5), US-20 (AC-20.3), AC-16.1, DS-8, PR-4, PR-6, NFR-6, R-2, OQ-03, OQ-04, OQ-05, OQ-14, OQ-15, OQ-16, D-5; `docs/feasibility-notes.md` section 1; skill `minors-privacy` rules 5, 7, 8; ADR-0001, ADR-0003, ADR-0005; harness `tests/spike/asr/`

## Context
- US-09 is Should and conditional: push-to-talk is in the MVP only if a free Hebrew ASR candidate reaches the pass bar. OQ-04 option (a): the math expression is correct on at least 80 percent of the spike set, with the confirm-before-send step in the flow. OQ-14 (assumed): the bar is measured on first-pass exact match of the canonical expression; the figure after one edit is reported as a secondary number.
- AC-09.2 requires at least 60 adult utterances and at least 3 speakers, real recordings; TTS results do not count. The spike measures adult speech, so a pass overstates what 12-15-year-olds would achieve (R-2).
- Audio is never stored: not on disk, not in logs, not in a third-party store (rule 5, AC-09.3, PR-4). Any external service that receives student content needs an ADR with its data-handling terms (rule 7, PR-6). Paid ASR is not approved. D-5 asks the architect to define how third-party retention is verified for the chosen provider.
- Live voice conversation is deferred to Next (OQ-05 answered a).
- The demo runs locally (ADR-0001); the Python backend can host a local ASR; the browser can capture the microphone.

## Options considered
### Option A: Local Whisper in the backend (faster-whisper, multilingual model, CPU int8; optional Hebrew fine-tune as C3 if its license allows demo use)
The browser captures push-to-talk audio into memory and sends it to the local process over loopback; the backend decodes it through an ffmpeg pipe, transcribes, returns text and drops the bytes.
- Pros: audio never leaves the laptop; no vendor terms to accept; works offline; same engine for the harness and the product, so spike numbers transfer; model choice (small, medium) is a latency/accuracy knob.
- Cons: needs a model download (about 0.5 GB for small, about 1.5 GB for medium), `ffmpeg` and `faster-whisper` in the install; latency depends on the laptop; Whisper mishears Hebrew math words (see the dry run) unless tuned; adds a heavy dependency to an otherwise small stack.
- Cost: free (model and libraries are open source; license of the exact model files to be confirmed at spike time).
### Option B: Browser Web Speech API (`SpeechRecognition`, `lang="he-IL"`)
- Pros: zero setup, no model download, fast to wire.
- Cons: Chrome sends audio to Google and Safari to Apple; retention and training terms are outside our control and cannot be verified by our tests; availability differs by browser (Firefox unsupported) and needs internet; accuracy not under our control. Fails the intent of PR-4 unless the human accepts the vendor terms.
- Cost: free in money; privacy cost needs human acceptance (OQ-21).
### Option C: Defer voice to Next now (AC-09.5 applied up front)
- Pros: no ASR dependency, no audio code, smallest privacy surface; the demo states "voice is Next" (DS-8).
- Cons: loses a Should-have feature before measuring it; the PRD asked for the spike.
- Cost: free.
### Option D: Hosted paid Hebrew ASR with no-retention settings
- Pros: likely the best Hebrew accuracy and latency.
- Cons: paid service and a third party receiving student audio; not approved (OQ-03, OQ-01).
- Cost: paid (usage-based). Listed for context only; not tested, not recommended.

## Decision
1. Pipeline (design, built only if the spike gate is passed). Hold-to-talk button in UI-2 appears only when `voice.enabled` is true (default false; AC-16.1 forbids a dead placeholder). The browser records with MediaRecorder into an in-memory buffer (no download, no `URL.createObjectURL` kept, no IndexedDB, no service worker cache), sends the single blob to `POST /api/voice/transcribe` on localhost, and drops it. The backend reads the request body into memory, decodes with an ffmpeg pipe (stdin to stdout, no temp file), transcribes with the local adapter, normalizes spoken math to the canonical expression, returns `{text, canonical, ms}` and releases the buffer. No request body logging, no access log (ADR-0003). The student sees the editable transcript and a KaTeX preview of the canonical expression (ADR-0005 preview component); only an explicit send turns it into a message, so the confirm-before-send step is part of the flow (AC-09.1). The message carries a content-free marker `input_mode=voice` for the event record and session counters only.
2. Candidate order for the spike: C2 local Whisper (faster-whisper small, then medium), C1 browser Web Speech API, C3 Hebrew fine-tune only if its license is clear (otherwise "not tested"). D is not tested.
3. Gate (AC-09.2 with OQ-04 option a and OQ-14 option a): a candidate passes when first-pass exact match of the canonical expression is at least 80 percent on at least 60 real adult utterances from at least 3 speakers, in the demo skill subset. The one-edit figure, algebraic equivalence, per class, per speaker and latency are reported but do not decide. Speaker-specific failure is flagged, not an automatic fail.
4. Deferral rule (AC-09.5): if no free candidate that is also acceptable on privacy reaches the bar, US-09 moves to Next and the PRD gets a change-log entry; DS-8 becomes "voice is Next"; the voice module stays unbuilt (or behind `voice.enabled=false` if already scaffolded) and this ADR is superseded by a short ADR recording the numbers. The same applies if the spike cannot be run (no recorders by the Build start): voice defaults to Next until the spike passes (recommendation, OQ-22).
5. Provider preference when more than one passes: local Whisper (C2 or C3). C1 can be the product choice only if it passes and the human accepts the vendor terms (OQ-21); then the UI shows a one-line notice that audio goes to the browser vendor, and the privacy section of the architecture records it as an exception.
6. Verification of AC-09.3 (answers D-5):
   - Local provider: (a) disk: snapshot the repo, the OS temp directory and the user cache directories before and after a voice session and assert no new file with an audio extension or audio magic bytes (the harness already asserts this for the repo); (b) network: run the voice session test with `HF_HUB_OFFLINE=1` and a socket guard that allows only loopback, and assert no other connection; (c) logs: scan the application logs of the session for transcript text or audio-related payloads, expecting only event types and ids; (d) storage: after "end session", the session store contains no audio and no transcript. A violation of (a) to (d) fails the release gate.
   - Third-party provider (C1 only): "no audio retained in any third-party store" cannot be proven by our tests, because retention is the browser vendor's. Verification is documentary: the vendor terms are quoted in this ADR's successor, the human accepts them (OQ-21), and tests check only what we control (no audio on our disk, no network call other than the browser's own recognition request, no analytics). AC-09.3 should be reworded for this case (PRD gap, see report).
7. Live voice conversation stays out of the MVP (OQ-05). Nothing in the pipeline above keeps a connection open between turns.
8. Typed fallback: any failure (permission denied, unsupported, backend model missing, timeout over 10 s, low-confidence empty result) shows a string-table message in both languages and leaves typing working (AC-09.4, AC-20.3). Message keys are stable.

Whisper tuning during the spike is allowed (model size, `language="he"`, `beam_size`, a generic math-vocabulary `initial_prompt`), provided it is identical for all items, the prompt does not contain test items, and the settings are reported.

## Spike status (cycle 12)
- Harness built in `tests/spike/asr/`: 71-item expression list (10 classes, 13 skills from the demo subset of curriculum v0.3), normalizer, scorer, `faster-whisper` adapter, mock adapter, TTS generator, CSV scorer, a Web Speech probe page (not yet run in a browser), unit tests (see `tests/spike/asr/README.md`).
- Dry run on macOS TTS (voice Carmit he_IL, 71 phrases at normal and fast rate = 142 clips, `faster-whisper small`, CPU int8, Apple M2 Max): first-pass exact 71.8 percent, one-edit 80.3 percent, algebraic equivalence 84.4 percent, about 1.2 s per clip. Weakest classes: angle, system, function_form; most errors were Whisper rendering the word "שווה" ("equals") as other words and dropping or merging number words. Normalizer and ASR errors were not fully separated; two normalizer gaps found by the dry run were fixed.
- **These TTS numbers do not decide OQ-04.** Synthetic voices are cleaner and more regular than real speech, one voice only, no noise; they prove the pipeline, normalizer, scoring and the no-audio-in-repo guard end to end and give a latency estimate. They neither show a pass nor a fail for real speakers, and no verdict is printed for TTS rows.
- Not done: any run with real adult speakers (blocked on OQ-16, who records); candidate C1 (needs a browser with a microphone and human speakers); candidate C3; model size medium; children are never recorded.

## Amendment 1 (2026-12-04, human answers to the Architecture review)
- Voice is Next for the MVP build. No `voice/` module, no hold-to-talk button and no `/api/voice/transcribe` route are built in Build cycle 1 (AC-09.5 applies up front; the PM reflects it in the PRD). `voice.enabled` stays false.
- The spike may continue at low priority if the human records: `tests/spike/asr/RECORDING.md` gives a one-speaker, indicative-only script (about 20 items, local Whisper only, audio in `~/asr-spike-audio/human/`, outside the repo, never committed). One speaker does not meet the gate (60 utterances, 3 speakers), so the harness reports NOT DECISIVE and the result cannot move voice into the MVP; a decisive run still needs OQ-16 recorders.
- The Decision above (pipeline, gate, privacy rules, typed fallback) is unchanged and remains the design for when voice is picked up.

## Consequences
- Positive: privacy by construction for the recommended candidate; the same harness and normalizer feed the product; a clear, numeric gate and a pre-agreed deferral path; typed input never depends on voice; the rendering preview doubles as the confirm step.
- Negative / trade-offs: until recorders exist, the voice decision is open and the safe default is Next; local Whisper adds install weight and CPU load on the presenter laptop; the spike overstates accuracy for ages 12-15 (R-2), so a pass is a go for a demo, not evidence for classroom use; adult-only evidence gives the PM a caveat for DS-8.
- Follow-ups: human supplies recorders (OQ-16) and, if C1 is to be a product option, decides OQ-21; the architect runs the real-speaker spike and writes the result into a status update or a superseding ADR; the PM revises US-09 if AC-09.5 applies; developer builds `voice/` behind `voice.enabled` only after a pass; QA implements checks 6(a) to 6(d); learning-designer confirms the spoken Hebrew forms in `expressions.yaml` are natural (adds to OQ-20).

## Privacy impact
Touches voice audio, the most sensitive data in the product. Design: audio exists only in browser memory and in backend memory for the duration of one transcription, never on disk, in logs, in analytics or in any store; the local provider makes no network call during a voice turn. The spike uses adult speakers and synthetic scripted phrases only, never student audio (rules 5, 8); recordings live in a folder outside the repo (default `~/asr-spike-audio/`), are never committed or uploaded, and are deleted when the spike report is accepted. Transcripts follow rule 1: shown to the student, held in the session, discarded at its end; event records carry only `input_mode`. Candidate C1 sends audio to a third party and is allowed in the spike only on adult synthetic phrases (OQ-15 option a); it is not a product option without OQ-21. No persistent minor PII or stored audio results from this ADR.

## Cost impact
None for the recommended path (open-source ASR, local). No paid ASR is proposed or tested (OQ-03). The privacy cost of option B is raised as OQ-21. The default if the spike cannot run is raised as OQ-22.
