## Standing Directives

D1. Scope follows `projects/agentic-math-tutor/docs/brainstorm-summary.md` (copied from the brainstorm). Arabic, native apps and educator content tools are out of the MVP. Live voice conversation is a nice-to-have the team may defer (record the call in an ADR). Push-to-talk voice is a nice-to-have for the MVP, not a must (see OQ-16/OQ-22 in Answers): it never blocks other work.
D2. No persistent personal data about minors. Keep only anonymized, aggregated signals. Never store or log voice audio. Apply `loop-plugin:minors-privacy`.
D3. The curriculum is versioned data under `curriculum/`, aligned with the MoE grades 7-9 curriculum, never hardcoded into prompts. Hebrew math terms must match the glossary.
D4. By default the tutor follows `loop-plugin:escalation-ladder` and D9 and does not lead with a full solution. Exception, worked-example mode: if the student explicitly says they learn best from worked examples (see a solved problem, then try a similar one), the tutor may teach that way for the rest of the session. Where this differs from `loop-plugin:escalation-ladder` or D9, this directive wins.
  - Trigger: only an explicit statement about how the student likes to learn. A request for the answer to the current problem ("just tell me") is a `help_request` under the ladder, not this preference. The tutor does not infer the preference from struggle.
  - Practice: after each worked example the student attempts an equal or easier question on the same principle themselves (this is D9's check after success). On that question the tutor uses the ladder from rung 1 and does not show its full solution before rung 4.
  - Return to the ladder: if the student does not succeed on the follow-up questions, the tutor returns to the ladder for the next problem. The behavioral signal and threshold are set by the learning-designer in `docs/pedagogy/*`.
  - Logging: the stated preference, the switch into the mode and any return to the ladder (with its triggering signal) are logged as session-scoped events with no message content, and appear in the teacher view's teaching path (D5).
  - QA: does not fail a worked example given in this mode. It checks that the mode started from an explicit stated preference, that every worked example is followed by a student attempt, and that the events are logged.
D5. The demo uses synthetic personas only and includes the teacher view: session summary, detected misconceptions, and the teaching path taken (with ladder escalations).
D6. Anything that needs real student data, a paid service (LLM API, speech recognition, hosting) or a legal/privacy judgment goes to Open Questions for the human's decision. Until answered, use free/local stand-ins or mocks and keep going.
D7. Phase gates: the PRD gate is delegated to the team (see O10; the `APPROVE: PRD` line below is a standing advance approval, valid only once O10's exit criteria are met). The Architecture gate stays human: advance out of Architecture only after a line `APPROVE: Architecture` appears in this file. Until then, refine the current phase.
D8. Each cycle delivers one concrete, reviewable step.
D9. Escalation ladder, step 3 (easier question) has two uses. Where `loop-plugin:escalation-ladder` differs, this directive wins.
  - Stepping stone (optional): when the guided walkthrough is not working, the tutor may pose an easier question on the same principle, then return to the original problem. The tutor decides from context; the choice and its reason are logged for the teacher view.
  - Check after success (required): after every solve, guided or not, and after a full solution, the tutor asks an easier or equal question to confirm the idea stuck.
  - The full solution stays the last resort, only after the walkthrough (and the stepping stone, if used) has failed, except in worked-example mode (D4). QA must not fail the tutor for using or skipping the stepping stone; it checks that the choice is logged and that the post-success check always happens.
D10. Grade 8 curriculum reference: `projects/agentic-math-tutor/docs/references/israeli_8th_grade_math_curriculum_specification_for_ai_course_builder.md`. Use it as the primary reference for grade 8 skills, Hebrew terms, track differences, common student errors, pacing and scope.
  - Provenance: a secondary summary written for an AI course builder, not an official MoE document. Mark what it supports as `source: grade8-spec` (with the topic number, e.g. `grade8-spec 2.1`), not as MoE-verified. Where it conflicts with an MoE document already read (e.g. the roots/Pythagoras check in skill map v0.2), the MoE document wins; list the conflict in Open Questions.
  - Known differences to reconcile, not silently adopt: it uses four domains (adds uncertainty: statistics and probability) where the skill map and PRD use three; its tracks are A/B/C (excellence, standard, basic), relevant to OQ-12; it covers grade 8 only, so grades 7 and 9 stay unverified.
  - Its section 5 rules (RTL/LTR formatting, Latin vertex labels, grade 8 scope limits, distractors mapped to common errors) apply alongside `loop-plugin:hebrew-math-rtl` and `loop-plugin:artifact-template-spec`. Its section 2 common errors feed the misconception catalog. Its section 4 grading rubrics are reference only; the tutor does not grade students.
  - Timing: apply it now. During the PRD phase, map it onto skill map v0.3, the glossary and the misconception catalog for grade 8, and report the gaps and conflicts (see O10).
D11. UI wireframes. The PRD states the UI requirements at the level of screens and constraints (student chat with in-chat artifacts and voice input, language and direction switch, persona picker for the demo, teacher view, error and fallback states, projector legibility at 1280x720), and requires wireframes before Build. The architect owns `docs/ui/wireframes.md` as an Architecture-phase deliverable, with the learning-designer reviewing the teacher view and the student flow on the escalation ladder.
  - Content: one wireframe per screen and key state (low fidelity: ASCII or inline SVG/HTML, no design tool needed), in Hebrew RTL with an English LTR variant for at least the chat screen, showing where formulas, artifacts, the ladder path and the misconception list sit.
  - Each wireframe cites the user stories and ACs it serves (e.g. US-10, AC-03.x, AC-14.3) and follows `loop-plugin:hebrew-math-rtl`.
  - Exit: Architecture is not ready for `APPROVE: Architecture` until the wireframes exist and are reviewed.

D12. Industry-standard agentic development toolset. This project also practices a full, professional agentic development setup. Beyond observability (see Answers), the team identifies the tools a production team would expect and adopts them where they serve the project.
  - Candidate areas (the architect and devops-engineer pick and justify): CI and branch checks, linting, formatting and type checking, pre-commit hooks, unit, integration and end-to-end tests with coverage, LLM evals and prompt/config versioning, observability and LLM tracing, dependency and secret scanning, error tracking, structured logging, feature flags and config management, reproducible environments, release notes and changelog, issue and decision tracking (ADRs).
  - Prefer free tiers, open-source and simple local solutions that meet the need. Recommend more elaborate or paid services only where justified, with the reason, the cost and a free fallback.
  - Record the chosen toolset in an ADR and a table in `docs/toolset.md` (area, tool, free or paid, status: adopted, proposed, pending human). Anything paid or needing an account is a D6 item: write the setup steps for the human in `deploy/` and list it in Open Questions; carry on without it.
  - Every tool follows D2 and PR-5: no message content, prompts, transcripts or PII leave the machine or enter logs, traces or third-party services.
  - Scale to the phase: decide the toolset in Architecture, set it up early in Build (CI in the first or second Build cycle), and do not let tooling crowd out the MVP stories.

## Cycle Overrides

<!-- One-off instructions, numbered O1, O2, ...; supersede consensus Next Action. Remove when satisfied. -->
<!-- Phase approvals go here or under Answers, e.g.: APPROVE: PRD -->

APPROVE: PRD

APPROVE: Architecture

O11. Build cycle 1 (given 2026-12-04). Architecture is approved by the human (Answers, 2026-12-04). Do these in the first Build cycle, before or alongside the first vertical slice:
  (a) devops-engineer: write the local check tooling per ADR-0009 and the OQ-29 (c) answer: `Makefile` (`setup`, `check`, `test`, `demo`), pre-commit config with gitleaks, and the CI workflow plus Dependabot config under `projects/agentic-math-tutor/deploy/ci/` (ready to install later, not wired to GitHub).
  (b) architect: write `tests/spike/asr/RECORDING.md`: a short recording script from the 71-expression list and instructions for the human, target folder `~/asr-spike-audio/` (outside the repo, never committed; one speaker, indicative only).
  (c) architect: bring the ADRs in line with the 2026-12-04 answers: set ADR-0002, 0005, 0006, 0007, 0008, 0009 and 0011 to Accepted (human, 2026-12-04); ADR-0003 stays Proposed pending OQ-06 and ADR-0010 stays Proposed pending Q-TERMS, both with the demo design accepted; close Q-E in ADR-0007 with the OQ-31 answer; record in ADR-0006 that voice is Next for the MVP build; update the ADR index.
  (d) Then the first vertical slice as planned in consensus (rendering fixture spike R-1, then the chat shell with RTL rendering), with QA the same cycle. Every slice runs `make check` before it is marked done.


## Answers

<!-- Responses to Open Questions from consensus.md. -->

Answers to PRD v0.1 open questions (given 2026-11-28):

- Accept the recommendations for OQ-01 to OQ-11 exactly as written in PRD v0.1, except the timing of the ASR spike in OQ-04 (see below).
- OQ-01 budget cap (updated 2026-12-01): $30 for the whole demo period (Build checks, rehearsals and the demo), option (b).
  - Mock first: build and test everything possible on the mock provider. Introduce the real model only when a slice cannot be verified on the mock (real-model compliance, latency AC-01.4, DS-10), and keep the mock as the test default and the offline fallback.
  - Model: prefer Claude Sonnet 5.5 (`claude-sonnet-5-5`). Switch to Claude Opus 5.5 (`claude-opus-5-5`) only if a comparison shows it is significantly better on the pedagogy and Hebrew evals; the team defines "significantly" before running the comparison.
  - Experiment log: record every real-model experiment, including the model comparison, in `tests/reports/model-experiments.md`: date, model, effort and settings, prompt and config version, personas and scenarios, metrics, cost, conclusion. Raw transcripts stay synthetic-persona only.
  - Budget guard: track cumulative spend in the experiment log; keep at least $8 in reserve for rehearsal and the demo; stop real-model calls and raise an Open Question before the cap would be exceeded.
  - Data handling: the architect records Anthropic's API data-handling terms in an ADR before the first real call (PR-6).
- OQ-23 / DS-10 (given 2026-12-01): option (c). Persona scenarios run on the mock provider; only the teacher's free try uses the real model (Sonnet 5.5 per OQ-01), capped at one session per demo run.
  - The switch between scripted and live replies is clearly labeled in the UI (AC-20.2). If the network or the model fails, the free try falls back to bank problems (AC-14.4).
  - Build validates the real model on unscripted teacher-style input (Hebrew, off-bank problems, attempts to get the answer) within the OQ-01 budget, logged in `tests/reports/model-experiments.md`.
- OQ-16 / OQ-22 voice (given 2026-12-01): option (b). Voice moves out of the MVP must-haves to a nice-to-have (AC-09.5): the MVP is typed input. Do not block any other work on voice, and record the decision in the voice ADR.
  - The team may continue the ASR spike at low priority (free, local candidates only) and keep the voice design in the ADR, so voice can be added later if it proves good enough.
  - Recordings: the human can record the spike list themselves (one adult speaker only), when available. The team prepares a short recording script (from the 71-expression list) and instructions in `tests/spike/asr/RECORDING.md`, with the target folder `~/asr-spike-audio/` (outside the repo, never committed). One speaker does not meet the 3-speaker pass bar: treat the result as indicative, not a pass. No other recorders will be named for now.
- OQ-20 content review (given 2026-12-01): option (b). The human reviews the demo content themselves; a spot check by a practicing teacher is a nice-to-have extra and never blocks.
  - Scope: the demo subset only: the 8 demo skills, their problem-bank items and answer keys, the glossary terms they use (guessed terms marked), the misconceptions shown in the teacher view, persona script wording, and the MoE vs grade8-spec conflicts C1-C10.
  - The team prepares a review packet in `docs/review/content-review-packet.md` once Build has stabilized the demo content: one row per item with a tick box, the source, and a place for corrections. Raise it in Open Questions when ready.
  - Labels: an item confirmed by the human is marked `verified: human` (not MoE-verified); a teacher spot check, if one happens, is recorded separately as `verified: teacher`. Unreviewed items stay labeled unverified in the UI (AC-10.9, AC-23.7).
  - Web Speech API (OQ-21): no for now, local Whisper only, while voice is a nice-to-have. Revisit only if voice returns to the MVP.
- OQ-02 hosting (given 2026-12-01): option (a). The MVP demo runs locally on the teacher's laptop or a projected screen; no hosting, paid or free, for the MVP. The real model is called only for the free try (OQ-23).
  - The devops-engineer writes a short hosting plan in `deploy/HOSTING_PLAN.md`, listed as "proposed" in `docs/toolset.md` (D12), for a free-tier link if the staff later ask to try it themselves. It must cover: a usage and spend cap, an access code, a cutoff date, a cold-start warning, and how real-student use is prevented until OQ-06 is settled. Do not deploy it without the human's approval.
- OQ-06 privacy law (given 2026-12-01): option (a). The MVP stays demo-only with synthetic personas; a legal review is a gate before any real-student use (pilot, class or public), not a gate on the MVP. The team draws no legal conclusions.
  - The architect writes `docs/privacy-design-summary.md` for a future legal reviewer: what data exists and where (in memory, logs, traces, aggregates), what never exists (accounts, persistence, content in logs), the third parties that would receive student content (LLM provider, any ASR) and their data-handling terms, retention and deletion, the minimum group size, and the questions a reviewer must answer before real-student use. Plain language, two to three pages, linked from ADR-0003.
- Working assumptions confirmed (given 2026-12-01): the team's assumptions are accepted as decisions, no longer "assumed": OQ-12 (three tracks: basic, standard, advanced), OQ-13 (grade 7 roots intro, outside the demo subset), OQ-14 (first-pass exact match), OQ-17 (stack S1), OQ-18 (three MoE domains plus a statistics-probability strand), OQ-19 (defer), OQ-25 (ASCII math typing syntax, open to change in the human's content review), Q-C (artifact row in the teacher view: template name and result only), Q-D (no presenter rung toggle), and the 8-skill grade 8 demo subset (open to change in the content review). Exceptions:
  - OQ-15 narrowed: the browser Web Speech API may be tested in the spike on computer-generated (TTS) audio only. The human's own recordings go through local Whisper only, never to a browser vendor.
  - OQ-24: (a) + (d). A page reload or tab close ends the session (the session ID stays in browser memory only), and the UI shows the browser's leave-page warning before a reload or tab close during an active session. Aggregate minimum group size 10 is confirmed as the design default. For a future pilot with real students, record in `docs/privacy-design-summary.md` the planned change to tab-scoped resume with a short idle cutoff (sessionStorage ID, about 15 minutes), to be approved in the OQ-06 legal review; do not build it now.
- Observability (given 2026-12-01): use OpenTelemetry (or an equivalent the architect justifies in an ADR) for traces and metrics of tutor turns, model calls, ladder transitions and errors.
  - Privacy first: spans and metrics carry IDs, event types, timings, token counts and cost only, never message content, prompts, completions or transcripts (PR-5, D2). Turn off any GenAI content capture explicitly and test that it stays off.
  - Do not block on the human: start with a free local setup (console or file exporter, or a local collector/viewer such as Jaeger if free and local). A hosted backend (paid or needing an account) is a D6 item: keep a pending instruction for the human in `deploy/OBSERVABILITY_SETUP.md` and list it in Open Questions, then carry on without it.
- OQ-26 / OQ-27 (given 2026-12-02): hosted tracing and hosted error tracking: no. Local only (local exporters and structured events) through the demo.
- OQ-28 (given 2026-12-02): mock evals only until the budget guard (OQ-01) is built and tested; then live-model and model-graded evals within the OQ-01 budget, logged in `tests/reports/model-experiments.md`.
- OQ-31 (given 2026-12-02): (a) for the MVP: `alg-8-inequality-1var` uses the number-line template (the solution as a ray with an open or closed circle); the sign flip when multiplying or dividing by a negative is handled by the tutor's ladder questions. Remove the equation-balancer from that skill's mapping. Record (b), extending the equation-balancer to inequalities with an explicit sign-flip step, as a Next item.
- Hebrew UI strings (given 2026-12-02):
  - W8 free-try notice: "שיחת ניסיון - שום מידע לא נשמר" (replaces "סשן ניסיון, ללא שמירה"; use "שיחה" for session across the UI, not "סשן").
  - Network-error message (E1): replace "ההודעה שלכם נשמרה" with "ההודעה שלכם לא אבדה - נסו שוב", so it does not read as contradicting the no-saving notices. Check the other strings for the same wording.
- Wireframes v0.3 (given 2026-12-04): accepted as a whole (W1-W16). The learning-designer's proposed Hebrew strings are confirmed by the human and become `verified: human` in the string table:
  - Support-level names in the teacher view (F-7): Socratic "שאלות מכוונות"; guided walkthrough "הדרכה צעד אחר צעד"; easier question "שאלה קלה יותר"; check question "שאלת תרגול"; full worked solution "פתרון מלא".
  - Escalation reasons (F-9): `wrong_streak` "טעויות חוזרות באותו צעד"; `long_pause` "הפסקה ארוכה ללא פעולה"; `negative_reply` "תגובות קצרות או שליליות"; `help_request` "בקשת עזרה".
  - Check-question divider in the student chat (C-9): "עוד שאלה בנושא".
  - Worked-example mode badge, teacher view only (W15): "מצב דוגמאות פתורות".
- Architecture review, product-shaping ADRs (given 2026-12-04): accepted by the human as written.
  - ADR-0011 (teacher view): single-session view from the in-memory event record, no history or class overview in the MVP; the cross-session aggregate view stays designed-in and switched off.
  - ADR-0005 (RTL and math rendering): Option A, custom segmenter plus KaTeX; the fixture spike R-1 runs before any chat UI work.
  - ADR-0007 (artifact templates): Option A, all five templates targeted, Tier 1 (quick-quiz, number-line, function-grapher) first; a slipped Tier 2 template falls back to text only. Q-E is closed by the OQ-31 answer above (number line for inequalities); update the ADR text.
- Architecture review, infrastructure ADRs (given 2026-12-04): accepted by the human as written.
  - ADR-0003 (student model and privacy): accepted for the demo; formally stays Proposed until the OQ-06 legal review, which gates real-student use only.
  - ADR-0008 (hosting): local only, bound to 127.0.0.1, no LAN access.
  - ADR-0009 (toolset): accepted; GitHub-side items wait on OQ-29 (b).
  - ADR-0002 (agent topology and provider): accepted; mock provider only until the ADR-0010 gate holds.
  - ADR-0010 (data handling and budget): the $8 reserve is confirmed, live calls stop at $22 cumulative spend of the $30 cap. Real calls stay blocked until the human verifies T1-T5 (Q-TERMS).
  - ADR-0006 (voice): voice is Next for the MVP build; the spike may continue at low priority if the human records into `~/asr-spike-audio/` (indicative only, one speaker).
- OQ-29 (given 2026-12-02): option (c) for now, local only. No GitHub repository settings, branch protection, Dependabot or hosted secret scanning yet; the branch was not pushed anywhere at the time (superseded 2026-12-04, see below).
  - Local equivalents in Build: `make check` (tests, lint, format, type checks) and pre-commit hooks including a local secret scanner (e.g. gitleaks); every Build slice runs `make check` before it is marked done.
  - Still author the CI workflow and Dependabot config under `projects/agentic-math-tutor/deploy/ci/` (same steps as `make check`), ready to install later.
  - Updated 2026-12-04: option (b) in part. The human created a private GitHub repo `omergeiger/agentic-math-tutor` (remote `private`, default branch `domain/agentic-math-tutor`) and set it as the upstream of `domain/agentic-math-tutor`; git_sync pushes now back up every cycle, and a push failure is a real problem to report in Open Questions. The public `origin` (the framework template) must never receive this branch.
  - Still local: CI is not installed in `.github/workflows/` and no repository settings are changed. When the first Build slice passes QA, raise in Open Questions: "Install the CI workflow and Dependabot from `deploy/ci/` into the private repo?" (free on the private repo; branch protection and secret push protection need a paid plan, so gitleaks stays local).
- OQ-03/OQ-04 timing: the Hebrew ASR spike runs during the Architecture phase, not Build, so the voice ADR is based on its result. Pass bar: OQ-04 (a), math expression correct on at least 80 percent of the spike set, with confirm-before-send.
  - Candidates: the browser Web Speech API and a free local model (for example Whisper run locally). A paid managed ASR (OQ-03 (a)) is tested only once approved here. Paid ASR for the spike: not approved; test the free options only.
  - Test set: the team writes the list of spoken Hebrew math expressions from the demo skill subset. Recordings: superseded by the OQ-16 / OQ-22 voice answer above (the human only, `~/asr-spike-audio/`, indicative). Until they exist, the architect builds the spike harness and dry-runs it on text-to-speech audio; text-to-speech results do not decide OQ-04.
  - The spike recordings are adult-made test fixtures, not student audio, and are never committed to git. D2 and `loop-plugin:minors-privacy` rule 5 still apply to all student audio.
  - If the spike misses the bar, apply AC-09.5 (move US-09 to Next) and record the deferral in the voice ADR.
