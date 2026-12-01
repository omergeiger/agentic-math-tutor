# Feasibility Notes (architect, PRD phase)

Status: input to the PRD and to the Architecture phase. Not an ADR. Nothing here is measured yet; all numbers are suggestions to be confirmed by the spike or by a prototype. Inputs: `docs/PRD.md` v0.1, `curriculum/v0.1/skill-map.yaml`, `loop-plugin:minors-privacy`, `loop-plugin:hebrew-math-rtl`.

## 1. Hebrew ASR spike plan (runs in the Architecture phase)

### 1.1 Goal and decision

Decide whether push-to-talk voice (US-09) stays in the MVP. Output is a spike report plus the voice ADR.

- Pass bar (PRD OQ-04 option a): the math expression is correct on at least 80 percent of the spike set, with the confirm-before-send step in place.
- If the bar is missed by every tested candidate: AC-09.5 applies. The PM moves US-09 to Next with a change-log entry, DS-8 becomes "voice is Next", and the voice ADR records the deferral and the numbers. Live voice (OQ-05) stays out regardless.
- If a candidate passes: the voice ADR names it, records its data handling (PR-4, PR-6) and sets the AC-09.2 threshold from the measured result.

### 1.2 Candidates (free only)

Paid managed ASR is not approved (OQ-03), so no paid service is tested. Listing a paid option in the report is allowed for context only.

| ID | Candidate | Runs where | Audio leaves the machine? | Notes |
| --- | --- | --- | --- | --- |
| C1 | Browser Web Speech API (`SpeechRecognition`, `lang="he-IL"`) | Chrome/Edge; Safari partial; Firefox unsupported | Usually yes: Chrome sends audio to Google, Safari to Apple. Retention and training terms are not under our control | Free, zero setup, but fails PR-4 "no retention where available" unless the browser's terms are shown acceptable. Cannot read a file; the harness must play audio into the microphone (loopback or speaker) |
| C2 | Local Whisper via `faster-whisper` or `whisper.cpp`, multilingual model, sizes small and medium (large-v3 if the laptop copes) | Presenter laptop, CPU or Apple Silicon | No | Best privacy fit: audio stays in memory on the laptop. Latency depends on model size |
| C3 | Local Whisper with a Hebrew fine-tune (community models such as ivrit.ai exist; availability and license to be verified at spike time) | Same as C2 | No | Only if license permits demo use. Skip and record as "not tested" if the license is unclear |

Not tested: any hosted paid ASR. Decision on that stays with the human (OQ-03).

### 1.3 Spike set

- Source: spoken Hebrew math expressions drawn from the demo skill subset. The subset itself is open (OQ-09). The PRD recommends a thin slice across all three grades, for example linear equations, functions and slope, angles. Until the learning-designer fixes the list, the spike draws from these skill IDs in `skill-map.yaml`: `alg-7-linear-eq-1var`, `alg-7-collect-like-terms`, `alg-7-coordinate-plane`, `num-7-add-sub-integers`, `num-7-rational-fractions`, `alg-8-linear-function`, `geo-7-angles-basic`, `geo-7-triangle-angle-sum`, `geo-8-pythagoras`. Swap in the final subset when it exists.
- Size: at least 60 utterances (about 7 per skill), each with a written reference expression. At n = 60, 80 percent has a 95 percent interval of roughly plus or minus 10 points, which is enough for a go/no-go but not for fine ranking of candidates.
- Coverage per utterance class (at least 5 each): signed integers ("מינוס שלוש ועוד ארבע"), linear equations ("שני איקס ועוד שלוש שווה שבע"), fractions ("שלוש חמישיות", "חצי"), powers ("איקס בריבוע"), slope or function forms ("וואי שווה שניים איקס מינוס אחת"), angle statements ("זווית אלפא שווה שישים מעלות"), and Latin variable names said in Hebrew ("איקס", "וואי", "אי").
- Speaker variation: at least 3 adult speakers, mixed genders if possible, normal speed plus a few deliberately fast ones. Both a quiet room and one realistic classroom-level background noise take.
- Each item is stored as a row: `id`, `skill_id`, `class`, `reference_expr` (canonical form, see 1.5), `spoken_text_he` (what the speaker reads), `audio_file`, `speaker_code`.

### 1.4 Recordings and TTS dry-run

