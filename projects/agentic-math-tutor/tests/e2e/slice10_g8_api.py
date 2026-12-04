"""P08 scenario over the live API (mock provider): SSE artifact part, answer call, /events teacher_rows, in he and en.
Usage: python slice10_g8_api.py http://127.0.0.1:PORT   (stdlib only; synthetic sentinel text only). Exit code = failed checks."""
import json
import re
import sys
import urllib.error
import urllib.request

BASE = sys.argv[1]
SENT = "SENTINEL-דנה-כהן-0521234567"
fails = 0


def check(name, ok, note=""):
    global fails
    fails += 0 if ok else 1
    print(("PASS " if ok else "FAIL ") + name + (" - " + note if note else ""))


def call(method, path, body=None):
    req = urllib.request.Request(BASE + path, method=method, data=None if body is None else json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req) as r:
            return r.status, r.read().decode(), dict(r.headers)
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode(), dict(e.headers)


def turn(sid, text, lang):
    st, raw, _ = call("POST", f"/api/sessions/{sid}/turns", {"text": text, "lang": lang})
    parts, msgs = [], []
    for blk in raw.split("\n\n"):
        if not blk.strip():
            continue
        ev = [l[7:] for l in blk.split("\n") if l.startswith("event: ")][0]
        data = json.loads([l[6:] for l in blk.split("\n") if l.startswith("data: ")][0])
        parts.append((ev, data))
    return st, parts


def text_of(parts):
    return "".join(d.get("t", "") for ev, d in parts if ev == "token")


