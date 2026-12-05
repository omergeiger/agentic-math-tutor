# Runbook: running the Agentic Math Tutor demo (gate G13)

Audience: the presenter. The demo runs on one laptop, offline, on the mock provider. Nothing about a session is saved (ADR-0003, ADR-0008). Steps marked **[HUMAN STEP]** need a person (Wi-Fi switch, projector, eyes on the screen) and are not covered by any automated check. Status of each step on 2026-12-05 is in section 13.

## 1. What you get

- A local web app at `http://127.0.0.1:8000`. It listens on this laptop only (loopback, ADR-0008); other devices on the Wi-Fi cannot reach it, and the app refuses to start if `AMT_HOST` is anything but a loopback address.
- The mock provider: the tutor replies from scripts, not a live model. The chat shows a "Scripted demo mode" badge and a disclosure line saying so.
- No network needed. Fonts, math rendering and all assets are bundled.

## 2. Prerequisites (once per laptop)

| Need | Check | Install |
| --- | --- | --- |
| macOS laptop, any modern browser (Chrome or Safari) | | |
| `uv` (Python tooling; fetches Python 3.11+ itself) | `uv --version` | `brew install uv` |
| Node 22 or newer with `npm` | `node -v` | `brew install node` |
| `make` | `make -v` | `xcode-select --install` |
| Chromium for Playwright (only for `make e2e`, not for the demo) | `ls ~/Library/Caches/ms-playwright` shows `chromium-*` | `cd app/frontend && npx playwright install chromium` |

Run `make` from `projects/agentic-math-tutor/` (the folder containing the `Makefile`).

## 3. Setup (once, needs internet)

```
cd projects/agentic-math-tutor
make setup
```

This installs backend packages into `app/backend/.venv` and frontend packages into `app/frontend/node_modules`. Do it at home, not at the venue. If `make setup` stops with `MISSING: uv` or `MISSING: node/npm`, install that tool (table above) and run it again; it is safe to repeat.

## 4. Start the demo

```
make demo
```

`make demo` rebuilds the frontend (`app/frontend/dist`) every time and then starts the server, so the `dist` folder is never stale when you start this way. Do not start the backend by hand with an old `dist`: `app/frontend/dist` is git-ignored and can hold an out-of-date build from an earlier checkout. Rebuild takes a few seconds and needs no network after setup.

Wait for `Uvicorn running on http://127.0.0.1:8000`, then open <http://127.0.0.1:8000> in the browser. A `VIRTUAL_ENV ... will be ignored` warning from `uv` appears when another virtualenv is active in the terminal; it is harmless (or run `deactivate` first).

Keep that terminal open while presenting; Ctrl-C there stops the demo. To check automatically that the app is up: `curl -s http://127.0.0.1:8000/api/health`.

If port 8000 is busy: `AMT_PORT=8001 make demo`, then open port 8001 (the `make demo` message still prints 8000).

## 5. Provider: mock by default, `live` is refused

- Default and only working provider: `mock`. `make demo` forces `AMT_PROVIDER=mock`.
- `AMT_PROVIDER=live` does not start the app. It prints `refusing to start: only AMT_PROVIDER=mock is implemented; a live provider needs the ADR-0010 gate (Q-TERMS)`. This is intended. A real model call stays blocked until the human has checked Anthropic's data-handling terms (Console retention check, items T1-T5) and recorded it in ADR-0010, and the spend guard exists. Until that is recorded, tell the room the tutor is scripted; do not try to enable live.
- Never put an API key in a file in the repo. `deploy/config/.env.example` lists every setting; the privacy ones (`AMT_LOG_CONTENT`, `AMT_PERSISTENCE`) are locked off.

## 6. Demo flow

