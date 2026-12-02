# Privacy design summary (for a future legal reviewer)

Version: 0.1 · Date: 2026-12-02 · Owner: architect · Status: draft for the OQ-06 legal review
Technical sources: `docs/adr/0003-student-model-and-privacy.md`, `docs/adr/0010-llm-provider-data-handling.md`, `docs/adr/0006-voice-pipeline-and-asr-spike.md`, `docs/adr/0008-hosting-and-deployment.md`, `docs/adr/0011-teacher-view-data-source-and-guardrails.md`.

This note describes how the product is built, in plain language. It draws no legal conclusions. The team has not assessed Israeli privacy law or any other law (human decision OQ-06: the demo stays demo-only with synthetic personas, and a legal review is a gate before any real student uses it).

## 1. What the product is, and who it is for

An AI math tutor for students aged 12 to 15 (grades 7 to 9, Hebrew first). Today it exists only as a demo that runs on a teacher's laptop. All sessions in the demo are played by synthetic personas, or typed by an adult teacher in a single "free try". No real student uses it.

## 2. Where data exists

| Where | What is there | How long | Who can see it |
| --- | --- | --- | --- |
| Server memory, one session | A random session ID; grade, track and language; progress per skill; the tutoring state; a list of coded events (event name and codes, never message text); the chat so far, needed only to write the next reply | Until the student ends the session, reloads or closes the tab, or 30 minutes of inactivity | The running app only |
| Browser memory | The session ID and what is on screen, including interactive widgets | Until reload or close | The student |
| Application logs | Event types, IDs, counts, timings, error keys | Process lifetime (console) | The person running the app |
| Traces and metrics (local) | IDs, event types, timings, token counts, cost | Local files or console, no message content | The person running the app |
| Anonymized aggregates | Designed, switched off, not built | Not applicable in the MVP | Nobody |
| The AI provider (only the free try) | The text typed in that one session | See section 5 | Provider |

## 3. What never exists

- No student accounts, names, emails, phone numbers, school or class, birth dates or any sign-in.
- No database and no files holding sessions, chats or events. Nothing is written to cookies, local storage, session storage or IndexedDB.
- No message content, transcripts, prompts or model answers in logs or traces. The logging rules are an allow-list: a field that is not listed cannot be logged, and a test fails if one is added.
- No audio stored. Voice is a later nice-to-have (AC-09.5), not in the MVP. If it returns, audio would be held in memory only for transcription and discarded, and the local transcription option sends nothing off the machine.
- No IP address or device identifier is seen or logged: the app listens on the laptop's own address only (127.0.0.1) and is not reachable from the network.
- No third-party scripts, fonts, analytics or trackers in the app.
- No real student data in tests or demos. Personas are synthetic and carry codes and labels, never a real person's name.

## 4. What the teacher view shows

A summary of one live or finished persona session: which skills were practised, outcomes, misconception names from the curriculum catalog, and a coded teaching path. It is built on request from the in-memory event list. It shows no student text, no names and no clock times, and it disappears when the session ends. It cannot show anything that is not in that list.

## 5. Third parties that would receive student content

| Party | When | What it receives | Terms (to be verified by the human, ADR-0010) |
| --- | --- | --- | --- |
| AI model provider (Anthropic API) | Only in the teacher's free try, and only after a budget cap and the human's terms check. Never for personas, tests or CI | The tutor prompt, the current problem and the typed messages of that one session. No session ID, name, IP or audio | As read on public pages on 2026-12-02, not confirmed: deleted from the provider's backend within 30 days of receipt, with exceptions (policy enforcement and legal requirements, up to 2 years for flagged content); not used for model training by default for API use; zero retention only by agreement. Whether the terms allow a product for under-18 users, and which region and processing terms apply, are unanswered |
| Speech recognition | Not in the MVP. Candidates would be a local model (no transfer) or, for synthetic test audio only, a browser service | Audio is never sent to a browser vendor for real recordings (human decision OQ-15) | Not applicable now |

## 6. Retention and deletion

Retention is "the life of the session". Ending the session, reloading, closing the tab or 30 minutes idle deletes the session object, its event list and the session ID. There is no per-person record to look up, export or delete afterwards, because none is kept. The only retention outside the app is the provider's (section 5), which exists only on the free-try path.

Reload and tab close end the session by design (human decision OQ-24). The app asks the browser to show its leave-page warning during an active session so a student does not lose work by accident.

## 7. Aggregates and minimum group size

A statistics feature, not built, would count outcomes per skill for coarse groups (grade, track, language). It would never store per-session rows, timestamps or free text, and a group with fewer than 10 sessions would never be written or shown (design default k = 10, confirmed by the human). Learning across students ("cohort" or "pool" learning) is designed in but switched off, and cannot be switched on in the demo build.

## 8. Planned change for a future pilot (not built)

For a pilot with real students, reload could resume the session instead of ending it, because losing a lesson on an accidental refresh is a poor student experience. The planned design is tab-scoped resume: the session ID kept in `sessionStorage` (one tab only, cleared when the tab closes) with a short idle cutoff of about 15 minutes, after which the server deletes the session. Content would still be held only in server memory. This changes the "nothing in browser storage" rule from section 3 to "only a random ID, tab-scoped", so it must be approved in the OQ-06 legal review. It is not built and not enabled in the MVP.

## 9. Questions a reviewer must answer before any real-student use

1. Which law and regulator apply (privacy of minors, education data), and what consent or parental notice is required for ages 12 to 15, by whom (school, teacher, parent)?
2. Is an in-memory session with no account and no stored content out of scope of personal-data rules, or does the live transfer to the AI provider make the provider a processor that needs a processing agreement?
3. Do the AI provider's terms permit a service whose users are minors, under what safeguards, in which region is data processed, and is a zero-retention agreement needed or obtainable?
4. Is 30 days of provider-side retention acceptable for children's typed text, given that a student could type personal details into a free text box?
5. Is the minimum group size of 10 adequate, and is any aggregate still needed?
6. Is the tab-scoped resume in section 8 acceptable, and with what cutoff?
7. How are students warned not to type personal information, and what happens if one does? (Today: nothing is stored locally, and the provider retention applies.)
8. If voice returns, is on-device transcription with no storage acceptable, and what notice is needed?
9. Who may use the teacher view, how is access limited, and does a real-class view change the answer to question 2?
10. What hosting would a pilot need (the current design has none), and where would the data and provider calls reside?

## 10. What this note does not claim

It does not claim legal compliance, a privacy-law assessment or that the provider terms are as summarised. Technical claims in sections 2 to 4 and 6 are covered by tests in the build (storage snapshot, log allow-list, startup checks); QA reports are in `tests/reports/`.
