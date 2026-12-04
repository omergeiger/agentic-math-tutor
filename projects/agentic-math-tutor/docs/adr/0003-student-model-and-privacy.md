# ADR-0003: Student model and privacy (session-scoped, no PII, no audio, anonymized aggregates)

Status: Proposed (demo design accepted by human, 2026-12-04; stays Proposed pending the OQ-06 legal review, a legal judgment reserved to the human, D6; real-student use is not authorised)
Date: 2026-12-01
Deciders: architect (proposal); human for OQ-06
Related: `docs/privacy-design-summary.md` (plain-language summary for the OQ-06 legal reviewer, includes the future tab-scoped resume note, human answer OQ-24), ADR-0010 (provider data handling), PRD PR-1 to PR-8, US-13, US-15, AC-04.5, AC-07.2, AC-07.5, AC-10.4, AC-13.1 to AC-13.5, AC-15.1, AC-15.2, AC-16.6, AC-19.6, D-6, D-7, OQ-06, OQ-07; skill `minors-privacy`; ADR-0002, ADR-0004

## Context
- Users are 12-15. No persistent PII, no student accounts, ephemeral sessions with random IDs, conversation content discarded at session end, anonymized aggregates only with a minimum group size, never per-session rows, cohort learning designed in but off.
- The teacher view must be reachable while a session is "in progress" or "completed" and must not exist after "ended" (PRD session states, AC-19.6), yet no per-session record may be retained (PR-3). D-6 asks where the event record lives and whether reload or tab close counts as ended. D-7 asks for the minimum group size value and location.
- The demo teacher view shows synthetic persona sessions only (rule 4).

## Options considered
### Option A: In-memory session store; event record lives and dies with the session; aggregator designed but disabled
- Pros: privacy by construction (nothing to inspect on disk); matches the session-state table exactly; trivial to prove with a storage snapshot test (AC-13.1).
- Cons: a server restart or crash loses live sessions; single process only.
- Cost: free.
### Option B: Local database (SQLite) with a purge on session end
- Pros: survives restart; queryable.
- Cons: content-free rows still persist on disk until purged; deletion on crash is not guaranteed; the privacy test surface grows; no MVP need.
- Cost: free.
### Option C: Pre-recorded synthetic session fixtures (JSON) for the teacher view (the outline's earlier idea)
- Pros: simple, deterministic.
- Cons: does not satisfy the session-state rules (the view must disappear when the session is ended, AC-19.6) and shows a recording instead of the real engine path; two code paths.
- Cost: free.

## Decision
Option A, and persona sessions run live through the engine on the mock provider (not replayed from fixtures; Option C rejected). Concretely:

Student model (per session, in process memory only): random session ID (`secrets.token_urlsafe(16)`, 128 bits, never derived from time, client data or earlier IDs); grade, track, language; loaded curriculum version and ladder config version; per-skill mastery estimate; ladder state (rung, step, wrong streak, counters, mode flags); stated-preference categories; the ordered content-free event record (`seq` ordering, no wall-clock time; durations only as the buckets in the ladder config); the current problem and its answer key; the in-memory transcript needed to build the next prompt (discarded with the session; never logged, never persisted).

Lifecycle (resolves D-6):
- `ended` when the end-session control is used (AC-16.6): the session object and event record are deleted from the store, the session ID is invalidated, teacher-view requests return a "session ended" response (HTTP 410 with a string-table message key), sending is disabled.
- Reload or tab close counts as ended: the browser keeps the session ID in JavaScript memory only (no cookie, localStorage, sessionStorage or URL persistence), so a reload loses it; the client sends a best-effort end request on `pagehide`, and a server idle TTL (default 30 minutes, config) deletes any orphan. Either way no data survives.
- The store is a plain in-process dict with a TTL sweeper; the demo build runs a single worker and refuses to start with more than one (config check).
- Content is excluded by schema: events are pydantic models with `extra="forbid"` and an allow-list of event names and fields taken from `logging.events` in `curriculum/ladder-config.yaml`; adding a field requires a schema change that a test (AC-04.5) fails on. Free text from the student is never stored in an event; `preference_stated` carries a category only.

