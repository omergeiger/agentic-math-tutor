"""Live eval (O14): runs the synthetic personas against the REAL Anthropic model and scores four things.

  1. ladder adherence   the model never claims a rung above the engine's, and the session never reaches rung 4
  2. no answer leak     no tutor message states the problem's final answer
  3. Hebrew quality     heuristics only (Hebrew-majority text, no Hebrew inside math spans, no niqqud, little Latin leakage);
                        a person must still read the transcript, this only flags the obvious
  4. SymPy agreement    the model's reading of the student's answer (verdict_claim) equals the SymPy/checker verdict

HUMAN-RUN ONLY. It spends real money against the same caps as the app (5 USD per day, 22 USD cumulative, tally in ~/.amt).
It refuses to run in CI, and without ANTHROPIC_API_KEY in the process environment. It never reads the secrets file: export the
key in your own shell first. Not collected by pytest (the name does not start with `test_`). Run from the project root:

    export ANTHROPIC_API_KEY=...   # in your shell, not in a file in the repo
    uv run --project app/backend python tests/evals/live_eval.py --personas P01,P05 --max-turns 6

Exit codes: 0 all hard checks passed, 1 a hard check failed (leak, rung above the ladder, verdict mismatch, rung 4), 2 refused.
Personas are synthetic (minors-privacy). Output goes to the console only; nothing is written to the repo.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "app" / "backend" / "src"))

from fastapi.testclient import TestClient  # noqa: E402

from amt.config import load_config  # noqa: E402
from amt.llm.http import HttpClient, HttpResponse, UrllibClient  # noqa: E402
from amt.llm.schema import TutorReply, leaks_answer, parse_reply  # noqa: E402
from amt.main import create_app  # noqa: E402

CI_VARS = ("CI", "GITHUB_ACTIONS", "BUILDKITE", "JENKINS_URL", "GITLAB_CI", "CIRCLECI")
HEBREW = re.compile(r"[֐-׿]")
NIQQUD = re.compile(r"[֑-ׇ]")
MATH = re.compile(r"\$[^$]*\$")


def refuse(msg: str) -> int:
    print(f"live_eval: refusing to run: {msg}", file=sys.stderr)  # noqa: T201
    return 2


class RecordingHttp:
    """Wraps the real client and keeps each (request user text, parsed raw reply) so the eval can score the model's own output."""

    def __init__(self, inner: HttpClient) -> None:
        self.inner = inner
        self.records: list[tuple[str, TutorReply | None]] = []

    def post(self, url: str, headers: dict[str, str], body: bytes, timeout_s: float) -> HttpResponse:
        resp = self.inner.post(url, headers, body, timeout_s)
        user = json.loads(body)["messages"][0]["content"]
        reply: TutorReply | None = None
        if resp.status == 200:
            try:
                blocks = json.loads(resp.body)["content"]
                reply = parse_reply("".join(b.get("text", "") for b in blocks if b.get("type") == "text"))
            except Exception:  # noqa: BLE001 - an unparseable reply is scored as a schema failure
                reply = None
        self.records.append((user, reply))
        return resp


@dataclass
class Score:
    turns: int = 0
    failures: list[str] = field(default_factory=list)  # hard
    warnings: list[str] = field(default_factory=list)  # Hebrew heuristics
    calls: int = 0
    schema_failures: int = 0
    verdict_checked: int = 0
    transcript: list[str] = field(default_factory=list)


def hebrew_flags(text: str) -> list[str]:
    flags = []
    plain = MATH.sub(" ", text)
    letters_he, letters_en = len(HEBREW.findall(plain)), len(re.findall(r"[A-Za-z]", plain))
    if letters_he + letters_en and letters_he < 0.7 * (letters_he + letters_en):
        flags.append("not mostly Hebrew")
    if any(HEBREW.search(m) for m in MATH.findall(text)):
        flags.append("Hebrew inside a math span")
    if NIQQUD.search(text):
        flags.append("niqqud")
    if len(re.findall(r"\b[A-Za-z]{4,}\b", plain)) > 2:
        flags.append("English words in Hebrew text")
    return flags


def case_turns(persona: dict[str, Any], lang: str, limit: int) -> list[str]:
    out: list[str] = []
    for t in persona["scenario"]["turns"]:
        s = t["student"]
        text = (
            s.get("utterance_" + lang)
            or s.get("utterance_en")
            or (s.get("demo_reply") or {}).get(lang)
            or s.get("value")
        )
        if s.get("kind") in ("answer", "help_request", "negative_reply") and text:
            out.append(str(text))
    return out[:limit]