1. **Language.** The `EN` / `עב` switch is at the top of both the picker and the chat. The Hebrew page is right-to-left; the chat has the same switch. The language of a session is fixed by the persona or by the free-try radio choice; the switch changes the interface language.
2. **Persona picker.** The first screen lists synthetic example students (P01, P02, ...; each marked synthetic, with grade, track and language). Press the start button on a card. `P05` ("Omar", grade 8, English UI) is the English persona; the rest are Hebrew. Each persona runs a scripted path.
3. **Teacher view.** In the chat header press `Teacher view` (`תצוגת מורה`). A side panel opens with the conversation summary, per-skill table, detected misconceptions and tool activity, all synthetic. `Hide teacher view` closes it. It is disabled while a message is being answered.
4. **Free try.** At the bottom of the picker choose grade, track and language (radio buttons, no free text for identity) and start. In mock mode there is no live model, so the tutor offers problems from the problem bank: type a topic or problem, or pick one from the list. Text it cannot match gets "Free input needs the live model, which is not active in this version" plus the bank list. That is the expected fallback, not a bug. Stay on topics in the demo subset. This is also what happens when the model or network is unavailable: the tutor falls back to the bank problems and nothing else is needed.
5. **Ending.** `End conversation` asks for confirmation, then deletes the session. The teacher view then says there is nothing to show. `New conversation` returns to the picker.

## 7. Projector tips (1280x720)

- **[HUMAN STEP]** Mirror the display (not extend) over HDMI before starting; set the laptop resolution to 1280x720 if the projector is low-resolution.
- **[HUMAN STEP]** Browser zoom 100%, full screen (Ctrl-Cmd-F in Chrome or Safari). The layout was checked at 1280x720; the teacher view keeps about a third of the width, so the chat stays readable.
- Use a full-size window: the teacher view is known to clip at 360 px width (defect D-G44-09).
- Turn off notifications and set the laptop to not sleep.
- **[HUMAN STEP]** Keep a second window ready with screenshots of the key screens as a last resort.

## 8. Pre-demo checklist (the day before, and again 15 minutes before)

- [ ] Laptop charged, charger and HDMI/USB-C adapter packed.
- [ ] `make demo` starts cleanly and prints the Uvicorn line (this also rebuilds `dist`).
- [ ] Open <http://127.0.0.1:8000>: persona cards appear.
- [ ] Run P05 (English) once: the scripted badge and disclosure line show, the teacher view opens and closes.
- [ ] Run one Hebrew persona once, check Hebrew text is right-to-left and math renders.
- [ ] Free try: pick a bank problem; type one unmatched sentence and check the fallback message appears.
- [ ] **[HUMAN STEP]** Switch Wi-Fi off (menu bar) and repeat one persona and one free-try bank problem: both must still work. Switch Wi-Fi back on afterwards if you need it.
- [ ] `End conversation`, then confirm the teacher view shows nothing.
- [ ] Stop the server (Ctrl-C) and start it fresh just before the audience arrives.
- [ ] **DS-10 (teacher types their own Hebrew problem and gets a live, unscripted reply): not verifiable on the mock provider.** Leave this box unticked and say so if asked; never describe DS-10 as passed (AC-14.5). It can be ticked and signed by the presenter only after all four are true: the human has recorded "Console retention check: done" in ADR-0010; the budget cap is confirmed in writing; `ANTHROPIC_API_KEY` is present in the process environment only (never in a file); and `llm.allow_remote_content=true` is set. Until live calls are allowed (section 5), the tutor stays scripted.

## 9a. Automated rehearsal (optional, needs `make setup`)

`make e2e` builds the frontend and runs the 9 browser and API e2e scripts in `tests/e2e/` (picker and chat, free try, quiz, teacher view, number line, function grapher, equation balancer, geometry), each against its own throw-away mock-provider server on ports 8771-8779 on 127.0.0.1. It takes about 2.5 minutes, ends with `e2e: 0 of 9 scripts failed` and exit code 0 when all pass, and removes its screenshots and logs on exit. It is not part of `make check`. It does not replace the human steps in section 8: it cannot judge how the screen looks on the projector.

## 9. Testing the artifact fallback (AC-20.4)

The "could not show the figure, continuing without it" fallback for interactive artifacts cannot be triggered in the demo build. The fault injector (`app/frontend/src/artifacts/fault.ts`) is compiled out of production builds, so a student or presenter can never trigger it (QA defect D-QA-47-02, decided: documented, not switched on). Evidence for AC-20.4 is the automated tests:

