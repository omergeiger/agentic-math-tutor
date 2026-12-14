# ADR-0010: LLM provider data handling (Anthropic API terms, what may be sent, gate before the first real call)

Status: Accepted for demo scope only (2026-12-05, O14(a)): gate met for local loopback, adult-typed or synthetic input, nothing persisted; real classes and any real-student use stay blocked (Q-TEL-1, OQ-06). Proposed before 2026-12-05, see Amendment 2.
Date: 2026-12-02
Deciders: architect (proposal); human (terms verification, budget cap OQ-01, legal review OQ-06)
Related: PR-6, PR-5, OQ-01 (answered 2026-12-01: $30 cap, $8 reserve), OQ-06 (answered: demo-only, legal review gates real-student use), OQ-23 (free try only), DS-10, AC-13.3, AC-20.2; ADR-0002 (provider abstraction), ADR-0003 (privacy), ADR-0008 (live mode refusal rules); skill `minors-privacy`; `docs/privacy-design-summary.md`

## Context
- The human directive (OQ-01, 2026-12-01) requires the architect to record Anthropic's API data-handling terms in an ADR before the first real call (PR-6). ADR-0008 section 2 already makes `AMT_PROVIDER=live` refuse to start without such an ADR, the budget cap and an explicit content-egress setting.
- The only real-model use in the MVP is the teacher's free try (one session per demo run, OQ-23) and Build-time validation on synthetic, teacher-style input (logged in `tests/reports/model-experiments.md`). Persona sessions, CI and tests stay on the mock provider.
- Budget: $30 for the whole demo period, at least $8 kept in reserve for rehearsal and the demo, so Build may spend at most $22 before the reserve is touched. Preferred model: Claude Sonnet 5.5 (`claude-sonnet-5-5`); Opus 5.5 only if a comparison the team defines beforehand shows a significant gain.
- Users of the real product are 12-15. In the MVP no real student types anything: the free try is typed by an adult teacher or the presenter (ADR-0008, minors-privacy rule 8).

## Terms as understood (to be verified by the human)
Source of these notes: two public Anthropic privacy-center articles read on 2026-12-02 through an automated page fetch (a summarising tool, not a manual read), so wording is paraphrase. They are not legal advice and not a contract review. Nothing below is assumed true until the human has checked it against the live pages and the agreement that actually applies to the API account.

| # | Topic | What the pages appeared to say | Status |
| --- | --- | --- | --- |
| T1 | Retention of API inputs and outputs | Deleted from Anthropic's backend automatically within 30 days of receipt or generation (page dated 1 July 2026), with listed exceptions: Files API data, other agreed arrangements, Usage Policy enforcement and legal requirements; content flagged as a Usage Policy violation may be kept up to 2 years | Human to verify |
| T2 | Training on API data | Inputs and outputs from commercial products, the Anthropic API included, are not used for model training by default; exceptions are explicit feedback or bug reports and an explicit opt-in | Human to verify |
| T3 | Zero data retention | Available only by agreement; terms and eligibility not stated on the pages read | Not verified; default assumption: not available |
| T4 | Account and region | Which legal entity and region apply to the account, whether data leaves Israel or the EU, the data processing terms | Cannot be verified by the architect; human |
| T5 | Use by or for minors | Whether the Usage Policy and Commercial Terms permit a product whose end users are under 18, and what safeguards are required | Cannot be verified by the architect; human and the OQ-06 legal review |
| T6 | Subprocessors, security attestations, audit logging | Not read | Human to verify if ever needed |

Consequence of T1: even on the best reading, content sent to the API sits on the provider's servers for up to 30 days. "No retention" is therefore not a claim this project may make about the live path. This ADR's earlier references (ADR-0002, ADR-0008) to "no-retention and no-training terms recorded" are read as "the actual terms recorded, with retention stated truthfully".

## Options considered
### Option A: Direct Anthropic API, default (non-ZDR) terms, content-egress allowed only for the free try on adult-typed synthetic input (chosen, proposed)
- Pros: matches OQ-01 and OQ-23; no extra vendor; default no-training; works with the existing provider interface; every other path keeps zero egress.
- Cons: up to 30 days of provider-side retention; legal questions T4 and T5 remain for any real-student use.
- Cost: paid, within the $30 cap.
### Option B: Seek a zero-data-retention agreement before any real call
- Pros: strongest position for minors.
- Cons: by agreement, likely needs a sales or enterprise relationship; not needed for adult-typed synthetic input; would block Build validation.
- Cost: unknown; not approved. Kept for the real-student pilot discussion (OQ-06).
### Option C: Local open model only (no egress)
- Pros: no content leaves the device.
- Cons: weaker Hebrew and pedagogy, hardware load (feasibility notes, ADR-0008 Option C); the real-model quality is exactly what the free try is meant to show.
- Cost: free in money. Remains a future provider behind the same interface.
### Option D: No real model in the MVP (mock only)
- Pros: zero risk and cost.
- Cons: DS-10 (unscripted teacher try) and the real-model checks the human asked for cannot be done.
- Cost: free. This stays the default and the fallback.