- Real spike audio is recorded by adults only. Never by students, never by minors, and no student audio is used in any test (minors-privacy rules 5 and 8).
- Storage: a local folder outside the repo, for example `~/asr-spike-audio/` (final path is a human input). Never committed, never uploaded to a cloud drive, never sent to a hosted service. The repo `.gitignore` must not be the only protection; the harness refuses to read a path inside the repo tree.
- Cleanup: the folder is deleted when the spike report is accepted. The report keeps only numbers and per-item pass/fail (no audio, no free-text transcripts beyond the synthetic reference expressions, which are not personal data).
- Dry-run on TTS: before humans record, generate audio from `spoken_text_he` with a free local TTS (for example macOS `say` with a Hebrew voice if installed, or an open-source Hebrew TTS) and run the whole harness on it. Purpose: prove the pipeline, normalizer and scoring work end to end. TTS results are reported separately and never count toward the pass bar, because synthetic voices are cleaner than real speech and would inflate accuracy.
- Caveat to state in the report: adult voices are easier than 12-15-year-old voices (higher pitch, voice changes, less careful diction). A pass is therefore an optimistic estimate. No child recordings will be taken to correct this; the report records it as a residual risk for the human (links to OQ-06).

### 1.5 Harness design

A small offline script in a `spike/asr/` folder (written in the Architecture phase, not now), with no network access except where C1 requires a browser.

```
manifest.csv (id, reference_expr, audio_path, ...)
   -> adapter per candidate: transcribe(audio_path) -> hebrew_text   (C2, C3 in-process; C1 via a tiny local page that plays the file to the mic and captures the result)
   -> spoken_math_normalizer(hebrew_text) -> canonical_expr
   -> scorer(canonical_expr, reference_expr) -> pass/fail + error class
   -> report (CSV + markdown summary), timing per item
```

- Audio is read from the external folder into memory, never copied or written elsewhere. Temp files are disabled in the adapters (pipe or in-memory buffer). A test asserts that no new audio file appears outside the source folder after a run.
- Adapters share one interface so a candidate can be added without changing the scorer. A mock adapter returns the reference text with injected errors to unit-test the scorer.
- Timing is captured per item (audio length, transcription wall time, real-time factor) to feed section 3.

Spoken-math normalization (shared by all candidates, and later the basis of the production normalizer so spike results transfer):

1. Unicode and text cleanup: strip niqqud and punctuation, normalize final letters and quotes, collapse whitespace, map Hebrew-Indic and Arabic-Indic digits to ASCII.
2. Number words to digits: Hebrew cardinals and feminine/masculine forms ("שלוש", "שלושה", "עשרים ושתיים"), decimals ("נקודה"), fractions ("שלוש חמישיות" to `3/5`, "חצי" to `1/2`).
3. Operator and relation lexicon: ועוד to `+`, מינוס/פחות to `-`, כפול to `*`, חלקי to `/`, שווה to `=`, גדול מ to `>`, קטן מ to `<`, בריבוע to `^2`, בשלישית to `^3`, סוגריים open/close.
4. Variable lexicon: איקס/אקס to `x`, וואי to `y`, זד to `z`, אלפא to `α` or `alpha`, Latin letters spoken or returned directly. A Latin letter returned by the ASR is accepted as is.
5. Emit a canonical string: no spaces, `*` explicit, lowercase variables, implicit multiplication made explicit (`2x` to `2*x`).

Scoring:

- Primary metric (decides the bar): exact-match of the canonical expression string against the reference canonical string, first pass, with no human edit. This is a strict reading of "correct with confirm-before-send": the student sees the transcript, but the bar is measured on what the student would see before any correction. A simulated "one-edit" metric (the transcript becomes correct after changing at most one token) is reported as a secondary figure, so the human can see the benefit of the confirm step.
- Lenient metric (secondary): algebraic equivalence after parsing (for example `3+2*x=7` equals `2*x+3=7`), reported separately. Not used for the bar, because the tutor must quote what the student said.
- Diagnostics: Hebrew WER on `spoken_text_he`, error class per failure (number word, operator, variable name, negative sign, fraction structure, Hebrew/Latin mix-up), per-skill and per-speaker breakdown.
- Pass rule per candidate: primary metric at least 0.80 on the real (non-TTS) set. A candidate that fails on one speaker only is flagged, not auto-failed.
- A candidate is ranked only after its privacy handling is acceptable; a candidate that passes accuracy but sends audio to a third party is a recommendation to the human, not a silent choice.

### 1.6 Privacy constraints for the spike and the later feature

Per `loop-plugin:minors-privacy` rules 5, 6, 7, 8:

