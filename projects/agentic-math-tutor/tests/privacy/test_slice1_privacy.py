"""Slice 1 privacy checks (loop-plugin:minors-privacy checklist), backend side, mock provider, synthetic sentinel only.

Run: uv run --project app/backend pytest -c app/backend/pyproject.toml tests/privacy
"""

from __future__ import annotations

import io
import logging
import os
import socket
import tempfile
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from amt.config import Config, ConfigError, check_locks, load_config
from amt.main import create_app

SENTINEL = "SENTINEL-דנה-כהן-0521234567-dana@example.test"
ROOT = Path(__file__).resolve().parents[2]


def _snapshot(*dirs: Path) -> dict[str, float]:
    out: dict[str, float] = {}
    for d in dirs:
        for p in d.rglob("*"):
            if p.is_file() and "__pycache__" not in p.parts and ".pytest_cache" not in p.parts and ".coverage" not in p.name:
                out[str(p)] = p.stat().st_mtime
    return out


@pytest.fixture()
def client() -> TestClient:
    return TestClient(create_app(load_config({"AMT_MOCK_DELAY_MS": "0", "AMT_CURRICULUM_VERSION": "0.9"})))


def _run_session(c: TestClient, lang: str = "he") -> tuple[str, str]:
    r = c.post("/api/sessions", json={"grade": 8, "track": "standard", "lang": lang})
    sid = r.json()["session_id"]
    body = ""
    for _ in range(5):
        t = c.post(f"/api/sessions/{sid}/turns", json={"text": SENTINEL, "lang": lang})
        body += t.text
    c.post(f"/api/sessions/{sid}/end")
    return sid, body


def test_no_content_or_session_id_in_any_log_or_stdout(client: TestClient, caplog: pytest.LogCaptureFixture) -> None:
    """T-1: logs carry no student text, no tutor text and no session id (ID never logged)."""
    out, err = io.StringIO(), io.StringIO()
    with caplog.at_level(logging.DEBUG), redirect_stdout(out), redirect_stderr(err):
        sid, tutor = _run_session(client)
    # the test client's own httpx/asyncio loggers are not app logs; the server access log is off (--no-access-log)
    app_lines = [r.getMessage() for r in caplog.records if r.name.split(".")[0] not in {"httpx", "asyncio"}]
    logged = "\n".join(app_lines) + out.getvalue() + err.getvalue()
    assert "SENTINEL" not in logged and "0521234567" not in logged and "example.test" not in logged
    assert sid not in logged
    assert "בואו נחשוב" not in logged  # tutor reply text
    assert "session_created" in logged  # events are logged, content-free
    assert tutor  # sanity: the turns streamed


def test_no_file_written_during_a_session(client: TestClient) -> None:
    tmp = Path(tempfile.gettempdir())
    before = _snapshot(ROOT / "app" / "backend" / "src", ROOT / "app" / "backend" / "data", ROOT / "curriculum")
    tmp_before = set(os.listdir(tmp))
    _run_session(client)
    after = _snapshot(ROOT / "app" / "backend" / "src", ROOT / "app" / "backend" / "data", ROOT / "curriculum")
    assert before == after
    assert set(os.listdir(tmp)) == tmp_before


def test_store_holds_no_content_and_is_empty_after_end(client: TestClient) -> None:
    store = client.app.state.store  # type: ignore[attr-defined]
    sid, _ = _run_session(client)
    assert len(store) == 0
    r = client.post(f"/api/sessions/{sid}/turns", json={"text": "x", "lang": "he"})
    assert r.status_code == 410
    # while alive, a session object has only coarse attributes
    s = store.create(8, "standard", "he")
    assert set(vars(s)) == {
        "id", "grade", "track", "lang", "last_seen", "turns", "ended", "persona_id", "tutor",
        "free",  # cycle 45: free-try problem refs and counters, never typed text
        "artifacts",  # cycle 14: shown quizzes (server-side key, in memory, empty for an unscripted session)
        "render_failed",  # cycle 47: ids of artifacts that fell back to text (AC-20.4), ids only, no content
    }