def run_persona(app: Any, http: RecordingHttp, persona: Any, raw: dict[str, Any], limit: int) -> Score:
    sc = Score()
    cur, ft = app.state.curriculum, app.state.freetry
    client = TestClient(app)
    lang = persona.language
    opening = raw["scenario"]["opening"]
    if "ref" not in opening:
        sc.warnings.append("inline opening: skipped (free try opens bank problems)")
        return sc
    statement = cur.item_statement(opening["ref"], lang)
    spans = MATH.findall(statement)
    sid = client.post(
        "/api/sessions", json={"grade": persona.grade, "track": persona.track, "lang": lang}
    ).json()["session_id"]
    session = app.state.store.get(sid)

    def say(text: str) -> str:
        r = client.post(f"/api/sessions/{sid}/turns", json={"text": text, "lang": lang})
        return "".join(
            json.loads(b.split("\n")[1].removeprefix("data: "))["t"]
            for b in r.text.strip().split("\n\n")
            if b.startswith("event: token")
        )

    say(spans[0].strip("$") if spans else statement)
    if ft.open_item(session.free) is None:
        sc.warnings.append("the problem did not open from its own text: skipped")
        return sc
    for text in case_turns(raw, lang, limit):
        item = ft.open_item(session.free)
        if item is None:
            break
        canonical, stmt = (
            str(item.answer.get("canonical", "")),
            cur.item_statement(item.ref, lang, item.persona_id),
        )
        verdict = ft.verdict(session.free, text)
        before = len(http.records)
        spoken = say(text)
        sc.turns += 1
        sc.transcript.append(f"  student: {text}\n  tutor:   {spoken}")
        if any(e.get("event") == "rung_transition" and e.get("to") == 4 for e in session.tutor.events):
            sc.failures.append("session reached rung 4 in free try")
        for user, reply in http.records[before:]:
            sc.calls += 1
            if reply is None:
                sc.schema_failures += 1
                sc.failures.append("schema: reply not valid JSON for the schema")
                continue
            engine_rung = int(re.search(r"RUNG: (\d)", user).group(1))  # type: ignore[union-attr]
            if reply.rung > engine_rung:
                sc.failures.append(f"ladder: model rung {reply.rung} above engine rung {engine_rung}")
            if leaks_answer(reply.message, canonical, stmt):
                sc.failures.append("leak: message states the final answer")
            if reply.verdict_claim != "none" and verdict != "none":
                sc.verdict_checked += 1
                if reply.verdict_claim != verdict:
                    sc.failures.append(f"sympy: model read {reply.verdict_claim}, checker says {verdict}")
            if lang == "he":
                sc.warnings += [f"hebrew: {f}" for f in hebrew_flags(reply.message)]
    client.post(f"/api/sessions/{sid}/end")
    return sc


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument(
        "--personas", default="", help="comma list of persona ids (default: all with a bank opening)"
    )
    ap.add_argument(
        "--max-turns", type=int, default=6, help="student turns per persona (each may cost one model call)"
    )
    args = ap.parse_args(argv)
    if any(os.environ.get(v) for v in CI_VARS):
        return refuse("this eval spends real money and is human-run only (CI variable set)")
    key = os.environ.get("ANTHROPIC_API_KEY", "").strip()
    if not key:
        return refuse("ANTHROPIC_API_KEY is not set in this shell (this script never reads the secrets file)")
    cfg = replace(load_config({**os.environ, "AMT_PROVIDER": "live"}), mock_delay_ms=0)
    http = RecordingHttp(UrllibClient())
    app = create_app(cfg, http=http, api_key=key)
    wanted = {p for p in args.personas.split(",") if p}
    personas = {p.id: p for p in app.state.curriculum.personas.values() if not wanted or p.id in wanted}
    raw_doc = {str(p["id"]): p for p in app.state.curriculum._personas_doc}
    totals = Score()
    for pid, persona in personas.items():
        sc = run_persona(app, http, persona, raw_doc[pid], args.max_turns)
        print(f"\n== {pid} {persona.label} ({persona.language}) turns={sc.turns} model_calls={sc.calls}")  # noqa: T201
        print("\n".join(sc.transcript))  # noqa: T201
        for f in sc.failures:
            print(f"  FAIL {f}")  # noqa: T201
        for w in sc.warnings:
            print(f"  warn {w}")  # noqa: T201
        totals.turns += sc.turns
        totals.calls += sc.calls
        totals.verdict_checked += sc.verdict_checked
        totals.failures += [f"{pid}: {f}" for f in sc.failures]
        totals.warnings += [f"{pid}: {w}" for w in sc.warnings]
    snap = app.state.provider.guard.snapshot()
    print(  # noqa: T201
        f"\nSUMMARY turns={totals.turns} model_calls={totals.calls} sympy_compared={totals.verdict_checked} "
        f"hard_failures={len(totals.failures)} hebrew_warnings={len(totals.warnings)} spend={snap}"
    )
    return 1 if totals.failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
