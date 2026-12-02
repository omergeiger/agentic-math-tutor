#!/usr/bin/env python3
"""ASR spike harness (Architecture phase). See README.md.

Subcommands
  selftest                      oracle check: normalize(spoken_text_he) == reference for every item (no audio, no ASR)
  score-csv --csv F             score a transcript CSV (id,hyp,speaker,source), e.g. from webspeech_probe.html
  mock                          scorer check with the mock adapter (injects errors; no audio)
  tts [--audio-dir D]           generate synthetic audio with macOS `say -v Carmit` into D (outside the repo)
  run --adapter A --audio-dir D [--model M] [--source tts|human]
                                transcribe every manifest file in D with adapter A and score it
Adapters: mock, faster-whisper. (The browser Web Speech API candidate C1 cannot read files; see README.)

Privacy: the audio folder must be outside the repository (enforced); audio is read into memory, not
copied or written elsewhere; per-item output never includes transcripts of human speech.
"""
import argparse, io, json, os, subprocess, sys, time
import yaml
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[4]  # git root
DEFAULT_AUDIO = Path.home() / "asr-spike-audio"
AUDIO_EXT = {".aiff", ".aif", ".wav", ".mp3", ".m4a", ".flac", ".ogg", ".opus", ".webm", ".caf"}
sys.path.insert(0, str(HERE))
from normalizer import normalize, canonical  # noqa: E402
from score import score_item, summarize, BAR  # noqa: E402


def load_items():
    return yaml.safe_load(open(HERE / "expressions.yaml", encoding="utf-8"))["items"]


def assert_outside_repo(p):
    p = Path(p).expanduser().resolve()
    if p == REPO or REPO in p.parents:
        sys.exit(f"REFUSED: audio folder {p} is inside the repository. Use a folder outside it (default {DEFAULT_AUDIO}).")
    return p


def repo_audio_files():
    skip = {".venv", ".git", "node_modules"}
    found = []
    for root, dirs, files in os.walk(REPO):
        dirs[:] = [d for d in dirs if d not in skip]
        found += [os.path.join(root, f) for f in files if Path(f).suffix.lower() in AUDIO_EXT]
    return found


# ---------------------------------------------------------------- adapters
class MockAdapter:
    """Returns the spoken text, with deterministic injected errors on every 5th item (scorer unit test)."""
    name = "mock"
    def __init__(self):
        self.n = 0
    def transcribe(self, audio_bytes, item):
        self.n += 1
        t = item["spoken_text_he"]
        if self.n % 5 == 0:
            t = t.replace("שלוש", "שבע").replace("ועוד", "פחות")
        return t


def decode_pcm16k(audio_bytes):
    """Decode any container to mono 16 kHz float32 via an ffmpeg pipe (stdin to stdout); nothing touches disk.
    (faster-whisper's own decode_audio failed here: PyAV version mismatch, see README.)"""
    import numpy as np
    p = subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-i", "pipe:0", "-f", "s16le", "-ac", "1",
                        "-ar", "16000", "pipe:1"], input=audio_bytes, capture_output=True, check=True)
    return np.frombuffer(p.stdout, np.int16).astype(np.float32) / 32768.0


class FasterWhisperAdapter:
    def __init__(self, model="small"):
        from faster_whisper import WhisperModel
        self.name = f"faster-whisper-{model}"
        self.model = WhisperModel(model, device="cpu", compute_type="int8")
    def transcribe(self, audio_bytes, item):
        audio = decode_pcm16k(audio_bytes)  # in memory only
        segs, _ = self.model.transcribe(audio, language="he", beam_size=5, condition_on_previous_text=False)
        return " ".join(s.text.strip() for s in segs)


def get_adapter(name, model):
    if name == "mock":
        return MockAdapter()
    if name == "faster-whisper":
        return FasterWhisperAdapter(model)
    sys.exit(f"unknown adapter {name}")


# ---------------------------------------------------------------- commands
def cmd_selftest(_):
    items = load_items()
    bad = [(i["id"], normalize(i["spoken_text_he"]), canonical(i["reference_expr"]))
           for i in items if normalize(i["spoken_text_he"]) != canonical(i["reference_expr"])]
    from collections import Counter
    classes = Counter(i["cls"] for i in items)
    print(f"items: {len(items)}; per class: {dict(classes)}")
    print(f"normalizer oracle mismatches: {len(bad)}")
    for b in bad:
        print("  MISMATCH", b)
    return 1 if bad or len(items) < 60 or min(classes.values()) < 5 else 0