- No student audio ever, in the spike or in any test. Adult, synthetic content only.
- Audio held in memory for transcription and discarded; never written to disk by the product, logs or analytics. AC-09.3 is checked by a QA test (no audio file created, network calls limited to the approved endpoint; for C2/C3 there are none).
- Logs carry only event types, durations and candidate ID, never the transcript.
- C1 sends audio to the browser vendor. It may be used in the spike (adult synthetic audio) but it can be chosen for the product only after an ADR records the vendor terms and the human accepts them (PR-6). Recommendation: prefer C2 or C3 for the product even at somewhat lower accuracy, because local processing satisfies PR-4 by construction.
- Transcripts follow rule 1: kept in session memory only and shown for confirmation before being sent.
- Legal judgment on voice data of minors stays a human decision (OQ-06).

### 1.7 Effort and schedule

About 1.5 days: half a day for the harness and TTS dry-run, half a day for recording and the full run, half a day for the report and the voice ADR. Start in the first Architecture cycle so the PRD revision (AC-09.5) can land before Build.

### 1.8 Human inputs needed for the spike

- H1. Who records (at least 3 adults, mixed genders if possible) and when. Undecided.
- H2. Where recordings are kept: a local folder outside the repo. Path undecided (suggestion `~/asr-spike-audio/`, deleted after the report is accepted).
- H3. Confirmation that the primary metric is first-pass exact match (recommended), or that "after one correction" counts.
- H4. Final demo skill subset (OQ-09), so the spike set matches it.
- H5. Whether Web Speech API may be used even for the spike, given that it sends adult recordings to a browser vendor. Recommendation: yes, because the audio is adult and synthetic content, but the human decides.

## 2. RTL and mixed Hebrew-math rendering feasibility

Verdict: feasible with standard web tools; no new technology needed. Risk is in the details, so a rendering spike on day one of Build (R-1) is worth the time.

### 2.1 Approach

- Math engine: KaTeX (free, MIT, fast, synchronous render, small bundle, works offline) as the default. MathJax is the fallback if a needed construct is missing (KaTeX supports fractions, powers, roots, inequalities, systems via `cases`/`aligned`, which covers the demo subset). Decision belongs to the stack ADR.
- Direction: `dir="rtl"` on the Hebrew chat container and each bubble (set from the session language, not from the first character), `dir="ltr"` for English. Matches rendering rule 1.
- Isolation: every expression is rendered by KaTeX inside a wrapper with `dir="ltr"` and `unicode-bidi: isolate` (inline: `<bdi dir="ltr">` or `<span class="math" dir="ltr">`; display: a block with `dir="ltr"`, centered). This keeps operators, minus signs, parentheses and digits from reordering (rules 2 to 4).
- Tutor output contract: the LLM emits math only in delimiters (for example `$...$` and `$$...$$`) and never in raw Unicode text. The renderer splits message text into text and math segments before any bidi processing, so the model cannot cause reordering by itself. A post-check rejects or repairs unbalanced delimiters.
- Sentence-final punctuation (rule 5): put the period after a math span outside the isolate; in RTL context it then lands on the correct visual side. A QA snapshot guards this, since it is the classic failure.
- No-break (rule 8): `white-space: nowrap` on inline math wrappers, with an overflow escape for very long expressions (horizontal scroll inside the math span on narrow widths).
- Student input: a text input with `dir="auto"`, plus a rendered preview (rule 6). The parser works on the logical character order, not the visual one.
- Artifacts (rule 7): coordinate systems, number lines and axis labels are forced `dir="ltr"` (no mirroring); Hebrew captions and instructions are RTL. Artifact iframes or components receive `lang` and `dir` as inputs and the glossary term strings as data.
- Fonts: bundle KaTeX fonts and one open Hebrew font (for example Heebo or Assistant, OFL license) so there are no fallback boxes on any laptop and the demo works offline (rule 9). Test on the actual demo browser.

### 2.2 Risks