Logging: structured application logs with an allow-list formatter (event type, IDs, counts); no message text, transcripts, request or response bodies; uvicorn access log disabled; server bound to 127.0.0.1 so no client IP is seen or logged; debug content logging does not exist as a code path in the demo build (config flag is read-only false; a startup check aborts if it is set, AC-13.5). Error responses contain message keys only (AC-20.5).

Voice: audio, if the spike passes (separate ADR pending), is held in an in-memory buffer for transcription only and discarded; never written to disk, logs or a third-party store; this ADR sets the rule, the voice ADR sets the provider.

Anonymized aggregates (US-15, design only, off):
- Schema (per skill ID, per coarse cohort key of grade, track, language): counts of attempts, correct, rung reached (histogram), misconception IDs detected (counts), bucketed time-on-task. No session ID, no timestamps beyond a coarse period, no free text.
- Minimum group size `k` (resolves D-7): proposed value 10 sessions per cohort key, config key `privacy.aggregate_min_group_size`, default 10; a cell below `k` is never written or exposed. Value is a proposal; the human or the school may change it.
- Mechanism: an `AggregateAccumulator` interface exists in `privacy/aggregator.py` but no sink is implemented in the MVP and `privacy.cohort_learning` is false and cannot be set true in the demo build (AC-15.2). Because it never writes per-session rows, it reconciles PR-3 with the session record: the session record is deleted at end; only an `k`-thresholded cell could ever outlive it, and none is written in the MVP.
- Cohort and general-pool learning (planner priors) read only such cells; with the feature off the planner uses the session's own mastery estimate and level or track.

Teacher view data source: the view model is built on request from the session's in-memory event record plus the curriculum (names, source labels, version). It reads no other store, so it cannot show anything that is not in the record, and it ceases to exist when the record is deleted. Real-class use is out of scope (OQ-07 answered a).

## Consequences
- Positive: AC-13.1 to AC-13.5, AC-10.4, AC-16.6 and AC-19.6 are testable with simple snapshots; no database to secure; the privacy design is independent of the LLM provider choice.
- Negative / trade-offs: restart loses live sessions (acceptable for a presenter-led demo; a scripted scenario can be re-run); single process; no cross-session statistics until the aggregator sink exists; a presenter who reloads mid-demo loses the session.
- Follow-ups: developer implements the store, allow-list formatter and startup checks; QA runs the minors-privacy checklist each data-touching slice; learning-designer adds the thumbs event to `logging.events` (D-8); human answers OQ-06 before any real-student use and decides whether `k = 10` stands.

## Privacy impact
This ADR is the privacy design. Touches: session IDs (random, session-scoped), grade, track and language (coarse), the content-free event record (in memory only), and in-memory transcript (discarded). Nothing is persisted: no PII, no free-text content, no audio, no IP, no device IDs, no accounts. Aggregates are designed but switched off, thresholded by `k`, never per-session. Third parties: none in the browser; an LLM or ASR provider receives content only under ADR-0002 and the voice ADR terms. Legal compliance for minors (OQ-06) is not concluded here.

## Cost impact
None. OQ-06 (legal review before real-student use) is a human decision with no cost in the demo.


## Amendment 1 (2026-12-02, cycle 15)
Adds the link to `docs/privacy-design-summary.md` (human answers OQ-06 and OQ-24) and ADR-0010. No change to the Decision: reload or tab close still ends the session. The summary records, as a future pilot change that is not built and needs the OQ-06 legal review, tab-scoped resume (`sessionStorage` ID, idle cutoff about 15 minutes). Also: event names and fields come from `logging.events` in `curriculum/vX.Y/ladder-config.yaml` (v0.4 adds `artifact_shown`, `artifact_event`, `artifact_failed`).
