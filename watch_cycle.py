#!/usr/bin/env python3
"""Live view of the running loop cycle: orchestrator plus every sub-agent.

Follows the transcripts that headless `claude -p` sessions write under
~/.claude/projects/<encoded repo path>/ while they run. It picks the newest
session started by loop.py (its first prompt is the AgentTeam cycle prompt),
picks up sub-agents as they start, and moves to the next cycle's session
when one appears. Interactive sessions are ignored.

Usage:
    python3 watch_cycle.py               # replay the cycle from its start, then follow live
    python3 watch_cycle.py --history 20  # replay only the last 20 events, then follow
    python3 watch_cycle.py --history 0   # only new events
    python3 watch_cycle.py --full        # longer lines

Stdlib only. Ctrl-C to quit.
"""

from __future__ import annotations  # `X | None` annotations on Python 3.9 (macOS system python3)

import argparse
import json
import sys
import time
from datetime import datetime
from pathlib import Path

REPO_ROOT = Path(__file__).parent.resolve()
SESSIONS_DIR = Path.home() / ".claude" / "projects" / str(REPO_ROOT).replace("/", "-")
CYCLE_MARKER = "AgentTeam - Cycle Prompt"
POLL_SECONDS = 1.0
OUTPUTS_DIR = REPO_ROOT / "auto-outputs"

# Fixed colors for the orchestrator and loop.log lines; sub-agent roles get the
# next palette color on first sight, so any team /adapt generates is covered.
COLORS = {
    "orchestrator": "\033[1;37m",
    "loop": "\033[1;33m",
}
ROLE_PALETTE = ["\033[36m", "\033[35m", "\033[32m", "\033[34m", "\033[33m", "\033[31m", "\033[96m", "\033[95m", "\033[92m", "\033[94m"]
DIM = "\033[2m"
RESET = "\033[0m"


def is_cycle_session(path: Path) -> bool:
    """True if the session's first user prompt is the loop's cycle prompt."""
    try:
        with path.open(encoding="utf-8") as f:
            for _ in range(40):
                line = f.readline()
                if not line:
                    return False
                try:
                    rec = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if rec.get("type") != "user":
                    continue
                content = rec.get("message", {}).get("content")
                if isinstance(content, list):
                    content = " ".join(c.get("text", "") for c in content if isinstance(c, dict))
                return CYCLE_MARKER in str(content)[:500]
    except OSError:
        pass
    return False


def latest_cycle_session() -> Path | None:
    for path in sorted(SESSIONS_DIR.glob("*.jsonl"), key=lambda p: p.stat().st_mtime, reverse=True)[:10]:
        if is_cycle_session(path):
            return path
    return None


def role_for(sub_path: Path) -> str:
    meta = sub_path.with_name(sub_path.name.replace(".jsonl", ".meta.json"))
    try:
        agent_type = json.loads(meta.read_text()).get("agentType", "")
        return agent_type.split(":")[-1] or "sub-agent"
    except (OSError, json.JSONDecodeError):
        return "sub-agent"


def describe_tool(block: dict, width: int) -> str:
    name = block.get("name", "?")
    inp = block.get("input", {}) or {}
    if name in ("Agent", "Task"):
        detail = f"{inp.get('subagent_type', '')} - {inp.get('description', '')}"
    else:
        detail = next(
            (str(inp[k]) for k in ("description", "skill", "file_path", "command", "query", "url", "pattern", "path") if inp.get(k)),
            "",
        )
    detail = detail.replace("\n", " ")
    return f"🔧 {name} {detail[:width]}"


def format_record(rec: dict, width: int) -> list[str]:
    if rec.get("type") != "assistant":
        return []
    out = []
    for block in rec.get("message", {}).get("content", []) or []:
        if not isinstance(block, dict):
            continue
        if block.get("type") == "text" and block.get("text", "").strip():
            out.append("💬 " + block["text"].strip().replace("\n", " ")[: width + 60])
        elif block.get("type") == "tool_use":
            out.append(describe_tool(block, width))
    return out


def loop_log_follower() -> "Follower | None":
    """Follow the newest loop.log from its current end, for cycle start/end lines."""
    logs = sorted(OUTPUTS_DIR.glob("*/logs/loop.log"), key=lambda p: p.stat().st_mtime, reverse=True)
    if not logs:
        return None
    fol = Follower(logs[0], "loop")
    fol.offset = logs[0].stat().st_size
    return fol


