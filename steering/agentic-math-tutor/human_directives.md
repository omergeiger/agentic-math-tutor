## Standing Directives

D1. Scope follows `projects/agentic-math-tutor/docs/brainstorm-summary.md` (copied from the brainstorm). Arabic, native apps and educator content tools are out of the MVP. Live voice conversation is a nice-to-have the team may defer (record the call in an ADR). Push-to-talk voice is in MVP scope pending the Hebrew ASR spike.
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
D7. Phase gates: advance out of PRD only after a line `APPROVE: PRD`, and out of Architecture only after `APPROVE: Architecture`, appears in this file. Until then, refine the current phase.
D8. Each cycle delivers one concrete, reviewable step.
D9. Escalation ladder, step 3 (easier question) has two uses. Where `loop-plugin:escalation-ladder` differs, this directive wins.
  - Stepping stone (optional): when the guided walkthrough is not working, the tutor may pose an easier question on the same principle, then return to the original problem. The tutor decides from context; the choice and its reason are logged for the teacher view.
  - Check after success (required): after every solve, guided or not, and after a full solution, the tutor asks an easier or equal question to confirm the idea stuck.
  - The full solution stays the last resort, only after the walkthrough (and the stepping stone, if used) has failed, except in worked-example mode (D4). QA must not fail the tutor for using or skipping the stepping stone; it checks that the choice is logged and that the post-success check always happens.

## Cycle Overrides

<!-- One-off instructions, numbered O1, O2, ...; supersede consensus Next Action. Remove when satisfied. -->
<!-- Phase approvals go here or under Answers, e.g.: APPROVE: PRD -->

O6. Resume from the interrupted cycle 3. It wrote `curriculum/ladder-config.yaml` and `docs/architecture-outline.md` and then failed on a usage-limit error, so consensus.md was rolled back and does not list them. Treat both as existing drafts. Reuse them where they are consistent with D1-D9 and the v0.2 docs. Fix them in place instead of rewriting them. Record them in Team State.
O7. No new decisions until the PRD is complete. Do not answer, assume or recommend new answers to open questions (OQ-01, OQ-02, OQ-05 to OQ-16, the S1/S2 stack choice). Do not start skill map v0.3, the grade-7 roots skill, ADRs, the ASR harness or any code. Keep the architecture outline as a non-binding draft and leave it as it is. Allowed work is only consolidating, reconciling and reviewing what already exists.
O8. PRD completion, in this order:
  (a) learning-designer: check that `ladder-config.yaml` parses. Remove the numbers that `escalation-ladder.md` sections 4 and 7 repeat, so the config is the single source of truth. Check that every ladder event and threshold matches D4 and D9.
  (b) product-manager: write PRD v0.3. It references `ladder-config.yaml` and curriculum v0.2. It is reconciled against the skill map, the glossary, the personas and the misconception catalog: same IDs, same terms, no contradictions. It lists every open question with its status (answered, or "awaiting human"). Record all of this in the change log.
  (c) qa-engineer: review the PRD v0.3 acceptance criteria for testability and traceability (each one maps to a user story and to a persona or a test idea). Report the gaps. The product-manager fixes them in the same or the next cycle.
  (d) When (a) to (c) are done, set the PRD status to "Final, awaiting approval" and its doc maturity to "reviewed".
O9. When O8 (d) is done, say in Open Questions "PRD complete - add `APPROVE: PRD`", then write `## Loop Signal: stop`.


## Answers

<!-- Responses to Open Questions from consensus.md. -->

Answers to PRD v0.1 open questions (given 2026-11-28):

- Accept the recommendations for OQ-01 to OQ-11 exactly as written in PRD v0.1, except the timing of the ASR spike in OQ-04 (see below).
- OQ-01 budget cap: $<amount>. Until a number replaces this placeholder, do not call the paid API; keep using the mock provider.
- OQ-03/OQ-04 timing: the Hebrew ASR spike runs during the Architecture phase, not Build, so the voice ADR is based on its result. Pass bar: OQ-04 (a), math expression correct on at least 80 percent of the spike set, with confirm-before-send.
  - Candidates: the browser Web Speech API and a free local model (for example Whisper run locally). A paid managed ASR (OQ-03 (a)) is tested only once approved here. Paid ASR for the spike: not approved; test the free options only.
  - Test set: the team writes the list of spoken Hebrew math expressions from the demo skill subset. Recordings are made by adults: <who records, and the local folder outside the repo where the files are kept>. Until they exist, the architect builds the spike harness and dry-runs it on text-to-speech audio; text-to-speech results do not decide OQ-04.
  - The spike recordings are adult-made test fixtures, not student audio, and are never committed to git. D2 and `loop-plugin:minors-privacy` rule 5 still apply to all student audio.
  - If the spike misses the bar, apply AC-09.5 (move US-09 to Next) and record the deferral in the voice ADR.
