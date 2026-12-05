"""API key resolution for the live provider (minors-privacy, no secrets in the repo).

Order: ANTHROPIC_API_KEY in the process environment, else the `ANTHROPIC_API_KEY=...` line of the human-owned env file
outside the repo. The file is read only when `resolve_api_key` runs at startup of a live session, never at import and never by
tests (they pass a path of their own or inject the key). The key is returned to the caller and nowhere else: no log, no
telemetry, no exception text, no repr.
"""

from __future__ import annotations

import os
from collections.abc import Mapping
from pathlib import Path

KEY_VAR = "ANTHROPIC_API_KEY"
DEFAULT_SECRETS_FILE = Path.home() / ".agentic-math-tutor.env"


class ApiKeyError(RuntimeError):
    """No usable key. The message never contains key material or file contents."""


def parse_env_file(text: str) -> dict[str, str]:
    """Minimal dotenv parse: `NAME=value`, optional `export `, optional matching quotes, `#` comment lines ignored."""
    out: dict[str, str] = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        name, _, value = line.partition("=")
        name = name.removeprefix("export ").strip()
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        out[name] = value
    return out


def resolve_api_key(env: Mapping[str, str] | None = None, secrets_file: Path | None = None) -> str:
    e = os.environ if env is None else env
    key = (e.get(KEY_VAR) or "").strip()
    if key:
        return key
    path = secrets_file if secrets_file is not None else DEFAULT_SECRETS_FILE
    try:
        parsed = parse_env_file(path.read_text(encoding="utf-8"))
    except OSError:
        parsed = {}
    key = parsed.get(KEY_VAR, "").strip()
    if not key:
        raise ApiKeyError(
            f"no {KEY_VAR} in the environment or in the secrets file (see deploy/RUNBOOK.md, Live mode)"
        )
    return key
