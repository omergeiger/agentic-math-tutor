# Slice 1 (chat shell) - partial release gate

Result: PASS for Slice 1 acceptance. 0 blocking defects. 2 major, 8 minor (listed below).
Scope: React/KaTeX SPA, FastAPI mock-provider backend, RTL/LTR rendering, session lifecycle, privacy of the shell. Mock provider only; no real model call was made (ADR-0010 gate not met). Skills applied: `hebrew-math-rtl`, `minors-privacy`, `qa-release-gate` (slice-level; items for later slices are N/A).

## 1. make check

`make check` from `projects/agentic-math-tutor/`: exit OK, final line `check: OK`.

| Step | Result |
| --- | --- |
| ruff check, ruff format --check, mypy strict (14 files) | clean |
| eslint, prettier --check, tsc --noEmit | clean |
| pytest (backend) | 17 passed, coverage 99 percent (routes 100, config 100, privacy filter 100, session store 100, curriculum loader 98, mock 97) |
| vitest (frontend, 8 files) | 372 passed, coverage 96.45 statements / 93.38 branches / 97.56 lines (the R-1 fixture suite is 39 fixtures x 5-8 assertions) |

Noise: every `uv run` prints a `VIRTUAL_ENV ... does not match the project environment` warning (an active repo-root `.venv`). Harmless; devops may pass `--active` or unset it.

## 2. RTL/LTR rendering