def loop_log_events(fol: "Follower | None") -> list[tuple[datetime, str, str]]:
    """New loop.log lines (cycle start, result, signal), stamped with the current time."""
    if fol is None:
        return []
    now = datetime.now().astimezone()
    return [(now, "loop", "🔁 " + line.split("] ", 1)[-1]) for line in fol.read_lines() if "Cycle #" in line]


class Follower:
    def __init__(self, path: Path, label: str):
        self.path = path
        self.label = label
        self.offset = 0  # bytes
        self.buffer = b""

    def read_lines(self) -> list[str]:
        """Complete lines appended since the last read.

        Reads bytes and decodes only whole lines: a poll can land while the
        writer is mid-line, and possibly mid-character (Hebrew is 2 bytes per
        letter), which would make a text-mode read raise UnicodeDecodeError.
        """
        try:
            with self.path.open("rb") as f:
                f.seek(self.offset)
                chunk = f.read()
                self.offset += len(chunk)
        except OSError:
            return []
        self.buffer += chunk
        lines = self.buffer.split(b"\n")
        self.buffer = lines.pop()  # keep a partial last line for the next read
        return [line.decode("utf-8", errors="replace") for line in lines]

    def read_new(self) -> list[dict]:
        recs = []
        for line in self.read_lines():
            try:
                recs.append(json.loads(line))
            except json.JSONDecodeError:
                pass
        return recs


def event_time(rec: dict) -> datetime:
    """The record's own timestamp in local time (falls back to now)."""
    ts = rec.get("timestamp")
    try:
        return datetime.fromisoformat(ts.replace("Z", "+00:00")).astimezone()
    except (AttributeError, ValueError):
        return datetime.now().astimezone()


def collect(fol: "Follower", width: int) -> list[tuple[datetime, str, str]]:
    """New events from one transcript as (time, label, line)."""
    return [(event_time(rec), fol.label, line) for rec in fol.read_new() for line in format_record(rec, width)]


def emit(events: list[tuple[datetime, str, str]]) -> None:
    """Print events in time order, across the orchestrator and all sub-agents."""
    for when, label, line in sorted(events, key=lambda e: e[0]):
        if label not in COLORS:
            COLORS[label] = ROLE_PALETTE[(len(COLORS) - 2) % len(ROLE_PALETTE)]
        color = COLORS[label]
        print(f"{DIM}{when:%H:%M:%S}{RESET} {color}[{label}]{RESET} {line}", flush=True)


def main() -> None:
    p = argparse.ArgumentParser(description="Live view of the running loop cycle.")
    p.add_argument(
        "--history", type=int, default=None, metavar="N",
        help="on attach, show only the last N events of the cycle so far (default: everything since the cycle started)",
    )
    p.add_argument("--full", action="store_true", help="show longer lines")
    args = p.parse_args()
    width = 400 if args.full else 140

    if not SESSIONS_DIR.is_dir():
        sys.exit(f"No transcripts directory: {SESSIONS_DIR}")

    session = None
    waiting_shown = False
    followers: dict[Path, Follower] = {}
    loop_fol = loop_log_follower()
    print(f"{DIM}Watching {SESSIONS_DIR} (Ctrl-C to quit){RESET}", flush=True)

    def sub_agents(sess: Path) -> list[Path]:
        return sorted((sess.parent / sess.stem / "subagents").glob("agent-*.jsonl"))

    try:
        while True:
            events: list[tuple[datetime, str, str]] = []
            latest = latest_cycle_session()
            if latest and latest != session:
                # New cycle: replay everything so far, merged in time order.
                session = latest
                followers.clear()
                print(f"\n{DIM}=== cycle session {session.stem} ==={RESET}", flush=True)
                followers[session] = Follower(session, "orchestrator")
                for sub in sub_agents(session):
                    followers[sub] = Follower(sub, role_for(sub))
                backlog = [e for fol in followers.values() for e in collect(fol, width)]
                backlog.sort(key=lambda e: e[0])
                if args.history is not None:
                    backlog = backlog[-args.history:] if args.history > 0 else []
                emit(backlog)
                print(f"{DIM}--- live ---{RESET}", flush=True)

            events += loop_log_events(loop_fol)
            if session:
                for sub in sub_agents(session):
                    if sub not in followers:  # sub-agent started since the last poll
                        followers[sub] = Follower(sub, role_for(sub))
                for fol in list(followers.values()):
                    events += collect(fol, width)
            if session or events:
                emit(events)
            if not session and not waiting_shown:
                print(f"{DIM}No cycle session yet; waiting...{RESET}", flush=True)
                waiting_shown = True

            time.sleep(POLL_SECONDS)
    except KeyboardInterrupt:
        print()


if __name__ == "__main__":
    main()
