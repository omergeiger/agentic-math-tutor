# ADR-0008: Hosting and deployment (MVP runs locally, offline mock fallback, real model only for the free try)

Status: Accepted (accepted by human, 2026-12-04; live model mode stays gated by ADR-0010)
Date: 2026-12-02
Deciders: architect (proposal), devops-engineer (runbook and later `HOSTING_PLAN.md`), product-manager (scope); human (OQ-01 and paid hosting stay with the human, D6)
Related: PRD OQ-02 (placement answered: teacher laptop, scripted or mock fallback), OQ-01, OQ-06, OQ-10, OQ-23, US-01, US-13, US-14, US-20 (AC-14.2, AC-20.1, AC-20.2), NFR-1, NFR-4, NFR-6, PR-6, R-7, R-9; ADR-0001, ADR-0002, ADR-0003

## Context
- OQ-02 is answered for placement: the demo runs on a teacher's (presenter's) laptop; paid hosting is not needed and stays with the human. OQ-10: presenter-led plus one live teacher try on the presenter's laptop, no shared link.
- Sessions live in the memory of one Python process (ADR-0003); a hosted multi-user service would need shared state, a retention policy and a privacy review (OQ-06) that are outside the MVP.
- The model provider is a mock by default (ADR-0002); a real provider is a paid service (OQ-01, cap still a placeholder). Any real provider sends student-typed content off the device (minors-privacy rule 7).
- The demo must survive a network loss (NFR-4, AC-14.2) and must never lead the audience to think scripted replies are the live model (AC-20.2).
- DS-10 (an unscripted teacher try) is the only demo criterion that needs a real model (OQ-23, ADR-0002 follow-up).
- Devops writes the runbook and a later `HOSTING_PLAN.md` (a plan for a possible hosted pilot, not part of the MVP build).

## Options considered
### Option A: Local single-process run on the presenter's laptop (chosen)
- Pros: free; no hosting account, no domain, no TLS; no student content leaves the laptop on the mock path; works offline; matches the in-memory session model and PR-6; one command to start; projector via HDMI mirroring.
- Cons: the audience cannot try it on their own devices (accepted, OQ-10 a); needs the laptop set up (Python and Node build artifacts or a bundled run folder).
- Cost: free.
### Option B: Small cloud-hosted web app shared by a link
- Pros: staff can try it on their devices.
- Cons: paid or at least account-bound hosting (human decision), real users probably include people who are not synthetic personas, retention and logging policy needed, Israeli privacy law for minors (OQ-06) becomes a gate, sessions need affinity, and the in-memory design does not scale; larger attack surface.
- Cost: possible paid hosting; deferred, not rejected forever.
### Option C: Fully offline with a local open model for the free try
- Pros: no content leaves the device, no per-call cost.
- Cons: weaker Hebrew and pedagogy (feasibility notes), needs a GPU-class laptop or a slow CPU run (R-7), a large download; real-model quality is the very thing the free try is meant to show.
- Cost: free in money, high in setup and quality risk. Kept as a future option behind the same provider interface.
### Option D: Local app with an auto-switching provider (live when online, mock otherwise)
- Pros: one config, less to remember.
- Cons: silent switching hides the mode from the audience (AC-20.2), makes demos non-deterministic, and may send student-typed content off the device without a decision. Rejected; ADR-0002 already says the fallback is presenter-selected and never silent.

## Decision
Option A. The MVP is a local application; no hosting is built, bought or planned in the MVP. Details:

