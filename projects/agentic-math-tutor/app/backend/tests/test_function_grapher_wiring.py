"""function-grapher wired into a scripted persona session: D9 3b (D-S13-02), a correct artifact answer is followed by the
required check question. The shipped scripts attach no grapher, so the mock script is copied to a temp dir and one is attached.
Mock provider only, synthetic data only."""

from __future__ import annotations

import copy
import json
from dataclasses import replace
from pathlib import Path
from typing import Any

import yaml
from fastapi.testclient import TestClient

from amt.config import Config
from amt.main import create_app
from amt.session.store import Session

BASE = replace(Config(), mock_delay_ms=0)
GRAPHER = {"template": "function-grapher", "mode": "build_line", "from_problem": "prob-le-02"}


def _client(tmp_path: Path) -> TestClient:
    doc = copy.deepcopy(yaml.safe_load((BASE.data_dir / "mock_replies.yaml").read_text(encoding="utf-8")))
    sc = next(s for s in doc["scenarios"] if s["persona_id"] == "P01")
    sc["steps"][0]["messages"][0]["artifact"] = GRAPHER
    (tmp_path / "mock_replies.yaml").write_text(yaml.safe_dump(doc, allow_unicode=True), encoding="utf-8")
    (tmp_path / "teacher_strings.yaml").write_text(
        (BASE.data_dir / "teacher_strings.yaml").read_text(encoding="utf-8"), encoding="utf-8"
    )
    return TestClient(create_app(replace(BASE, data_dir=tmp_path)))


def _sse(text: str) -> list[tuple[str, Any]]:
    out = []
    for block in text.strip().split("\n\n"):
        name, data = block.split("\n")
        out.append((name.removeprefix("event: "), json.loads(data.removeprefix("data: "))))
    return out


def _turn(c: TestClient, sid: str) -> list[tuple[str, Any]]:
    return _sse(c.post(f"/api/sessions/{sid}/turns", json={"text": "x", "lang": "en"}).text)


def _session(c: TestClient, sid: str) -> Session:
    s: Session | None = c.app.state.store.get(sid)  # type: ignore[attr-defined]
    assert s is not None
    return s


def test_correct_artifact_answer_is_followed_by_the_check_question(tmp_path: Path) -> None:
    c = _client(tmp_path)
    sid = c.post("/api/sessions", json={"persona_id": "P01", "lang": "en"}).json()["session_id"]
    first = _turn(c, sid)
    payload = next(d for n, d in first if n == "artifact")
    assert payload["template_id"] == "function-grapher"
    assert not _session(c, sid).tutor.check_pending  # no check question yet

    r = c.post(
        f"/api/sessions/{sid}/artifacts/{payload['artifact_id']}/answer",
        json={"kind": "answer_submitted", "handles": [[2, 5], [4, 11]]},
    )
    assert r.json() == {"result": "correct"}

    second = _turn(c, sid)  # the solved problem: tutor acknowledges, then the required check question (D9 3b)
    names = [n for n, _ in second]
    assert "divider" in names
    starts = [d["kind"] for n, d in second if n == "message_start"]
    assert starts[-1] == "check_question" and starts.count("check_question") == 1
    assert names.index("divider") < max(i for i, n in enumerate(names) if n == "message_start")
    assert _session(c, sid).tutor.check_pending  # the next turn answers it, from rung 1
    assert _session(c, sid).tutor.rung == 1

    ev = c.get(f"/api/sessions/{sid}/events").json()["events"]
    results = [e["result"] for e in ev if e["event"] == "artifact_event"]
    assert results == ["correct"]
