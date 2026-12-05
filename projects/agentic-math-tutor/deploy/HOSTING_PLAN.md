# Hosting plan (PROPOSED, NOT DEPLOYED)

Status: proposal only. Nothing here is built, deployed or paid for. The MVP demo runs locally on the presenter's laptop (ADR-0008, OQ-02 option (a)). This plan exists in case staff later ask to try the tutor themselves from a link. Deploying anything below needs the human's explicit approval in `human_directives.md`, and a superseding ADR (see "Changes this requires").

Applies D12 and the answer on OQ-02. Real-student use is blocked until the legal review in OQ-06 is settled.

## Purpose and audience
- Audience: adult staff (teachers, reviewers) only, trying the tutor with synthetic or made-up problems. Not students, not classes.
- Default content is the scripted mock persona sessions, which cost nothing and send nothing to a model. A live-model free try on the link is a second step that needs the OQ-01 cap.

## Free-tier candidates (verify current terms before choosing; free tiers change)
| Candidate | Fit | Watch out |
| --- | --- | --- |
| Render free web service | Runs a Python container or native build; HTTPS included | Sleeps when idle, slow first load; sign-up needed |
| Hugging Face Spaces (Docker, CPU basic) | Free, simple container hosting | Sleeps when idle; public by default unless private; sign-up needed |
| Fly.io or Google Cloud Run free allowances | Scale to zero, small free allowance | Usually needs a payment card on file, so treat as paid (D6) |
Recommendation: a single free container on Render or Hugging Face Spaces, private or access-code protected, one instance, mock provider only. All options need an account, so the choice is the human's.

## Controls the plan requires
1. **Usage and spend cap.**
   - Mock-only link: no model spend. Cap usage with a rate limit (for example 30 requests per minute per instance), a maximum of 20 concurrent sessions, session idle TTL 30 minutes (ADR-0003), and a hard cap on turns per session.
   - If the live model is ever enabled on the link: three layers. (a) A hard monthly spend limit set in the model provider's console by the human (the real cap). (b) The app-side `AMT_LIVE_BUDGET_USD` guard (ADR-0008), which stops live calls and falls back to the error state. (c) A per-session turn limit and a global daily call limit. A kill switch: setting `AMT_PROVIDER=mock` or deleting the API key secret and redeploying disables live calls. The cap value is OQ-01 and is still a placeholder, so live stays off.
   - Set a billing alert at 50 and 80 percent of the cap with the host and the provider.
2. **Access code.** A shared passphrase in a host secret (`AMT_ACCESS_CODE`), checked in constant time, entered on a first screen and held in browser memory only for the visit (no cookie, no stored ID, consistent with ADR-0003). Failed attempts are rate limited. The code is given personally to named adult staff, never posted in a chat or a classroom, rotated after the cutoff and on any suspected leak. The code is a secret: never committed, never logged.
3. **Cutoff date.** `AMT_CUTOFF_DATE` (UTC, ISO date) set by the human at launch, proposed 14 days after launch. After it the app serves only a static "closed" page and refuses sessions. The human also tears the service down and deletes the secrets on that date or earlier (the platform account and service removal is a manual human step).
4. **Cold-start warning.** Free tiers sleep when idle. The first load can take tens of seconds up to a minute, and a restart or spin-down loses all sessions because sessions live in memory (expected, A-R6). Therefore: do not use the hosted link for the presenter-led demo (the local run stays primary); tell staff to wait and reload once on first visit; the presenter opens the link about 10 minutes before any shared try to warm it; the first screen carries a short bilingual "starting up, sessions are not saved" note.
5. **Preventing real-student use until OQ-06 is settled.**
   - The link is distributed only to adult staff by name, with the access code. It is not linked from any public page, not indexed (`noindex`, robots disallow), and not given to students or classes.
   - Every screen carries a bilingual banner: "Demo with synthetic data. Staff only. Do not enter names, student work or personal details."
   - Hosted mode starts only when the human sets `AMT_HOSTED_STAFF_ONLY_ACK=true`, which records that the staff-only condition is understood; without it the hosted build refuses to start.
   - No student accounts, no class codes, no real-class teacher view (OQ-07), no free-text name fields, no storage, no content in logs, no analytics (minors-privacy rules 1 to 8).
   - Live model stays off (so no free text leaves the app) until OQ-01 and a data-handling ADR exist.
   - Real-student use (pilot, class or public) is out of bounds until the legal review in OQ-06 is complete; no agent concludes anything legal.
   - Residual risks, to be accepted by the human: the access code could be forwarded; the hosting platform keeps its own request logs (including network addresses) outside the app's control, which the platform's terms govern and which the OQ-06 reviewer should check; staff could type real details despite the banner. The cutoff date, code rotation and the banner reduce but do not remove these.

## Changes this requires (not made now)
- A superseding or amending ADR to ADR-0008: the MVP binds to `127.0.0.1` and has no LAN or remote mode. A hosted container must listen on the platform's address, so a hosted profile is a separate, explicit build flag that also enables the access code, cutoff, rate limits and the banner. The local demo build keeps its locks.
- Config additions in `deploy/config/.env.example` (already listed, marked hosted-only and off by default).
- A test that the hosted profile refuses to start without the access code, the cutoff date and the staff-only acknowledgement, and that the default build is unchanged.
- Developer work for the access-code screen, banner strings (he and en), rate limiter and cutoff page.

## Steps for the human if approved (not started)
1. Decide host and whether to add the live model (OQ-02 paid part, OQ-01).
2. Create the host account yourself; do not share credentials with agents or put them in the repository.
3. Create the service from the repository using the hosted profile; enter secrets in the host's secret manager (`AMT_ACCESS_CODE`, and only if approved the model key).
4. Set `AMT_CUTOFF_DATE`, `AMT_HOSTED_STAFF_ONLY_ACK=true`, provider spend limit and alerts.
5. Open the link in a private window, confirm the banner, the access screen, the cutoff page (set the date to yesterday on a test copy) and the mock badge.
6. Give the code to named staff; on the cutoff date delete the service and secrets.

## Free fallback
The local run on the presenter's laptop (ADR-0008, `deploy/RUNBOOK.md`) remains the supported path. Staff who want to try it can do so on the presenter's laptop.

## Note (2026-12-05, cycle 67): live-provider wording
Wording only; the plan above is not rewritten. In the hosted-link item (b), the app-side guard named `AMT_LIVE_BUDGET_USD` does not exist in the implementation. The implemented guards are `AMT_LIVE_DAY_CAP_USD` (5), `AMT_LIVE_CUMULATIVE_CAP_USD` (22) and `AMT_LIVE_SESSION_CAP_USD` (1), as in `deploy/RUNBOOK.md` section 5a and ADR-0008 Amendment 1. The model key comes from the human's shell as `ANTHROPIC_API_KEY` (never in the repository or config files); the code also has a fallback to a human-owned file outside the repo, flagged in ADR-0008 Amendment 1 for the human's decision. Hosting itself stays unapproved and not started.