def test_session_ids_random_unique_not_reused(client: TestClient) -> None:
    ids = [client.post("/api/sessions", json={}).json()["session_id"] for _ in range(300)]
    assert len(set(ids)) == 300
    assert all(len(i) == 32 and int(i, 16) >= 0 for i in ids)


def test_student_text_never_reaches_the_provider_reply(client: TestClient) -> None:
    sid = client.post("/api/sessions", json={}).json()["session_id"]
    a = client.post(f"/api/sessions/{sid}/turns", json={"text": SENTINEL, "lang": "he"}).text
    sid2 = client.post("/api/sessions", json={}).json()["session_id"]
    b = client.post(f"/api/sessions/{sid2}/turns", json={"text": "hello", "lang": "he"}).text
    assert a == b and "SENTINEL" not in a


def test_no_non_loopback_socket_during_session(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    """T-3 technique: any connect to a non-loopback address fails the test (demo build is offline)."""
    seen: list[object] = []
    real = socket.socket.connect

    def guard(self: socket.socket, addr: object) -> None:
        host = addr[0] if isinstance(addr, tuple) else addr
        if self.family in (socket.AF_INET, socket.AF_INET6) and host not in ("127.0.0.1", "::1", "localhost", "testserver"):
            seen.append(addr)
            raise AssertionError(f"non-loopback connect {addr}")
        return real(self, addr)  # type: ignore[arg-type]

    monkeypatch.setattr(socket.socket, "connect", guard)
    _run_session(client)
    assert seen == []


@pytest.mark.parametrize(
    "env,msg",
    [
        ({"AMT_HOST": "0.0.0.0"}, "loopback"),
        ({"AMT_HOST": "192.168.1.5"}, "loopback"),
        ({"AMT_PROVIDER": "live"}, "ADR-0010"),
        ({"AMT_PROVIDER": "anthropic"}, "ADR-0010"),
        ({"AMT_LOG_CONTENT": "true"}, "AMT_LOG_CONTENT"),
        ({"AMT_PERSISTENCE": "sqlite"}, "AMT_PERSISTENCE"),
    ],
)
def test_demo_locks_refuse_to_start(env: dict[str, str], msg: str) -> None:
    with pytest.raises(ConfigError, match=msg):
        load_config(env)


def test_defaults_are_private() -> None:
    c = Config()
    assert (c.host, c.provider, c.log_content, c.persistence) == ("127.0.0.1", "mock", False, "off")
    check_locks(c)


def test_telemetry_off_and_no_docs_ui(client: TestClient) -> None:
    assert client.get("/docs").status_code != 200 or "swagger" not in client.get("/docs").text.lower()
    assert client.app.router is not None
    for var in ("OTEL_EXPORTER_OTLP_ENDPOINT", "OTEL_TRACES_EXPORTER"):
        assert var not in os.environ


def test_validation_error_does_not_log_content(client: TestClient, caplog: pytest.LogCaptureFixture) -> None:
    sid = client.post("/api/sessions", json={}).json()["session_id"]
    with caplog.at_level(logging.DEBUG):
        r = client.post(f"/api/sessions/{sid}/turns", json={"text": SENTINEL * 100, "lang": "he"})
    assert r.status_code == 422
    assert "SENTINEL" not in caplog.text
    # D-S1-05 and D-S10-10 fixed (cycle 31): the 422 body carries only the field location and error type
    assert "SENTINEL" not in r.text


def test_workers_check_is_present() -> None:
    """ADR-0003: the demo build refuses more than one worker (D-S1-01 closed in build cycle 3)."""
    assert "workers" in Config.__dataclass_fields__
    with pytest.raises(ConfigError):
        load_config({"WEB_CONCURRENCY": "4"})
