# ASR spike: recording script for one adult speaker

Purpose: an indicative first read of local Whisper on spoken Hebrew math (ADR-0006, Option A). One speaker and about 20 items do not meet the bar for a verdict (60 utterances, 3 speakers), so the harness will report "NOT DECISIVE" however good the numbers look. The result informs the low-priority spike only; it does not gate the MVP (voice is Next).

## Ground rules

- Speaker: one adult (yourself is fine). Never a child or teenager, never a student.
- Recognizer: local Whisper only (`faster-whisper`, `--adapter faster-whisper`). Do not use a browser or any hosted recognizer (no Chrome Web Speech probe, no cloud ASR). Nothing leaves the laptop.
- Folder: `~/asr-spike-audio/human/` (outside the repo, never committed; `.gitignore` is not touched and is only a backstop, the harness refuses an audio folder inside the repo).
- What is there now: `~/asr-spike-audio/` holds only `tts-dryrun/` (143 files: the Carmit text-to-speech dry run, `.aiff` plus its `manifest.json`). Nothing needs deleting: record into the new `human/` subfolder and run with `--subdir human`, so the TTS clips are never read. Delete the whole `~/asr-spike-audio/` folder when you are done (see the end).
- Read each phrase aloud as written, at normal speed, in a quiet room. If you stumble, record the item again and keep only the last take.

## Setup (once)

```
mkdir -p ~/asr-spike-audio/human
.venv/bin/pip install faster-whisper sympy     # project .venv only
brew list ffmpeg >/dev/null 2>&1 || brew install ffmpeg
```

## Recording

One file per item, named `<id>.wav`, mono, 16 kHz. With ffmpeg (macOS asks for microphone permission for the terminal the first time):

```
ffmpeg -f avfoundation -i ":0" -ar 16000 -ac 1 -t 8 ~/asr-spike-audio/human/si-01.wav
```

`-t 8` stops after 8 seconds; start speaking right after the command starts. Any audio app (for example QuickTime or Voice Memos, exported to wav or m4a) works as well, as long as the file ends up in the folder with the id as its name.

## Script: pass 1, normal speed (20 items)

Two items per class, ten classes. The Hebrew spoken forms are unverified; if a phrase is not how you would say it, say it your natural way and note the id in the manifest `note` field (optional).

| id | read aloud |
| --- | --- |
| si-01 | מינוס שלוש ועוד ארבע |
| si-04 | מינוס שש ועוד מינוס ארבע |
| le-01 | שניים איקס ועוד שלוש שווה שבע |
| le-09 | שניים כפול סוגריים פותחים איקס ועוד ארבע סוגריים סוגרים שווה עשרים |
| lf-01 | וואי שווה שניים איקס מינוס אחת |
| lf-06 | איקס שווה שתיים וגם וואי שווה חמש |
| iq-02 | מינוס שניים איקס קטן משש |
| iq-04 | שלושה איקס ועוד אחד גדול או שווה עשר |
| sy-01 | וואי שווה שניים איקס ועוד אחד |
| sy-05 | איקס שווה שלוש וגם וואי שווה שבע |
| py-01 | אי בריבוע ועוד בי בריבוע שווה סי בריבוע |
| py-05 | סי שווה שורש של עשרים וחמש |
| rt-01 | שורש של שש עשרה שווה ארבע |
| rt-03 | שורש של שניים כפול שורש של שמונה |
| pc-01 | עשרים אחוז |
| pc-05 | שלושים אחוז כפול שמונים |
| fr-01 | שלוש חמישיות |
| fr-06 | איקס חלקי ארבע ועוד איקס חלקי שתיים |
| an-01 | זווית אלפא שווה שישים מעלות |
| an-02 | אלפא ועוד בטא שווה תשעים מעלות |

## Optional pass 2: fast (5 items)

Re-read `si-04`, `le-01`, `iq-02`, `sy-01`, `rt-03` quickly (as a student in a hurry would). Save as `<id>__fast.wav`. Skip if you are short of time.

## Manifest

Create `~/asr-spike-audio/human/manifest.json` (the harness stops with an error if it is missing). Every row needs `source` set to `human`; `audio` is the file name; use one fixed speaker code, never your name:

```json
{"rows": [
  {"id": "si-01", "audio": "si-01.wav", "speaker": "S1", "source": "human"},
  {"id": "si-04", "audio": "si-04.wav", "speaker": "S1", "source": "human"},
  {"id": "si-04", "audio": "si-04__fast.wav", "speaker": "S1", "source": "human"}
]}
```

Add one row per recorded file, using the item `id` from `expressions.yaml` (the `__fast` file keeps the plain id).

## Run

```
.venv/bin/python projects/agentic-math-tutor/tests/spike/asr/asr_spike.py run \
  --adapter faster-whisper --model small --audio-dir ~/asr-spike-audio --subdir human
```

Optionally repeat with `--model medium`. The first run downloads the model from the Hugging Face hub (no audio is sent). Results land in `projects/agentic-math-tutor/tests/spike/asr/out/` (gitignored): pass or fail per item, error class, timing. The harness does not write transcripts of human speech. Expect the verdict line to say NOT DECISIVE (one speaker, under 60 utterances); read the per-class numbers as a rough signal only.

## Afterwards

1. Tell the architect (or note in `human_directives.md`) the primary and one-edit match rates and any item you said differently from the script, so ADR-0006 can record an indicative result.
2. Delete the recordings: `rm -r ~/asr-spike-audio` (this also removes the TTS dry run, which can be regenerated with `asr_spike.py tts`). The audio is yours alone and never goes into the repo, a commit, a cloud sync folder or a chat.
