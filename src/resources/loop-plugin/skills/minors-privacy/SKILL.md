---
name: minors-privacy
description: Privacy rules for a product used by 12-15 year olds - no persistent personal data, anonymized aggregated signals only, voice audio never stored, synthetic demo data. Apply whenever any sub-agent designs, implements, configures, deploys or tests anything touching sessions, logs, analytics, storage, voice or test data.
---

# minors-privacy - Privacy Rules for Minors

Users are minors (ages 12-15). These rules are non-negotiable for the MVP and the demo, and must hold by construction, not by policy text.

## Rules

1. **No persistent PII.** Never persist names, emails, phone numbers, school or class identifiers, IP addresses, device IDs, exact timestamps tied to a person, or free-text conversation content. No user accounts for students in the MVP.
2. **Ephemeral sessions.** A session uses a random, non-derivable session ID that lives only for the session (memory or short-TTL store). Conversation content is discarded when the session ends.
3. **Allowed retained signals** (anonymized and aggregated only): per skill ID, counts of attempts / correct / rung reached / misconception IDs detected, bucketed time-on-task, grade and track (הקבצה) as coarse attributes, language. Aggregate with a minimum group size before anything is retained beyond the session; never retain per-session rows. Cohort and general-pool learning that use these signals are designed in but switched off in the MVP.
4. **Teacher view in the demo** reads synthetic persona sessions. Any design for real classes is an Open Question (consent, identification, retention) for the human.
5. **Voice.** Audio is streamed or buffered in memory for transcription only, then discarded. Never write audio to disk, logs, analytics or a third-party store; configure any ASR provider for no retention / no training where available, and document it. Transcripts follow rule 1.
6. **Logs.** Application logs contain no conversation content, transcripts or PII; log event types and IDs only. Redact by default; debug logging of content is off and cannot be enabled in the demo build.
7. **Third parties.** No analytics, tracking pixels or third-party scripts. Any external service that receives student content (LLM, ASR) needs an ADR with its data-handling terms, and its use is an Open Question if paid or if its terms are unclear.
8. **Test and demo data.** Synthetic personas only. Never use, scrape or simulate an identifiable real student.
9. **Legal.** Compliance with Israeli privacy law for minors is a human decision; record it as an Open Question before any public release. Do not give legal conclusions.

## Privacy test checklist (qa-engineer)

- Storage inspection after a full persona session: nothing beyond allowed aggregated signals remains.
- Logs after a session: no message text, transcript or PII.
- Voice path: no audio files created anywhere; network calls limited to the approved ASR endpoint.
- No third-party scripts or analytics requests in the browser.
- Session ID is random and not reused across sessions.
- Config defaults: persistence and content logging off.

## When to Apply

- architect: student model, voice pipeline, data flow and every ADR's Privacy impact section.
- developer: sessions, storage, logging, voice and artifact events.
- devops-engineer: config defaults, log settings, hosting data retention.
- learning-designer: personas are synthetic; signals spec uses only allowed signals.
- qa-engineer: run the checklist each Build slice that touches data, and in the release gate.
Compliant = every rule holds and the checklist passes; any uncertainty becomes an Open Question.