```
cd app/frontend && npx vitest --run tests/artifacts/ArtifactFallback.test.tsx
```

To see it on screen, use the Vite dev server (rehearsal only, never for the audience): start `make demo` in one terminal (backend on 8000), run `cd app/frontend && npm run dev` in another, open <http://127.0.0.1:5173>, then in the browser console run `globalThis.__AMT_ARTIFACT_FAULT__ = "*"` (or a template id) and open a problem that shows an artifact. Reload the page to clear it.

## 10. Troubleshooting

| Symptom | Fix |
| --- | --- |
| `MISSING: uv` or `MISSING: node/npm` | Install per section 2, run `make setup`. |
| Blank page or old look | Stop the server and run `make demo` again (it rebuilds `dist`). Hard-refresh the browser (Cmd-Shift-R). |
| `Address already in use` | Another run is still open: `lsof -nP -iTCP:8000 -sTCP:LISTEN`, stop that process, or use `AMT_PORT=8001 make demo`. |
| `refusing to start: AMT_HOST must be a loopback address` | Unset `AMT_HOST`. Remote access is not supported. |
| `refusing to start: only AMT_PROVIDER=mock is implemented` | Unset `AMT_PROVIDER`. See section 5. |
| Persona picker shows an error banner | Press Retry; if it persists, restart the server. |
| Conversation vanished after a pause or restart | Expected: sessions are in memory only and expire after 30 minutes idle. Start a new one. |
| Chat shows the error banner | Press Retry. The mock provider needs no network. |
| Free input is not answered by the model | Expected in mock mode (section 6, item 4). |

## 11. Shutdown and data cleanup

- Stop: press Ctrl-C in the terminal running `make demo`. All conversations are lost at that moment, by design.
- Nothing about sessions persists: no database, no session files, no audio, no content in logs (`AMT_PERSISTENCE=off` and `AMT_LOG_CONTENT=false` are locked; the server's access log is off because URLs contain session IDs). The browser keeps no student data either. The picker choice lives in page memory only.
- Optional tidy-up: close the browser tab. To remove installed tooling and builds: `rm -rf app/backend/.venv app/frontend/node_modules app/frontend/dist`, then `make setup` next time.
- Confirm nothing is left running: `lsof -nP -iTCP:8000 -sTCP:LISTEN` prints nothing.

## 12. Not covered here

Hosted deployment is out of scope for the MVP (`deploy/HOSTING_PLAN.md`); observability setup is in `deploy/OBSERVABILITY_SETUP.md`; CI is in `deploy/ci/` and is not installed.

## 13. Verification status (2026-12-05, cycle 60)

Checked on the build machine (macOS, uv and Node 25 installed):

| Step | How | Result |
| --- | --- | --- |
| Backend setup from an empty virtualenv (`uv sync`, section 3) | synced into a throw-away environment outside the repo | pass |
| `make setup` frontend half (`npm ci`) in a clean `node_modules` | not repeated this cycle; `node_modules` already present | not re-verified |
| `make demo` builds `dist`, prints the Uvicorn line, binds 127.0.0.1:8000 only | ran it, `lsof` showed `127.0.0.1:8000`, `/` and `/api/personas` answered, then stopped it | pass |
| `AMT_PORT=8001` starts on 8001; `AMT_HOST=0.0.0.0` and `AMT_PROVIDER=live` are refused with the quoted messages | ran each | pass |
| Picker, P05 English, scripted badge, teacher view, end conversation, free-try bank fallback and the unmatched-text message, Hebrew RTL, no stored data | `make e2e`, 9 of 9 scripts pass | pass (automated, headless Chromium) |
| Wi-Fi off, physical projector at 1280x720, Hebrew and math read by a person, DS-10 | **[HUMAN STEP]** | not verified |

The runbook is verified end to end for everything that can run on the laptop without a person. It is not fully verified: the human steps above and a from-scratch `npm ci` remain.
