"""Launcher: `python -m amt`. The only supported way to start the server (D-S1-01).

It reads the locked config (loopback host, one worker, no access log) and passes exactly those values to uvicorn, so a
command line cannot widen the bind. Extra arguments are refused rather than forwarded.
"""

from __future__ import annotations

import sys

import uvicorn

from amt.config import ConfigError, load_config
from amt.main import create_app


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if args:
        print("amt: no arguments accepted; configure with AMT_* environment variables")  # noqa: T201
        return 2
    try:
        cfg = load_config()
        app = create_app(cfg)
    except ConfigError as exc:
        print(f"amt: refusing to start: {exc}")  # noqa: T201
        return 2
    # access_log=False: URLs carry session IDs (minors-privacy rule 6).
    uvicorn.run(app, host=cfg.host, port=cfg.port, workers=1, access_log=False)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
