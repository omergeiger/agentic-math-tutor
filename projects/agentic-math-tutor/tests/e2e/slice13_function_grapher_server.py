"""QA launcher for the slice 13 browser run: the real app (mock provider) with a DEBUG root logger written to a file.

No persona script attaches a function-grapher yet, so this launcher substitutes the artifact of P05's first scripted message:
`GET /__qa/set?item=<bank id>&mode=<mode>` picks which bank item the next scripted artifact is built from (built by the app's own
`function_grapher.build`, registered in the session, streamed by the app's own SSE code). `mode=show_solution` is built at rung 4
(rendering check only). Test infrastructure only: nothing here is part of the app.
Usage: python slice13_function_grapher_server.py <port> <frontend_dist> <logfile>."""
import logging
import sys
from dataclasses import replace
from pathlib import Path

import uvicorn
from amt.api import routes
from amt.artifacts import function_grapher as fg
from amt.config import Config
from amt.main import create_app

port, dist, logfile = int(sys.argv[1]), sys.argv[2], sys.argv[3]
logging.basicConfig(filename=logfile, level=logging.DEBUG, force=True)
QA = {"item": "prob-le-02", "mode": None}
_orig = routes._artifact_part


def patched(session, cur, persona_id, lang, spec):  # noqa: ANN001
    if spec.get("template") != "number-line":
        return _orig(session, cur, persona_id, lang, spec)
    mode = QA["mode"]
    art = fg.build(cur.item(QA["item"]), lang, 4 if mode == "show_solution" else session.tutor.rung, mode=mode)
    session.add_artifact(art)
    return routes._sse("artifact", art.render())


routes._artifact_part = patched
app = create_app(replace(Config(), port=port, frontend_dist=Path(dist), mock_delay_ms=5, demo_autofill=False))


@app.get("/__qa/set")
def set_item(item: str, mode: str | None = None) -> dict:
    QA["item"], QA["mode"] = item, mode
    return {"ok": True}

app.router.routes.insert(0, app.router.routes.pop())  # before the SPA catch-all

uvicorn.run(app, host="127.0.0.1", port=port, workers=1, access_log=False, log_level="debug")
