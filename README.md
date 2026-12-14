# Agentic Math Tutor

A privacy-first chat tutor for middle-school math (Israeli curriculum; the demo covers grade 8 topics), in Hebrew and English, with a right-to-left interface for Hebrew. It guides a student Socratically instead of handing over answers, checks answers deterministically (matching rules and SymPy for answers in the chat, matching rules or an answer key for quizzes, built-in checks in the interactive tools) rather than with a language model, and shows a teacher view of what happened in the session. Nothing about a session is saved. The optional live mode (off by default) sends the current turn (the open problem, the student's message and language, the tutor's verdict and support rung, and curriculum context) to the Anthropic API, with no conversation history or session identifiers, and keeps only a local numbers-only spend tally.

The product was built by a team of AI agents (product manager, learning designer, architect, developer, QA engineer, DevOps engineer) working in cycles from a PRD, architecture decision records (ADRs) and QA gates, with a human steering between cycles. The repo keeps that paper trail next to the code.

For: people curious about AI tutoring for minors with privacy by construction, and about what an agent team produces when it builds a product end to end.

**Status: Prototype: not used with real students; Hebrew content unverified.**

| Persona picker (Hebrew, RTL) | Hebrew session (scripted demo) |
|---|---|
| ![Persona picker in Hebrew with synthetic example students](docs/images/persona-picker-he.png) | ![Hebrew tutoring session: a wrong answer gets a guiding question](docs/images/session-he.png) |
| **English session with the teacher view open** | **Live mode: Claude words the nudges** |
| ![English session with a number line and the teacher view](docs/images/session-en-teacher-view.png) | ![Live free-try session in Hebrew: the tutor declines to give the answer and asks a smaller question](docs/images/live-mode-he.png) |

All screenshots use synthetic personas or demo problems. The first three are from the keyless `make demo`; the last is from live mode.

## What it does

- **Socratic tutoring on a fixed ladder.** Every problem starts with guiding questions; support escalates rung by rung (guided steps, a worked example on a different problem) only when the student's signals call for it.
- **Deterministic correctness.** Every right or wrong verdict comes from deterministic code: matching rules with a SymPy fallback for answers in the chat, matching rules and the answer key for quick quizzes, and built-in checks for the interactive tools (number line, function grapher, geometry construction, equation balancer). Never from a language model.
- **Hebrew and English, RTL.** Hebrew math terminology from a glossary, mixed right-to-left text and formulas rendered with KaTeX, an `EN` / `עב` switch.
- **Persona picker.** Synthetic example students (grade, level track, language), each running a scripted path.
- **Teacher view.** A side panel with the session summary, per-skill table, detected misconceptions and tool activity.
- **In-chat artifacts.** Function grapher, geometry construction, equation balancer, number line and quick quiz.
- **Free try.** Pick grade, track and language and work on problems from the problem bank.
- **Curriculum as data.** A versioned skill map (`curriculum/`) with skills, glossary, misconceptions and a demo subset of grade 8 topics.
- **Mock by default, live optional.** The demo runs offline on a scripted mock provider, no API key needed. An opt-in live mode lets Claude word the rung 1 and rung 2 nudges, with daily and cumulative spend caps; the ladder and the verdicts stay deterministic.
- **Privacy by construction.** The app listens on `127.0.0.1` only, keeps sessions in memory and deletes them when they end; content logging is locked off.

## Quickstart

Needs macOS, [`uv`](https://docs.astral.sh/uv/) (fetches Python 3.11+), Node 22.13+ (or 24+) with `npm`, and `make`. `make check` also needs [`pre-commit`](https://pre-commit.com/) (`brew install pre-commit`).

```bash
git clone https://github.com/omergeiger/agentic-math-tutor.git
cd agentic-math-tutor/projects/agentic-math-tutor
make setup    # backend into app/backend/.venv, frontend into app/frontend/node_modules
make demo     # builds the frontend and starts the mock-provider demo
```

Open <http://127.0.0.1:8000> (set `AMT_PORT` for another port).

```bash
make check    # lint, format, types, unit tests, QA suites (evals, terminology, privacy), pre-commit hooks
```

Live mode (paid Anthropic API, off by default): set `ANTHROPIC_API_KEY` in the shell, or point the optional `AMT_KEY_FILE` variable at a file outside the repo that holds an `ANTHROPIC_API_KEY=...` line. Steps, caps and limits: [`deploy/RUNBOOK.md`](projects/agentic-math-tutor/deploy/RUNBOOK.md), section 5a.

## How it was built

Built with the [Adaptable Agent Team](https://github.com/omergeiger/adaptable-agent-team) template; this repo started from it, and its history is kept.

A loop runs one headless Claude Code session per cycle. In each cycle an orchestrator delegates to the role agents, who write the product into `projects/agentic-math-tutor/` and hand off through a shared consensus file. The human steers through `human_directives.md` (standing directives, one-off overrides, answers to open questions). The run took 69 cycles, from 2026-11-28 to 2026-12-05, from brainstorm through PRD, architecture, build and QA to a runnable local demo.

Start reading at:

- [`docs/PRD.md`](projects/agentic-math-tutor/docs/PRD.md) - product requirements and acceptance criteria
- [`docs/adr/`](projects/agentic-math-tutor/docs/adr/) - 11 architecture decision records (stack, privacy, RTL rendering, LLM data handling, ...)
- [`docs/architecture.md`](projects/agentic-math-tutor/docs/architecture.md) - the system design
- [`tests/reports/`](projects/agentic-math-tutor/tests/reports/) - QA reports
- [`steering/agentic-math-tutor/consensus.md`](steering/agentic-math-tutor/consensus.md) - the team's latest state

## Repo map

```
projects/agentic-math-tutor/           # the product: app/ (FastAPI backend, React frontend), curriculum/, docs/, deploy/, tests/
steering/agentic-math-tutor/           # human <-> agent channel: consensus.md (agents), human_directives.md (human)
auto-outputs/agentic-math-tutor/docs/  # one write-up per agent turn per cycle
.dev-docs/agentic-math-tutor/          # brainstorm summary, /adapt prompt, demo deck scripts, Hebrew review notes
loop.py, src/, config.yaml, .claude/, tests/, TRY_IT.md  # the agent-team template
```

`.dev-docs/` and `auto-outputs/` are kept on purpose as the record of how the product was made.

## License

[MIT](LICENSE)

Built by Omer Geiger - [omergeiger.com](https://omergeiger.com)