### 1. Runtime shape
- One process, one command. The Python backend serves the built SPA as static files and the API from the same origin and binds to `127.0.0.1` only (not `0.0.0.0`); there is no CORS configuration and no LAN access. A flag to bind to the LAN is not provided (it would make a shared link possible, which is Option B).
- Distribution: a run folder or a script produced from the repository (`make demo` or equivalent, devops owns the exact form) that starts the backend with the built SPA and opens the browser at the local URL. Fonts, KaTeX and all assets are bundled; the app makes no third-party requests (AC-13.3), so the demo works with the network off.
- No database, no volume, no cache directory for sessions or events. The only files the app reads are the code, the `curriculum/vX.Y/` folder and the string tables; it writes nothing except process stdout and stderr (content-free logs, minors-privacy rule 6).
- Port and curriculum version come from config (`AMT_PORT`, `AMT_CURRICULUM_VERSION`, see ADR-0004); defaults are fixed in the repo so that the runbook has one path.

### 2. Provider modes and the free try
- Config `AMT_PROVIDER` takes `mock` (default) or `live`. It is read at startup only; there is no runtime auto-switch.
- `mock`: all persona sessions, the teacher-view demo and CI. Deterministic, under 1 s, no network, no cost. The "scripted demo mode" badge is shown (AC-20.2).
- `live` (Claude, ADR-0002 `ClaudeProvider`) is used for the free try only: the Orchestrator selects the provider per session type, so persona sessions stay on the mock provider even when `AMT_PROVIDER=live`. A free-try session on the live provider shows no scripted badge and shows a short, visible notice that the input goes to an external model service (string table, both languages). The persona picker and the free-try entry point make the difference visible.
- `live` is refused at startup unless all of these hold: `llm.allow_remote_content=true`, ADR-0010 (data handling for the real provider) is Accepted, which happens only after the human has verified its terms T1 to T5, with the actual retention stated truthfully (up to 30 days at the provider, with exceptions; not "no retention") and the no-training default recorded, the API key is present in the process environment (`ANTHROPIC_API_KEY`, never in the repository, never in config files, never logged), and the budget cap is set (`AMT_LIVE_BUDGET_USD` or the equivalent, OQ-01). While the cap is the placeholder, `live` cannot start; the build ships and runs on `mock`.
- A hard spend guard: the live provider stops after the cap (call counter and token estimate in memory) and the session continues in the AC-20.1 error state; it never raises the cap.
- Free-try input rules for the demo: typed by the presenter or the teacher, who is an adult; the demo uses no real student (minors-privacy rule 8). The UI does not ask for names. Nothing typed is logged or stored.

### 3. Fallback when the network or the model fails
- Persona sessions need no network, so they are unaffected.
- Live free try failure or timeout: the AC-20.1 banner (W9a) with retry; the message stays and the next send works without reload. The banner offers "switch to demo mode" to the presenter; choosing it ends the current free-try session (ephemeral, nothing carries over), starts a new one on the mock provider and shows the scripted badge and the W9b notice that free input is not available beyond the canned replies and listed problems. Never silent (ADR-0002).
- Startup check: if `AMT_PROVIDER=live` and the provider cannot be reached, the app starts anyway in `mock` mode with a clear console line and the scripted badge, and says so on the first screen (the presenter sees it before the audience does). Reachability is tested without sending any student content.
- Runbook (devops): a pre-demo checklist (start, open persona P05, run the scripted path once, check the badge), a "network is down" card (nothing to do, personas are offline; for the free try, press switch), a "restart" card (sessions are lost on restart, which is expected, A-R6), and a printed or screenshot fallback of the key screens as a last resort. The runbook is not written here.

### 4. What `HOSTING_PLAN.md` may and may not do
- `HOSTING_PLAN.md` (devops, later) is a plan, not an approval. It may describe a hosted pilot only as a proposal that needs: a human decision on paid hosting (D6), an ADR superseding this one, a retention and logging design reviewed for Israeli privacy law for minors (OQ-06, human), real-class design for the teacher view (OQ-07 and the privacy rules), and a decision on where the data and provider calls reside. Until then it must not change the MVP build, the config defaults or the CI.
- Constraints that any future hosted design must keep: no persistent student data (rules 1 and 2), no content in logs (rule 6), no third-party scripts (rule 7), the session store is memory or a short-TTL store with random IDs, and the teacher view stays content-free.