- R-1 fixtures: 39 (33 he, 6 en; 17 with final punctuation, of which 13 follow a formula directly), all passing the DOM suite in `make check`: bubble `lang`/`dir`, every `.katex` inside a `dir=ltr` isolate with no Hebrew code point, expected math/display counts, `nowrap` + `unicode-bidi: isolate`, final punctuation is a text node outside the isolate, `bdi dir=ltr` for Latin runs in RTL text only, fallback and open-tail behaviour with a content-free `render_fallback` event.
- Geometry spec (`npm run test:geometry`, Chromium): 7/7 pass. No page overflow at 1280x720, 1920x1080, 360x640; Heebo and KaTeX faces loaded with no glyph fallback for all fixture strings; formula glyph boxes in increasing x order; RTL final punctuation left of the formula; long inline formula never wraps at 360 px and scrolls inside its bubble.
- Gap noted (not a defect): the geometry spec runs on the `fixtures.html` harness, not on `TutorChat`. This QA added a real-chat check (e2e): the "?" after `$x$` in the first Hebrew tutor reply lies left of the formula on the same line (pass).
- Real chat, browser e2e (`tests/e2e/slice1_chat_e2e.mjs`, 34 checks, 33 pass, 1 fail = D-S1-04): root `lang`/`dir` = he/rtl then en/ltr on switch; existing Hebrew bubbles keep `dir=rtl` after the switch (AC-17.2); new bubbles follow the new language; layout mirrors in EN (AC-17.3, screenshots reviewed); display math (`$$`) renders as a `dir=ltr` block; preview renders KaTeX in an LTR isolate; 360 px chat has no horizontal overflow. Screenshots: `tests/reports/slice1-screenshots/` (advisory).
- Visual finding (cosmetic, D-S1-08): a blank line follows display math inside a bubble (the script's `\n` after `$$` plus display margin).
- Not covered by this slice: artifacts, teacher view (the checklist rows for them are N/A until built).

## 3. Privacy (minors-privacy checklist)

| Check | Result | Evidence |
| --- | --- | --- |
| No persistence | PASS | no file written under src, data, curriculum or the temp dir during a 5-turn session; store empty after end; session object holds only id, grade, track, lang, last_seen, turns, ended; no cookie, localStorage, sessionStorage, IndexedDB, Cache API or service worker in the browser; URL never carries id or text |
| Ephemeral, random, non-reused IDs | PASS | 300 IDs unique, 128-bit hex; ended session returns 410; pagehide beacon ends the session server side (410 afterwards) |
| No content in logs (T-1) | PASS | sentinel (fake name, phone, email) absent from all app log records, stdout and stderr; the session ID is never logged by app code; live `make demo`-style server log held 4 startup lines only (`--no-access-log`) |
| Mock provider never sees content | PASS | reply identical for sentinel and "hello"; request body contains only `{text, lang}` |
| Telemetry off, no third parties | PASS | FastAPI telemetry disabled; no OTEL env; browser requests only to own origin (no CDN, fonts, analytics); built `dist` contains only namespace URLs; no external socket opened during a session (T-3 guard test) |
| 127.0.0.1 binding | PASS for the supported path, lock gap D-S1-01 | `make demo` binds `127.0.0.1:8765` (lsof) and the LAN address refuses; but see D-S1-01 |
| Config locks | PASS | non-loopback host, non-mock provider, `AMT_LOG_CONTENT`, `AMT_PERSISTENCE != off` each refuse to start; defaults are private |
| Secrets | PASS | gitleaks `--no-git` over the project: no findings; `ANTHROPIC_API_KEY=` empty in `.env.example` |
| Leave-page warning | NOT PRESENT | no `beforeunload` handler; reload or tab close ends the session silently (accepted trade-off in ADR-0003, but see D-S1-02) |
| AI disclosure | NOT PRESENT | only a "Scripted demo mode" badge; no statement that the tutor is an AI (see D-S1-03a) |

## 4. Carried items

| Item | Status for this slice |
| --- | --- |
| S-1 quick-quiz `shuffle` default false vs FORMAT.md seeded shuffle | still open in `docs/artifacts/quick-quiz.md` lines 18 and 50 (major for the quiz slice, N/A here) |
| S-2 garbled test 6 | still open (line 89) |
| S-3 random `option_id` not reproducible | still open (line 50) |
| S-4 no AC for shuffling | still open (PRD has no shuffle AC) |
| T-1 session ID in logs | closed for this slice: ID not logged, test added; note default `uvicorn` access logging would print IDs in paths, so `--no-access-log` must stay in every launcher (RUNBOOK) |
| T-2 Playwright artifacts | pass: config has no trace or video; screenshots are synthetic fixtures; rule not yet written down in ADR-0009 (doc nit) |
| T-3 socket guard | closed: `test_no_non_loopback_socket_during_session` |
| T-4 promptfoo telemetry | N/A, promptfoo not adopted (no dependency) |
| L-1, L-2, L-3 live provider budget, free-try notice, request-capturing stub | N/A, live provider not built (`AMT_PROVIDER=live` refused at startup, tested); L-3: `LLMProvider` protocol has no injectable HTTP layer yet, to add with the live provider |
| L-4 "no retention" wording | closed: ADR-0002 and ADR-0008 now say 30-day retention, not "no retention" |
| L-5 `model-experiments.md` | N/A, does not exist and no real run occurred |
| W-8 wireframes W8 status row | still open (`docs/ui/wireframes.md` row W8 "awaiting learning-designer review") |
| W-9 stale `curriculum/v0.3/` paths | still open (`wireframes.md` lines 16 and 538, `docs/artifacts/README.md` line 84) |
| W-10 header and architecture.md line 179 "QA recheck of W-B1 pending" | still open; the recheck was done in `architecture-recheck-wb1.md` |
| P-4 PRD header line 5 | still stale: names ADR 0001 to 0008, "all ADRs Proposed", wireframes v0.2 |
| P-5 shuffle AC | still open |
| P-6 live-call gate and spend-guard AC | still open (code enforces the gate; no AC) |
| T-5 coverage floors | met (privacy 100, curriculum 98, session 100, api 100, overall 99 backend / 96 frontend) |

## 5. Terminology (G6) and hardcoding (G5)

- Glossary v0.4: 168 terms, 0 verified, 168 unverified (informational). Agents did not flip any flag.
- Every `{term:id}` placeholder in the mock script and UI strings resolves; the generated frontend table matches the glossary (168/168).
- G5 grep: no glossary Hebrew term literal and no problem statement in backend or frontend code; the opening problem text comes from the problem bank, terms from the glossary.
- Finding D-S1-03: the placeholder mock script types three Hebrew math words inline that are not in the glossary (see defects). All other math terms in the script are injected from the glossary.
- `forbidden_variants` is empty for all 168 terms, so the forbidden-variant check is vacuous. Learning-designer should populate it for known colloquial forms.

## 6. Gate table (slice level)

| # | Result | Notes |
| --- | --- | --- |
| G1 | PARTIAL | local `make check` green; CI authored but not installed, so "CI green on the build commit" has no evidence yet |
| G2 | PARTIAL | Slice 1 ACs traced in `tests/TEST_PLAN.md`; other ACs belong to later slices |
| G3, G4 | N/A | no tutor agent or ladder yet |
| G5 | PASS | grep check above |
| G6 | FAIL (non-blocking for Slice 1) | D-S1-03 would fail the blocking G6 at the release gate if the placeholder script ships |
| G7 | PARTIAL PASS | chat and input preview pass; artifacts and teacher view N/A |
| G8, G9 | N/A | not built |
| G10 | PASS for the shell | with D-S1-01 and D-S1-02 raised |
| G11 | PASS | mock provider, no secrets, gitleaks clean |
| G12 | N/A | voice is Next, not built |
| G13 | N/A | `deploy/RUNBOOK.md` does not exist yet |
| G14 | N/A | no persona scripts yet |

## Unverified glossary terms

168 of 168 (all of v0.4; list is the file `curriculum/v0.4/glossary.yaml`). Unverified terms are informational, not blocking.

## Defects

None blocking.

- D-S1-01 [major] The loopback lock is not enforced on the actual bind. `check_locks` validates only the `AMT_HOST` env var; the listening address comes from the uvicorn command line. Repro: `cd app/backend && AMT_PROVIDER=mock uv run uvicorn amt.main:app --host 0.0.0.0 --port 8766` starts without error, `lsof` shows `TCP *:8766 (LISTEN)`, and `curl http://<LAN-ip>:8766/api/health` returns 200 (observed). Also absent: the ADR-0003 single-worker refusal. The supported path (`make demo`) is safe. Fix: assert the bound host at startup (lifespan check or a launcher `python -m amt` that reads the config), refuse more than one worker.
- D-S1-02 [minor, spec gap] No leave-page (`beforeunload`) warning. Repro: type a reply, dispatch `beforeunload`: not prevented; reload discards the session silently. ADR-0003 accepts this for the demo, but a presenter can lose a mid-demo session by accident. Decide: PM adds an AC or records the decision (OQ).
- D-S1-03 [major for G6, non-blocking for Slice 1] Hebrew math words used in student-facing text that are not in the glossary: `אגפים` (reply 2, "לשני האגפים"), `לבודד` (reply 1, isolate), `מחסרים` (reply 2, subtracting). Source: `app/backend/data/mock_replies.yaml` (placeholder script, typed inline against authority rule 2). Repro: `uv run --project app/backend pytest -c app/backend/pyproject.toml tests/terminology` (the test pins the three words and fails if the script changes without re-audit). Fix: learning-designer adds the terms as `verified: false` with a source and the script uses `{term:id}`, or the scripts are replaced by the real scenarios already scheduled. Becomes blocking at G6 if the placeholder ships.
- D-S1-03a [minor, spec gap] No AI disclosure for the 12-15 year old audience: the only mode indicator is the "Scripted demo mode" badge. Neither the PRD nor the ADRs specify a disclosure. Recommend PM adds an AC (and a string) before any pilot with real students; this is a human decision.
- D-S1-04 [minor] `POST /api/sessions` response has no `Cache-Control: no-store` (the turn response does). Repro: e2e check "session create response Cache-Control no-store" fails. The body holds the session ID and the opening problem.
- D-S1-05 [minor] A 422 validation error echoes the rejected input in the response body (pydantic default). Repro: POST a 2001+ character `text`; the response includes the text. Not logged or stored (tested), response only. Fix: custom handler returning a content-free error.
- D-S1-06 [minor] `deploy/config/.env.example` documents `AMT_OTEL_EXPORTER`, `AMT_ALLOW_REMOTE_CONTENT` and says "a test asserts" content capture stays off; the app reads none of them and no such test exists. Misleading until the observability slice; either remove or implement, and add the test.
- D-S1-07 [minor] Curriculum version defaults to the highest `curriculum/vX.Y` directory (backend `pick_version`, frontend `gen-terms.mjs`). During this QA cycle a new `curriculum/v0.5/` directory appeared in the working tree; any start or `make check` after that would silently serve it, half-authored or not. Fix: pin `AMT_CURRICULUM_VERSION` in config or a `current` marker. (QA tests pin 0.4.)
- D-S1-08 [minor, cosmetic] A blank line appears after display math inside tutor bubbles (see `slice1-screenshots/chat-he-1280.png`).
- D-S1-09 [minor] Chrome strings are placeholders (`he.json`/`en.json` `_status`); the Hebrew UI says `רמה` for track while the PRD term is הקבצה, and `כיתה`, `רמה`, `בסיסית/רגילה/מתקדמת` are not in the glossary (non-math words, so not a G6 failure). The learning-designer's confirmed string table is already a carried item.

## Recommendation

Slice 1 can be marked done. There are no blocking defects; all checks the slice owns (make check, R-1 DOM and geometry, real-chat rendering, privacy by construction) pass with evidence from this run. Track these before the next gate: D-S1-01 (enforce the loopback bind and single worker) and D-S1-03 (glossary terms in the script) as the two major items; the rest are minor. The full release gate is not run and would currently return FAIL on G3, G6, G8, G9, G13 and G14 because those features do not exist yet, not because of Slice 1.

## Files added by this run

`tests/TEST_PLAN.md`, `tests/e2e/slice1_chat_e2e.mjs`, `tests/privacy/test_slice1_privacy.py` (13 tests plus parametrized), `tests/terminology/test_slice1_glossary.py` (6 tests), `tests/reports/slice1-screenshots/` (3 PNG). New tests: 22 pytest pass, e2e 33/34.
