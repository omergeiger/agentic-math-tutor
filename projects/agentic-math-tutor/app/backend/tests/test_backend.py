import json
import logging
from dataclasses import replace
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from amt.config import Config, ConfigError, check_locks, load_config
from amt.curriculum.loader import Curriculum, CurriculumError, pick_version
from amt.llm.mock import MockProvider, tokenize
from amt.main import create_app
from amt.privacy.logging_filter import log_event
from amt.session.store import SessionStore

CFG = replace(Config(), mock_delay_ms=0)
SECRET = "SECRETSTUDENTTEXT-qwerty"


@pytest.fixture
def client() -> TestClient:
    return TestClient(create_app(CFG))


def read_sse(resp_text: str) -> list[tuple[str, str]]:
    out = []
    for block in resp_text.strip().split("\n\n"):
        lines = block.split("\n")
        out.append((lines[0].removeprefix("event: "), lines[1].removeprefix("data: ")))
    return out


def test_health(client: TestClient) -> None:
    assert client.get("/api/health").json() == {"status": "ok"}


def test_free_try_opens_in_the_lobby_with_a_welcome_and_an_offer(client: TestClient) -> None:
    j = client.post("/api/sessions", json={"lang": "en"}).json()
    assert j["opening"] == ""  # no scripted opening step for free try (spec O-10)
    keys = [m["key"] for m in j["free_try"]]
    assert keys == ["freeTryWelcome", "freeTryOfferIntro"]
    assert len(j["free_try"][1]["offer"]) == 3 and all(r["problem"] for r in j["free_try"][1]["offer"])


def test_create_session_he_and_en(client: TestClient) -> None:
    he = client.post("/api/sessions", json={"lang": "he"}).json()
    en = client.post("/api/sessions", json={"lang": "en", "grade": 7, "track": "basic"}).json()
    assert he["scripted"] is True
    assert len(he["session_id"]) == 32 and he["session_id"] != en["session_id"]
    skills_he = [r["skill"] for r in he["free_try"][1]["offer"]]
    assert all(
        any("\u05d0" <= c <= "\u05ea" for c in sk) for sk in skills_he
    )  # skill names from the skill map
    assert en["grade"] == 7 and len(en["free_try"][1]["offer"]) == 3


def test_create_session_rejects_unknown_fields_and_values(client: TestClient) -> None:
    assert client.post("/api/sessions", json={"name": "Dana"}).status_code == 422
    assert client.post("/api/sessions", json={"grade": 12}).status_code == 422
    assert client.post("/api/sessions", json={"lang": "fr"}).status_code == 422


def test_turn_streams_free_try_parts_then_done(client: TestClient) -> None:
    sid = client.post("/api/sessions", json={"lang": "en"}).json()["session_id"]
    r = client.post(f"/api/sessions/{sid}/turns", json={"text": "hello there", "lang": "en"})
    assert r.headers["content-type"].startswith("text/event-stream")
    ev = read_sse(r.text)
    assert ev[-1][0] == "done"
    assert all(e == "free_try" for e, _ in ev[:-1])  # keys and bank data, no streamed model text
    assert json.loads(ev[0][1])["key"] == "freeInputNeedsLiveModel"


def test_turn_language_follows_the_request(client: TestClient) -> None:
    sid = client.post("/api/sessions", json={"lang": "he"}).json()["session_id"]
    r = client.post(f"/api/sessions/{sid}/turns", json={"text": "hi", "lang": "en"})
    offer = [json.loads(d) for e, d in read_sse(r.text) if e == "free_try"][-1]["offer"]
    assert all(row["skill"].isascii() for row in offer)  # the request language wins for names and statements


def test_unknown_session_is_gone(client: TestClient) -> None:
    r = client.post("/api/sessions/" + "0" * 32 + "/turns", json={"text": "a", "lang": "he"})
    assert r.status_code == 410


def test_end_session_deletes_it(client: TestClient) -> None:
    sid = client.post("/api/sessions", json={}).json()["session_id"]
    assert client.post(f"/api/sessions/{sid}/end").status_code == 204
    assert client.post(f"/api/sessions/{sid}/turns", json={"text": "a", "lang": "he"}).status_code == 410
    assert client.post(f"/api/sessions/{sid}/end").status_code == 204  # idempotent


def test_turn_rejects_oversize_and_extra_fields(client: TestClient) -> None:
    sid = client.post("/api/sessions", json={}).json()["session_id"]
    assert (
        client.post(f"/api/sessions/{sid}/turns", json={"text": "a" * 2001, "lang": "he"}).status_code == 422
    )
    assert (
        client.post(f"/api/sessions/{sid}/turns", json={"text": "a", "lang": "he", "name": "x"}).status_code
        == 422
    )