### 5. Config defaults (privacy by default)
`AMT_PROVIDER=mock`, host `127.0.0.1`, content logging off and not enableable in the demo build, persistence off, session idle TTL 30 min (ADR-0003), `llm.allow_remote_content=false`. A config test asserts these defaults and the refusal rules in section 2.

## Consequences
- Positive: zero cost, zero hosting risk, nothing to secure on the network, privacy by construction on the mock path, a demo that works with Wi-Fi off, and a visible honest indicator of which mode is running.
- Negative / trade-offs: no self-service for the audience (OQ-10 a); live behavior (Hebrew quality, no-leak, latency) stays unproven until the human sets the cap (A-R1, A-R2); the app depends on the presenter's laptop, so the runbook carries the risk (R-7). The "switch to demo mode" control must be tested because it is the only recovery path for the free try.
- Follow-ups: (1) devops writes the run script, the runbook and the config test; `HOSTING_PLAN.md` later and clearly marked as non-MVP; (2) the human sets the OQ-01 cap and approves the data-handling terms before `live` can start (new ADR for the provider terms); (3) developer implements per-session-type provider selection and the notice string; (4) product-manager reflects "no hosting in the MVP" in the PRD scope and OQ-02 status; (5) revisit if staff must try the tutor on their own devices (OQ-10 b), which needs a new ADR and OQ-06.

## Privacy impact
Touches where session data lives and where content can go. Local mode: nothing leaves the laptop on the mock path; sessions are in memory and lost on restart or end; no database or file is written. The only off-device path is the live provider for the free try, which is off by default, refused at startup without an explicit setting, a recorded data-handling ADR and an approved cap, visible to the user by a notice, limited to adult-typed synthetic input in the demo, and never logged. No hosting means no retention outside the process. No persistent minor PII. Israeli privacy law for minors is not decided here (OQ-06, human).

## Cost impact
Zero in the MVP (mock provider, local run, free tooling). The live free try is a paid service (OQ-01) and cannot start until the human sets a cap; this ADR adds no cost of its own. Paid hosting (OQ-02 b) is out of scope and stays with the human.

## Amendment 1 (2026-12-05, cycle 67): wording of API key sourcing and the budget variable
The Decision above is unchanged. This note corrects two phrases in section 2 so they match the implemented live provider (O14, ADR-0010 Amendment 2), verified by grep of `app/` and `deploy/` (no key value or secrets file read).
- API key sourcing: the earlier wording "the API key is present in the process environment (`ANTHROPIC_API_KEY`, never in the repository, never in config files, never logged)" is read as follows. The key comes from the human's shell, as `ANTHROPIC_API_KEY`, and is never written into the repository, config files or logs. Implementation detail to confirm with the human: `app/backend/src/amt/llm/keys.py` currently also falls back to a human-owned file outside the repo (named by the optional `AMT_KEY_FILE` variable), as recorded in ADR-0010 Amendment 2. If "shell env only" is the intent, that fallback must be removed by the developer; this note does not claim it is.
- Budget variable: `AMT_LIVE_BUDGET_USD` does not exist in the code. The implemented guards are `AMT_LIVE_DAY_CAP_USD` (default and ceiling 5), `AMT_LIVE_CUMULATIVE_CAP_USD` (default and ceiling 22) and `AMT_LIVE_SESSION_CAP_USD` (default 1), with the spend estimate priced by `AMT_LIVE_PRICE_IN_PER_MTOK` and `AMT_LIVE_PRICE_OUT_PER_MTOK`. Read "the budget cap is set (`AMT_LIVE_BUDGET_USD` or the equivalent)" as these variables.
Privacy impact: none (wording only; no key is stored in the repo, nothing about students is persisted). Cost impact: none (the caps are those already accepted in ADR-0010 Amendment 2).
