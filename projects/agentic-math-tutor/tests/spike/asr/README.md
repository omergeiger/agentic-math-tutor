# ASR spike harness (Architecture phase)

Plan: `docs/feasibility-notes.md` section 1. Decision record: `docs/adr/0006-voice-pipeline-and-asr-spike.md`.
Free candidates only (paid ASR is not approved, OQ-03). No student audio, ever.

| File | Purpose |
| --- | --- |
| `expressions.yaml` | 71 spoken Hebrew math items, 10 classes, 13 skills from the demo subset (curriculum v0.3); each with a canonical reference expression |
| `normalizer.py` | spoken Hebrew (or digit/symbol ASR output) to canonical expression; shared by all candidates, seed of the production normalizer |
| `score.py` | primary metric: first-pass exact match (OQ-14 option a); secondary: one token edit, sympy equivalence, WER, error class, per skill, class, speaker; verdict logic |
| `asr_spike.py` | CLI: `selftest`, `mock`, `tts`, `run`, `score-csv` |
| `webspeech_probe.html` | candidate C1 (browser Web Speech API) capture page; exports a CSV of transcripts; untested in a browser so far |
| `test_spike.py` | unit tests (also runnable as a script) |

## Run

```
PY=.venv/bin/python
$PY projects/agentic-math-tutor/tests/spike/asr/asr_spike.py selftest          # list + normalizer oracle
$PY projects/agentic-math-tutor/tests/spike/asr/test_spike.py
$PY projects/agentic-math-tutor/tests/spike/asr/asr_spike.py mock              # scorer check, no audio
$PY projects/agentic-math-tutor/tests/spike/asr/asr_spike.py tts               # macOS `say -v Carmit` -> ~/asr-spike-audio/tts-dryrun/
$PY projects/agentic-math-tutor/tests/spike/asr/asr_spike.py run --adapter faster-whisper --model small --audio-dir ~/asr-spike-audio
```

Needs `pip install faster-whisper sympy` into the project `.venv` and `ffmpeg` on PATH. The first run downloads the model from the Hugging Face hub (no audio is sent).

## Rules the harness enforces

- The audio folder must be outside the repository (`assert_outside_repo`); default `~/asr-spike-audio/` (OQ-16 assumed folder, delete after the report is accepted). `.gitignore` here is only a backstop.
- Audio is read into memory and decoded through an ffmpeg pipe; nothing is copied or written elsewhere. The run compares the count of audio files in the repo before and after and fails if it changes. `test_no_audio_files_in_repo` checks the same.
- Results (`out/`, gitignored) hold pass/fail, error class, timing; transcripts only for TTS rows. Human-speech transcripts are never written by the harness.
- A verdict of PASS or FAIL is produced only when every row is `source=human`, with at least 60 utterances and 3 speakers. Any TTS row yields "NOT DECISIVE".

## Real-speaker protocol (needs OQ-16 recorders)

1. At least 3 adult speakers read all 71 items (normal speed; a subset fast; one noisy take). Save as audio files in `~/asr-spike-audio/human/` and write `manifest.json` (`rows`: id, audio, speaker, source=human).
2. `run --adapter faster-whisper --model small|medium --subdir human`. Candidate C3 (Hebrew fine-tune) only if its license permits demo use.
3. Candidate C1: open `webspeech_probe.html` in Chrome, speakers read each phrase to the microphone, export CSV, `score-csv`.
4. Report: primary and one-edit figures per candidate, per speaker, per class, real-time factor; the verdict goes into the ADR and, if every candidate misses 80 percent, AC-09.5 applies.

## Known limits

- Hebrew spoken forms in `expressions.yaml` and the normalizer lexicon are unverified; a teacher or the learning-designer should confirm they are natural. The normalizer does not parse shape names (AB, triangle ABC), exponents other than 2 and 3 beyond "בחזקת", or nested parentheses.
- `faster_whisper.decode_audio` failed on this machine (PyAV version mismatch), so the adapter decodes through ffmpeg instead.