## Decision
Option A, as a proposal, and the real call remains gated. Concretely:

1. **Gate (all must hold before any real model call, including a Build experiment):**
   1. the human has checked T1 to T5 against the live Anthropic pages and the account's applicable terms, and recorded "verified" with the date in this ADR (Status then moves to Accepted by the human's answer; the agent never marks it verified);
   2. the budget cap is configured: total cap $30, reserve $8, so live calls stop at $22 cumulative spend before the reserve is touched; the guard counts input and output tokens from the API usage field times the configured per-token prices, with a safety margin, and persists nothing but the running total in the experiment log;
   3. `llm.allow_remote_content=true` and `ANTHROPIC_API_KEY` are set in the process environment only (never in the repository, config files or logs), per ADR-0008;
   4. the experiment log entry for the run exists (`tests/reports/model-experiments.md`: date, model, settings, prompt and config version, scenarios, metrics, cost, conclusion).
   Until then the app runs on the mock provider and `live` refuses to start. This ADR does not authorise a call by being written.
2. **Budget behavior:** the guard blocks the call that would cross $22 spent (reserve kept), raises an Open Question to the orchestrator and falls back to the AC-20.1 error state or the presenter-selected mock mode; it never raises the cap itself. Spend is tracked in the experiment log, not in the product (no cost data per student exists).
3. **What may be sent to the provider:** the system prompt built from curriculum data, the current problem text and the student-typed messages of the one free-try session, held in the in-memory transcript. Nothing else: no session ID, no persona name, no IP, no device data, no earlier sessions, no teacher-view data, no audio. Session IDs and user fields are not passed to the API (no `user` or metadata identifiers).
4. **Who may type into it:** the teacher or presenter (adult) or a synthetic persona script. A test and a visible notice enforce that the free try says its input goes to an external model service (ADR-0008). Real students must not use the live path; the legal review (OQ-06) is a gate before that.
5. **Provider-side features off:** no Files API, no stored conversations, no provider-side memory, no third-party tools or connectors through the API, no logging of prompts to any third-party observability service. Traces carry IDs, timings, token counts and cost only (PR-5, observability directive); GenAI content capture is explicitly off and a test asserts it.
6. **Our own feedback control:** the thumbs control (AC-07.2) is an in-app tutor-quality counter and is not sent to Anthropic as feedback (a feedback report is the stated exception to the no-training default, T2).
7. **Raw experiment material:** synthetic-persona and adult-typed input only (OQ-01); transcripts of real-model runs stay in the experiment log only as the human-approved summary, not as raw student-like text beyond what the log needs.
8. **Model identifiers and prices** are config values, not code, and are re-checked by the human at the time of the first call, because prices and model names change.

## Consequences
- Positive: a clear, testable gate; every non-free-try path stays zero-egress; the budget guard prevents an overrun; truthful statement of retention (30 days, with exceptions) instead of an unverifiable "no retention".
- Negative / trade-offs: provider-side retention up to 30 days for free-try content; terms need human verification, which the architect cannot do; questions T4 and T5 block any real-student use, not the demo.
- Follow-ups: (1) human verifies T1 to T5 and answers in Open Questions (consensus); (2) developer implements the spend guard and the startup refusal tests (ADR-0008 section 2, config test); (3) QA adds tests: live refused without ADR gate flags, guard stops at $22, no identifiers in the request body, GenAI content capture off; (4) revisit if the free-try scope grows (new ADR) or ZDR becomes obtainable; (5) the privacy design summary lists this provider as a third party that would receive student content.

## Privacy impact
Touches off-device transfer of typed content, the one egress path in the product. In the MVP the content is adult-typed and synthetic; no minor PII is stored by this project and nothing is persisted locally. The provider retains content for the period in T1 (to be verified), which is why the path is limited, noticed, capped and gated. Voice is not involved (no audio is ever sent). Legal compliance for minors is not concluded here (OQ-06).