| Risk | Why | Mitigation |
| --- | --- | --- |
| Minus sign and operators flip at a Hebrew/Latin boundary | Bidi algorithm treats neutral characters by context | All math inside isolated LTR spans; never raw math in text; snapshot test with `-5`, `3-x`, `x<-2` |
| Sentence-final period lands on the wrong side after a formula | Neutral character after an LTR run in RTL paragraph | Punctuation outside the isolate; QA fixture for every message position (start, middle, end) |
| LLM emits math as plain text or malformed LaTeX | Models mix Hebrew and LaTeX unpredictably | Prompt contract, delimiter parser, validation, fallback to showing the plain text of the expression in a `<code dir="ltr">` span rather than raw LaTeX |
| Hebrew text inside math (labels like "זווית ABC", `\text{}` with Hebrew) | KaTeX handles `\text` Hebrew inconsistently regarding direction | Avoid Hebrew inside math; put Hebrew labels outside the formula; geometry labels use Latin letters (as in Israeli textbooks) |
| Streaming tokens show half-formed math | Delimiters arrive in pieces | Render text segments incrementally and a math segment only once its closing delimiter arrives |
| Artifact libraries (graphing, SVG) mirror under RTL | Inherited `direction` | Force `dir="ltr"` on the plotting layer, assert in template tests (AC-08.3) |
| Copy/paste and screen readers read formulas wrongly in RTL | KaTeX MathML output with RTL | Keep the MathML output enabled; NFR-3 full audit is Next |
| Teacher-view tables mix IDs and Hebrew names | Same bidi issues | Same isolation rules; catalog IDs in `<bdi dir="ltr">` |

### 2.3 Effort

About 1 day for the rendering component and the fixture-based visual tests (checklist in `hebrew-math-rtl`), plus ongoing QA. Suggested early check: a throwaway page with 30 fixtures run in Chrome and Safari before the chat UI is built.

## 3. Suggested latency targets (for the PRD)

The PRD currently has one number: first visible token within 10 s (AC-01.1, NFR-2). That is a ceiling, not a good demo experience. Suggested targets, to replace or sit beside it:

| Metric | Suggested target | Hard ceiling | Notes |
| --- | --- | --- | --- |
| Time to first visible tutor token (text, streaming) | p50 at most 2 s, p95 at most 4 s | 10 s (keep AC-01.1 as the failure line) | Requires streaming responses; a "tutor is thinking" indicator within 200 ms |
| Full short tutor turn (about 60 to 100 Hebrew words) | at most 8 s p50 | 15 s | Socratic turns are short by design, which helps |
| Artifact render after the tutor decides to insert it | under 2 s (existing NFR-2) | 4 s | Client-side templates, no network except the LLM turn |
| Voice, release button to transcript shown (local Whisper C2/C3) | p50 at most 3 s for a 5 s utterance, p95 at most 6 s | 10 s | Depends on model size; the spike measures it and may force a smaller model |
| Voice, release button to transcript shown (Web Speech C1) | p50 at most 1.5 s | 5 s | Network dependent |
| Voice round trip, release button to first tutor token | p50 at most 6 s, p95 at most 10 s | 15 s | Equals transcript time plus the confirm tap (human time, excluded) plus text first-token time. The confirm step is human time and is not counted |
| Teacher view load | under 1 s | 3 s | Reads pre-generated synthetic session data |
| Scripted or mock provider fallback turn | under 1 s | 2 s | Used when the network or model service fails (AC-14.2) |

Caveats:

- None of these are measured. They are targets set from typical hosted-LLM streaming behavior and typical local Whisper speeds, and must be validated in the first prototype with the real provider, on the demo laptop and the demo network.
- First-token time depends on the provider, the model tier, prompt size (curriculum and glossary injected as data make prompts larger), cold starts and the venue network. A smaller or faster model tier may trade pedagogy quality for speed; the stack ADR should set this deliberately (OQ-01).
- Hebrew uses more tokens than English, so full-turn time is longer for the same content.
- Local Whisper speed varies widely by hardware (Apple Silicon versus an older Intel laptop) and model size; the spike must run on the actual demo laptop. A larger model that is accurate but takes 10 s per utterance would fail the experience even if it passes the accuracy bar.
- Tool use (artifact insertion, diagnostic and planning agent calls) adds sequential model calls. The architecture should run diagnosis and planning off the critical path (after the first token or in parallel) to protect the targets.
- p50/p95 need a sample; for a demo the practical test is "20 scripted turns on the demo setup, report median and worst".

## Summary of numbers suggested

- ASR bar: at least 80 percent first-pass exact-match on at least 60 real adult utterances (at least 3 speakers); TTS results do not count.
- First token: p50 at most 2 s, p95 at most 4 s, ceiling 10 s.
- Voice: transcript at most 3 s p50 (local), round trip to first tutor token at most 6 s p50.
- Spike effort 1.5 days, rendering spike 1 day.