def test_no_message_content_in_logs_or_session_state(caplog: pytest.LogCaptureFixture) -> None:
    app = create_app(CFG)
    c = TestClient(app)
    with caplog.at_level(logging.DEBUG):
        sid = c.post("/api/sessions", json={"lang": "en"}).json()["session_id"]
        r = c.post(f"/api/sessions/{sid}/turns", json={"text": SECRET, "lang": "en"})
        c.post(f"/api/sessions/{sid}/end")
    assert SECRET not in caplog.text
    assert SECRET not in r.text
    assert "turn" in caplog.text  # events are logged, content is not
    session_fields = {
        "id",
        "grade",
        "track",
        "lang",
        "last_seen",
        "turns",
        "ended",
        "persona_id",
        "tutor",
        "free",
        "artifacts",
        "render_failed",  # artifact ids only (AC-20.4), no content
    }
    s = app.state.store.create(8, "standard", "he")
    assert set(vars(s)) == session_fields  # no transcript or text field exists
    assert set(vars(s.tutor)) == {
        "rung",
        "mode",
        "cursor",
        "check_pending",
        "problem_seq",
        "grade",
        "track",
        "problem_open",
        "followup_pending",
        "after_solution",
        "thresholds",  # parameter name -> integer (D-G44-07)
        "returned_at",
        "restart_used",
        "closed_problems",
        "signals",
        "events",
    }  # numbers, flags and coded outcome/role tokens only


def test_store_ttl_and_random_ids() -> None:
    now = [0.0]
    store = SessionStore(ttl_s=10, clock=lambda: now[0])
    a, b = store.create(8, "standard", "he"), store.create(8, "standard", "he")
    assert a.id != b.id and len(a.id) == 32
    now[0] = 5
    assert store.get(a.id) is not None  # refreshes a
    now[0] = 12
    assert store.get(a.id) is not None and store.get(b.id) is None
    now[0] = 30
    assert len(store) == 0 or store.get(a.id) is None
    assert store.end("nope") is False


def test_config_locks() -> None:
    assert load_config({}).provider == "mock"
    for env in (
        {"AMT_HOST": "0.0.0.0"},
        {"AMT_PROVIDER": "anthropic"},
        {"AMT_LOG_CONTENT": "true"},
        {"AMT_PERSISTENCE": "sqlite"},
    ):  # noqa: S104
        with pytest.raises(ConfigError):
            load_config(env)
    with pytest.raises(ConfigError):
        check_locks(replace(Config(), host="192.168.1.5"))
    for env in ({"WEB_CONCURRENCY": "2"}, {"WEB_CONCURRENCY": "many"}):
        with pytest.raises(ConfigError):
            load_config(env)
    assert load_config({"WEB_CONCURRENCY": "1"}).workers == 1
    assert load_config({}).curriculum_version == "0.9"
    assert load_config({"AMT_PORT": "9000", "AMT_MOCK_DELAY_MS": "0"}).port == 9000


def test_log_event_allow_list() -> None:
    log_event("turn", n=1, lang="he", ok=True)
    for bad in (
        lambda: log_event("turn", text="שלום עולם"),
        lambda: log_event("Bad Name"),
        lambda: log_event("t", **{"Bad key": 1}),
    ):
        with pytest.raises(ValueError):
            bad()


def test_curriculum_loader(tmp_path: Path) -> None:
    cur = Curriculum(CFG.curriculum_dir, CFG.curriculum_version)
    assert cur.version == "0.9"  # pinned (D-S1-07), not the highest directory
    assert pick_version(CFG.curriculum_dir, None) >= cur.version
    assert cur.term("equation", "en") == "equation"
    with pytest.raises(CurriculumError):
        cur.term("made-up", "he")
    with pytest.raises(CurriculumError):
        cur.problem_statement("alg-8-inequality-1var", "nope", "he")
    with pytest.raises(CurriculumError):
        pick_version(CFG.curriculum_dir, "99.9")
    with pytest.raises(CurriculumError):
        pick_version(tmp_path, None)
    (tmp_path / "v1.0").mkdir()
    with pytest.raises(CurriculumError):
        Curriculum(tmp_path)  # glossary missing


def test_mock_provider_is_deterministic_and_tokenizes() -> None:
    p = MockProvider(Curriculum(CFG.curriculum_dir), CFG.data_dir / "mock_replies.yaml")
    assert p.is_scripted and p.reply(0, "he") == p.reply(4, "he")
    assert "".join(tokenize(p.reply(2, "en"))) == p.reply(2, "en")
    assert "{term:" not in p.reply(3, "he") and "{problem}" not in p.opening("he")


def test_spa_is_served_when_built(tmp_path: Path) -> None:
    (tmp_path / "index.html").write_text("<html>spa</html>")
    c = TestClient(create_app(replace(CFG, frontend_dist=tmp_path)))
    assert "spa" in c.get("/").text
    assert c.get("/api/health").status_code == 200


def test_provider_failure_becomes_a_content_free_error_event(caplog: pytest.LogCaptureFixture) -> None:
    class Boom:
        is_scripted = True

        def opening(self, lang: str) -> str:
            return "x"

        async def stream_text(self, text: str):  # type: ignore[no-untyped-def]
            raise RuntimeError(SECRET)
            yield ""

    app = create_app(CFG)
    good = app.state.provider
    app.state.provider = Boom()
    c = TestClient(app)
    sid = c.post("/api/sessions", json={"persona_id": "P08"}).json()["session_id"]
    with caplog.at_level(logging.DEBUG):
        r = c.post(f"/api/sessions/{sid}/turns", json={"text": "a", "lang": "he"})
    ev = read_sse(r.text)
    assert ev[-1] == ("error", '{"key": "provider_error"}') and all(e != "token" for e, _ in ev)
    assert SECRET not in r.text and SECRET not in caplog.text
    # the next turn still works after a failure (AC-20.1)
    app.state.provider = good
    assert (
        read_sse(c.post(f"/api/sessions/{sid}/turns", json={"text": "a", "lang": "he"}).text)[-1][0] == "done"
    )