## Cost impact
Paid service: the Anthropic API, capped at $30 for the whole demo period with an $8 reserve (OQ-01 answered 2026-12-01). The mock provider remains the default so cost is zero unless the gate above is passed.

## Amendment 1 (2026-12-04, cycle 19): Q-AI-DISCLOSURE confirmed
The human confirmed the AI-disclosure wording as written (Q-AI-DISCLOSURE, 2026-12-04, `human_directives.md`): UI strings `aiDisclosure` and `aiDisclosureScripted` in `app/frontend/src/i18n/he.json` and `en.json`, `verified: human` in `strings.meta.json`. The student chat shows the disclosure notice (W2, W3 in `docs/ui/wireframes.md`), and the scripted variant when the mock provider answers. This supports T5 (use by minors) as a product safeguard but does not close it: T1-T5 and the legal review (OQ-06) stay with the human, and the Status of this ADR is unchanged (Proposed, pending Q-TERMS).

## Amendment 2 (2026-12-05, O14(a)): gate met for the DEMO SCOPE only; Status Accepted for demo scope
Recorded at the human's direction (O14(a)). Decision item 1 (gate) is read as follows for the demo scope. Nothing here widens scope to real classes.

**Gate status**

| Gate item | State |
| --- | --- |
| 1.1 T1-T5 verified by the human | Met: verified 2026-12-04 (T1 to T5). Console retention check done 2026-12-05 (Q-TERMS closed). T3 stays "ZDR not assumed"; T6 not needed for the demo. |
| 1.2 Budget guard | Confirmed, see below |
| 1.3 Remote content setting and key | Set per the key sourcing below |
| 1.4 Experiment log entry | Still required per run (`tests/reports/model-experiments.md`); unchanged |

**Confirmed budget (replaces the "to be configured" wording in item 1.2)**
- Model: `claude-sonnet-5-5`, a config value, not code (item 8 unchanged).
- Two caps, whichever is reached first stops live calls: **$5 per day**, and the **$22 cumulative stop** of the $30 cap ($8 reserve unchanged).
- On either cap the tutor says so politely (a student-facing message, no stack trace), stops calling the model, and does not retry or raise the cap itself. The presenter may switch to the mock provider. Raising a cap needs a human answer.
- The guard still persists only the running totals (daily and cumulative), no content and no per-student data.

**Demo scope boundary (what Accepted covers)**
- Local loopback only (ADR-0008): no public hosting, no network exposure.
- Input is typed by an adult (teacher or presenter) or is synthetic persona text. No real student uses the live path.
- Nothing is persisted: no transcripts, audio, or per-session rows (ADR-0003, minors-privacy rules 1, 2, 6). Logs hold event types, IDs, token counts and cost only.
- Provider-side retention stays stated truthfully as up to 30 days with exceptions (T1); "no retention" is not claimed.
- Items 3 to 7 of the Decision (what may be sent, who may type, provider features off, feedback control, raw material) are unchanged and remain enforced.

**Still blocked (not covered by this acceptance)**
- Real classes and any use by 12-15 year olds: Q-TEL-1 (pilot with real classes) and OQ-06 (legal review for minors, Israeli privacy law) stay open and gate such use. A change of scope needs a new ADR or a further amendment after the human answers.

**API key sourcing (supersedes the "shell env only" note)**
The earlier wording (Decision item 1.3, and ADR-0008 section 2: key "in the process environment only") is superseded by this order:
1. `ANTHROPIC_API_KEY` in the process environment, if set;
2. otherwise the file named by the optional `AMT_KEY_FILE` variable, which lives outside the repository (no default path).
Rules: the key is never committed, never copied into the repository, config files, fixtures, test reports or logs, and never printed or echoed (not even masked beyond a boolean "key present"). Agents and tests never read the secrets file; only the app process loads it at live-provider startup, and CI and the mock path never need it. A startup check reports only "key found: yes/no" and the source kind (env or file), not the value or path contents. `llm.allow_remote_content=true` remains a separate explicit setting.

Consequence for ADR-0002 and ADR-0008: both stay Accepted; their statement that the real provider is gated by ADR-0010 now means "gated by the demo-scope conditions above". ADR-0008's "process environment only" key wording is superseded by this amendment (the Decision text of an Accepted ADR is not rewritten).

Privacy impact (amendment): unchanged; adult-typed or synthetic input only, nothing persisted, key stored outside the repo. Cost impact (amendment): paid API, capped at $5 per day and $22 cumulative of the $30 cap (OQ-01).
