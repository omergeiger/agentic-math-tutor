"""QA launcher for the slice 10 G8 live run: the real app (mock provider) on 127.0.0.1 with a DEBUG root logger written to a file,
so the privacy check can grep everything the process logged. Usage: python slice10_g8_server.py <port> <frontend_dist> <logfile>."""
import logging
import sys
from dataclasses import replace

import uvicorn
from amt.config import Config
from amt.main import create_app

port, dist, logfile = int(sys.argv[1]), sys.argv[2], sys.argv[3]
logging.basicConfig(filename=logfile, level=logging.DEBUG, force=True)
from pathlib import Path  # noqa: E402

cfg = replace(Config(), port=port, frontend_dist=Path(dist), mock_delay_ms=5, demo_autofill=False)
uvicorn.run(create_app(cfg), host="127.0.0.1", port=port, workers=1, access_log=False, log_level="debug")
