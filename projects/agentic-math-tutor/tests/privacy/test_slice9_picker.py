"""Slice 9 QA: GET /api/personas payload (persona picker). Synthetic data only; mock provider.

Run: uv run --project app/backend pytest -c app/backend/pyproject.toml tests/privacy/test_slice9_picker.py --no-cov
Checks AC-18.1/18.3, AC-01.3, AC-14.4 and minors-privacy (no content, no identifier, no cookie, no-store).
"""

from __future__ import annotations

import json
import re

import pytest
import yaml
from fastapi.testclient import TestClient
from pathlib import Path

from amt.config import load_config
from amt.main import create_app

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture()
def client() -> TestClient:
    return TestClient(
        create_app(
            load_config({"AMT_MOCK_DELAY_MS": "0", "AMT_CURRICULUM_VERSION": "0.9"})
        )
    )


def test_payload_shape_is_closed_and_has_no_content(client: TestClient) -> None:
    r = client.get("/api/personas")
    assert r.status_code == 200
    j = r.json()
    assert set(j) == {"personas", "options", "scripted"}
    assert set(j["options"]) == {"grades", "tracks", "languages"}
    for p in j["personas"]:
        assert set(p) == {"id", "label", "grade", "track", "lang"}
        assert all(isinstance(v, (str, int)) for v in p.values())
    # no scenario content: opening problems, turn text, assertions or intents from personas.yaml
    raw = r.text
    doc = yaml.safe_load(
        (ROOT / "curriculum" / "v0.9" / "personas.yaml").read_text(encoding="utf-8")
    )
    for key in (
        "turns",
        "opening",
        "assertions",
        "expect",
        "intent_en",
        "utterance_he",
        "problems",
    ):
        assert f'"{key}"' not in raw
    for pe in doc["personas"]:
        for turn in pe.get("turns", []):
            for k in ("intent_en", "utterance_he", "utterance_en"):
                v = turn.get(k)
                if isinstance(v, str) and len(v) > 8:
                    assert v not in raw
    assert "session" not in raw.lower()


def test_headers_no_store_and_no_cookie(client: TestClient) -> None:
    r = client.get("/api/personas")
    assert r.headers["cache-control"] == "no-store"
    assert "set-cookie" not in {k.lower() for k in r.headers}
    assert not client.cookies


def test_labels_are_the_synthetic_labels_from_the_file_only(client: TestClient) -> None:
    doc = yaml.safe_load(
        (ROOT / "curriculum" / "v0.9" / "personas.yaml").read_text(encoding="utf-8")
    )
    synthetic = {
        p["id"]: p["label"] for p in doc["personas"] if p.get("synthetic") is True
    }
    rows = client.get("/api/personas").json()["personas"]
    assert rows, "picker must list personas"
    for p in rows:
        assert synthetic[p["id"]] == p["label"]
        assert re.fullmatch(r"[A-Za-z\u05d0-\u05ea]+( \([A-Za-z ]+\))?", p["label"]), p[
            "label"
        ]  # invented first name (+ UI tag); no digits, contact or surname


def test_every_scripted_persona_in_the_file_is_listed_in_file_order(
    client: TestClient,
) -> None:
    doc = yaml.safe_load(
        (ROOT / "curriculum" / "v0.9" / "personas.yaml").read_text(encoding="utf-8")
    )
    ids = [p["id"] for p in client.get("/api/personas").json()["personas"]]
    assert ids == [p["id"] for p in doc["personas"] if p["id"] in ids]
    assert len(ids) >= 9, "P01..P09 are scripted (AC-18.1)"


def test_options_are_data_driven_and_consistent_with_the_persona_cards(
    client: TestClient,
) -> None:
    j = client.get("/api/personas").json()
    ladder = yaml.safe_load(
        (ROOT / "curriculum" / "v0.7" / "ladder-config.yaml").read_text(
            encoding="utf-8"
        )
    )
    assert j["options"]["tracks"] == list(ladder["tracks"])
    sm = yaml.safe_load(
        (ROOT / "curriculum" / "v0.7" / "skill-map.yaml").read_text(encoding="utf-8")
    )
    grades = sorted(
        {
            int(g)
            for s in sm["skills"]
            if not s.get("deprecated")
            for g in s.get("grades", [])
        }
    )
    assert j["options"]["grades"] == grades
    for p in j["personas"]:
        assert (
            p["grade"] in j["options"]["grades"]
            and p["track"] in j["options"]["tracks"]
        )
        assert p["lang"] in j["options"]["languages"]
    assert j["options"]["grades"] == sorted(set(j["options"]["grades"]))


def test_options_are_coarse_only_no_free_text(client: TestClient) -> None:
    j = client.get("/api/personas").json()
    blob = json.dumps(j["options"])
    assert all(isinstance(g, int) for g in j["options"]["grades"])
    assert all(t.isalpha() for t in j["options"]["tracks"])
    assert "@" not in blob and "name" not in blob.lower()


def test_scripted_flag_true_on_mock_and_listing_is_stateless(
    client: TestClient,
) -> None:
    a, b = client.get("/api/personas").json(), client.get("/api/personas").json()
    assert a == b and a["scripted"] is True
    # listing must not create a session or touch disk
    assert (
        client.get(
            "/api/personas", params={"name": "SENTINEL-דנה", "id": "123456789"}
        ).json()
        == a
    )


def test_listing_logs_nothing_with_query_content(
    client: TestClient, caplog: pytest.LogCaptureFixture
) -> None:
    import logging

    with caplog.at_level(logging.DEBUG):
        client.get("/api/personas", params={"q": "SENTINEL-דנה-0521234567"})
    app = [
        r.getMessage()
        for r in caplog.records
        if r.name.split(".")[0] not in {"httpx", "asyncio"}
    ]
    assert "SENTINEL" not in "\n".join(
        app
    )  # the test client's own httpx logger is not an app log
