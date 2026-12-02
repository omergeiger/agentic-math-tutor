"""Unit tests for the spike harness (run: .venv/bin/python -m pytest tests/spike/asr -q, or python test_spike.py)."""
import sys
from pathlib import Path
import yaml
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from normalizer import normalize, canonical
from score import score_item, summarize
import asr_spike

REPO = HERE.parents[4]  # git root


def test_oracle():
    for it in asr_spike.load_items():
        assert normalize(it["spoken_text_he"]) == canonical(it["reference_expr"]), it["id"]


def test_asr_output_with_digits_and_symbols_is_accepted():
    assert normalize("2x + 3 = 7") == "2*x+3=7"
    assert normalize("שניים x ועוד 3 שווה 7") == "2*x+3=7"
    assert normalize("−3 + 4") == "-3+4"
    assert normalize("x²=49") == "x^2=49"
    assert normalize("3/5") == "3/5"


def test_negative_after_operator_is_parenthesised():
    assert normalize("7 - -2") == "7-(-2)"


def test_item_list_shape_and_skill_ids():
    items = asr_spike.load_items()
    assert len(items) >= 60
    from collections import Counter
    assert min(Counter(i["cls"] for i in items).values()) >= 5
    assert len({i["id"] for i in items}) == len(items)
    sm = yaml.safe_load(open(REPO / "projects/agentic-math-tutor/curriculum/v0.3/skill-map.yaml", encoding="utf-8"))
    active = {s["id"] for s in sm["skills"] if not s.get("deprecated")}
    assert {i["skill_id"] for i in items} <= active


def test_scorer_exact_oneedit_and_verdict():
    it = {"reference_expr": "2*x+3=7", "spoken_text_he": "שניים איקס ועוד שלוש שווה שבע"}
    assert score_item(it, it["spoken_text_he"])["exact"]
    s = score_item(it, "שניים איקס ועוד ארבע שווה שבע")
    assert not s["exact"] and s["one_edit"] and s["error_class"] == "number_word"
    rows = [{**it, **score_item(it, it["spoken_text_he"]), "speaker": "tts", "source": "tts", "skill_id": "s", "cls": "c"}]
    assert "NOT DECISIVE" in summarize(rows)["verdict"]
    rows[0]["source"] = "human"
    assert "INVALID" in summarize(rows)["verdict"]


def test_audio_folder_inside_repo_is_refused():
    try:
        asr_spike.assert_outside_repo(REPO / "projects")
    except SystemExit:
        return
    raise AssertionError("repo path was accepted")


def test_no_audio_files_in_repo():
    assert asr_spike.repo_audio_files() == []


if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"):
            f(); print("ok", n)