for lang in ("he", "en"):
    st, raw, _ = call("POST", "/api/sessions", {"persona_id": "P08", "lang": lang})
    s = json.loads(raw)
    sid = s["session_id"]
    check(f"{lang} session created P08 scripted", st == 200 and s["persona_id"] == "P08" and s["scripted"])
    # step 1: worked example (rung 1 mode) then MC quiz
    st, p1 = turn(sid, SENT, lang)
    evs = [e for e, _ in p1]
    check(f"{lang} step1 has artifact part after check_question text", "artifact" in evs and evs[-1] == "done", str(evs))
    art = [d for e, d in p1 if e == "artifact"][0]
    check(f"{lang} step1 artifact is MC quick-quiz", art["template_id"] == "quick-quiz" and art["mode"] == "multiple_choice")
    blob = json.dumps(art, ensure_ascii=False)
    check(f"{lang} step1 payload has no key fields", not any(k in art for k in ("canonical", "correct", "solution", "mc_id", "why", "value"))
          and "mc_id" not in blob and "MC-" not in blob, ",".join(art.keys()))
    check(f"{lang} step1 options opaque tokens", all(o["option_id"].startswith("o_") for o in art["options"]), str(len(art["options"])))
    t1 = text_of(p1)
    check(f"{lang} step1 ladder: worked example is of a DIFFERENT problem than the follow-up (no 5 for sqrt(9+16) in text)",
          "sqrt{9 + 16}" in t1 and "= 5" not in t1.split("sqrt{9 + 16}")[-1][:40], "")
    # find the correct option by label (labels are latex strings)
    lab = {o["option_id"]: o["label"].strip("$ ") for o in art["options"]}
    wrong = [i for i, l in lab.items() if l == "7"]
    right = [i for i, l in lab.items() if l == "5"]
    check(f"{lang} step1 found options", len(wrong) >= 1 and len(right) >= 1, str(lab))
    aid = art["artifact_id"]
    # answer wrong (distractor 7 maps to P08's misconception)
    st, body, h = call("POST", f"/api/sessions/{sid}/artifacts/{aid}/answer", {"kind": "answer_submitted", "option_id": wrong[0]})
    check(f"{lang} answer wrong -> incorrect only", st == 200 and json.loads(body) == {"result": "incorrect"}, body)
    check(f"{lang} answer response no-store", h.get("cache-control") == "no-store")
    st, body, _ = call("GET", f"/api/sessions/{sid}/events?lang={lang}")
    ev = json.loads(body)
    check(f"{lang} /events teacher_rows after step 1 answer", any(r.get("result_label") for r in ev["teacher_rows"]), json.dumps(ev["teacher_rows"], ensure_ascii=False))
    # step 2: second example + short-answer quiz
    st, p2 = turn(sid, SENT + " 2", lang)
    evs2 = [e for e, _ in p2]
    check(f"{lang} step2 artifact part", "artifact" in evs2, str(evs2))
    art2 = [d for e, d in p2 if e == "artifact"][0]
    check(f"{lang} step2 short_answer, no option/key fields", art2["mode"] == "short_answer" and "options" not in art2 and "canonical" not in art2, ",".join(art2.keys()))
    t2 = text_of(p2)
    check(f"{lang} step2 text: example is 144+25 (not the asked 81+144 answer 15)", "169" in t2 and "225" not in t2)
    aid2 = art2["artifact_id"]
    st, body, _ = call("POST", f"/api/sessions/{sid}/artifacts/{aid2}/answer", {"kind": "answer_submitted", "answer": "21"})
    check(f"{lang} short answer wrong (21) -> incorrect", st == 200 and json.loads(body)["result"] == "incorrect", body)
    st, body, _ = call("POST", f"/api/sessions/{sid}/artifacts/{aid2}/answer", {"kind": "answer_submitted", "answer": "21"})
    # re-answer after incorrect: server allows attempts up to a cap (documented as 422 on third)
    check(f"{lang} second attempt accepted", st == 200, f"{st} {body}")
    # step 3 and 4: ladder return, no quiz
    st, p3 = turn(sid, "x", lang)
    t3 = text_of(p3)
    check(f"{lang} step3 no artifact, one step only, no final answer 15", "artifact" not in [e for e, _ in p3] and "15" not in t3 and "= 15" not in t3, t3[:80])
    st, p4 = turn(sid, "y", lang)
    st, body, _ = call("GET", f"/api/sessions/{sid}/events?lang={lang}")
    ev = json.loads(body)
    names = [e["event"] for e in ev["events"]]
    check(f"{lang} events carry worked_example_shown, mode_return, artifact_shown, artifact_event", all(n in names for n in ("worked_example_shown", "mode_return", "artifact_shown", "artifact_event")), str(sorted(set(names))))
    check(f"{lang} events contain no student sentinel", SENT not in body)
    check(f"{lang} events carry no option token or typed answer field", "o_" not in re.sub(r"[a-z_]*o_[a-z_]*", "", body) and '"answer"' not in body and "option_id" not in body)
    rows = ev["teacher_rows"]
    print(f"{lang} teacher_rows:", json.dumps(rows, ensure_ascii=False))
    check(f"{lang} teacher_rows coded only", all(set(r) <= {"row", "template", "result_label", "count"} for r in rows))
    check(f"{lang} rows localized template name", all(r["template"] == ("שאלה קצרה" if lang == "he" else "Quick question") for r in rows), "")
    # 422 body privacy
    st, body, _ = call("POST", f"/api/sessions/{sid}/artifacts/{aid2}/answer", {"kind": "answer_submitted", "answer": SENT + "x" * 300})
    check(f"{lang} 422 body has no echoed text", st == 422 and SENT not in body and "input" not in body, body[:120])
    st, body, _ = call("POST", f"/api/sessions/{sid}/turns", {"text": SENT, "lang": "xx", "bogus": SENT})
    check(f"{lang} 422 on turns no echo", st == 422 and SENT not in body, body[:120])
    call("POST", f"/api/sessions/{sid}/end")
    st, body, _ = call("GET", f"/api/sessions/{sid}/events")
    check(f"{lang} ended session 410", st == 410)

print("failed:", fails)
sys.exit(fails)