def cmd_tts(a):
    d = assert_outside_repo(a.audio_dir) / "tts-dryrun"
    d.mkdir(parents=True, exist_ok=True)
    voices = subprocess.run(["say", "-v", "?"], capture_output=True, text=True).stdout
    if "he_IL" not in voices:
        sys.exit("No Hebrew macOS voice (he_IL) installed; TTS dry run not possible. Install one in System Settings > Accessibility > Spoken Content.")
    voice = next(l.split()[0] for l in voices.splitlines() if "he_IL" in l)
    rows = []
    for rate, spk in ((None, "tts-normal"), (230, "tts-fast")):
        for it in load_items():
            f = d / f"{it['id']}__{spk}.aiff"
            cmd = ["say", "-v", voice, "-o", str(f)] + (["-r", str(rate)] if rate else []) + [it["spoken_text_he"]]
            subprocess.run(cmd, check=True)
            rows.append({"id": it["id"], "audio": f.name, "speaker": spk, "source": "tts"})
    json.dump({"voice": voice, "rows": rows}, open(d / "manifest.json", "w"), ensure_ascii=False, indent=1)
    print(f"voice {voice}; wrote {len(rows)} files to {d}")
    return 0


def cmd_run(a):
    items = {i["id"]: i for i in load_items()}
    adapter = get_adapter(a.adapter, a.model)
    rows = []
    if a.adapter == "mock" and not a.audio_dir:
        manifest = [{"id": k, "audio": None, "speaker": "mock", "source": "tts"} for k in items]
        base = None
    else:
        base = assert_outside_repo(a.audio_dir)
        sub = base / a.subdir
        manifest = json.load(open(sub / "manifest.json"))["rows"] if (sub / "manifest.json").exists() else None
        if manifest is None:
            sys.exit(f"{sub}/manifest.json missing; human recordings need a manifest with rows id,audio,speaker,source")
        base = sub
    before = len(repo_audio_files())
    results = []
    for m in manifest:
        it = items[m["id"]]
        data = (base / m["audio"]).read_bytes() if m["audio"] else b""
        t0 = time.time()
        hyp = adapter.transcribe(data, it)
        dt = time.time() - t0
        s = score_item(it, hyp)
        row = {**it, **s, "speaker": m["speaker"], "source": m["source"], "seconds": dt, "hyp_raw": hyp}
        results.append(row)
    after = len(repo_audio_files())
    summ = summarize(results)
    summ["adapter"] = adapter.name
    summ["mean_seconds_per_item"] = sum(r["seconds"] for r in results) / len(results)
    summ["audio_files_in_repo_before_after"] = [before, after]
    print(json.dumps(summ, ensure_ascii=False, indent=1))
    out = HERE / "out"
    out.mkdir(exist_ok=True)
    tag = f"{adapter.name}-{'tts' if summ['sources'] == ['tts'] else 'human'}"
    with open(out / f"{tag}.csv", "w", encoding="utf-8") as f:
        f.write("id,skill_id,cls,speaker,source,exact,one_edit,equivalent,error_class,seconds,canonical_hyp\n")
        for r in results:
            ch = r["canonical_hyp"] if r["source"] == "tts" else ""  # never write human-speech transcripts
            f.write(",".join(str(x) for x in [r["id"], r["skill_id"], r["cls"], r["speaker"], r["source"], r["exact"], r["one_edit"],
                                              r["equivalent"], r["error_class"], f"{r['seconds']:.2f}", '"' + ch.replace('"', "'") + '"']) + "\n")
    (out / f"{tag}.summary.json").write_text(json.dumps(summ, ensure_ascii=False, indent=1))
    print(f"wrote {out}/{tag}.csv and .summary.json (gitignored)")
    if before != after:
        print("ERROR: audio file count in the repo changed during the run", file=sys.stderr)
        return 2
    return 0


def cmd_score_csv(a):
    """Score a transcript CSV (id,hyp,speaker,source) exported by webspeech_probe.html (candidate C1) or any
    other tool. Transcripts of human speech stay in that CSV (kept outside the repo); only pass/fail is written."""
    import csv
    items = {i["id"]: i for i in load_items()}
    src = assert_outside_repo(a.csv)
    results = []
    for r in csv.DictReader(open(src, encoding="utf-8")):
        it = items[r["id"]]
        s = score_item(it, r["hyp"])
        results.append({**it, **s, "speaker": r["speaker"], "source": r["source"], "seconds": 0.0, "hyp_raw": r["hyp"]})
    summ = summarize(results)
    summ["adapter"] = "csv:" + a.label
    print(json.dumps({k: v for k, v in summ.items() if not k.startswith("by_")}, ensure_ascii=False, indent=1))
    return 0


def main():
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    sp.add_parser("selftest")
    t = sp.add_parser("tts"); t.add_argument("--audio-dir", default=str(DEFAULT_AUDIO))
    r = sp.add_parser("run")
    r.add_argument("--adapter", required=True)
    r.add_argument("--audio-dir"); r.add_argument("--subdir", default="tts-dryrun")
    r.add_argument("--model", default="small")
    sp.add_parser("mock")
    c = sp.add_parser("score-csv"); c.add_argument("--csv", required=True); c.add_argument("--label", default="web-speech-api")
    a = ap.parse_args()
    if a.cmd == "mock":
        a.adapter, a.audio_dir, a.model, a.subdir = "mock", None, "", ""
        return cmd_run(a)
    return {"selftest": cmd_selftest, "tts": cmd_tts, "run": cmd_run, "score-csv": cmd_score_csv}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
