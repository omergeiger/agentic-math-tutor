"""Scoring for the ASR spike. Primary metric (decides the bar, OQ-14 option a): first-pass exact
match of the canonical expression. Secondary: one-edit (at most one token edit), algebraic
equivalence (sympy, optional), Hebrew WER, error class, per skill, per speaker."""
import re
from collections import defaultdict
from normalizer import canonical, tokens, edit_distance, normalize

BAR = 0.80  # PRD AC-09.2 / OQ-04 option (a)


def error_class(hyp, ref):
    if re.search(r"[<>]", ref) != re.search(r"[<>]", hyp) or ("<=" in ref) != ("<=" in hyp):
        return "relation"
    if ("(-" in ref) != ("(-" in hyp) or (ref.count("-") != hyp.count("-")):
        return "negative_sign"
    if ref.count("/") != hyp.count("/"):
        return "fraction_structure"
    if re.findall(r"[a-z]+", ref) != re.findall(r"[a-z]+", hyp):
        return "variable_name"
    if re.findall(r"\d+(?:\.\d+)?", ref) != re.findall(r"\d+(?:\.\d+)?", hyp):
        return "number_word"
    if re.findall(r"[+*^=%,]", ref) != re.findall(r"[+*^=%,]", hyp):
        return "operator"
    return "other"


def equivalent(hyp, ref):
    try:
        import sympy
        from sympy.parsing.sympy_parser import parse_expr
    except Exception:
        return None
    def p(e):
        e = e.replace("^", "**").replace("deg", "").replace("%", "*0.01")
        if "=" in e and not re.search(r"[<>]", e):
            l, r = e.split("=", 1)
            if "," in r:
                return None
            return parse_expr(l) - parse_expr(r)
        if re.search(r"[<>]|,", e):
            return None
        return parse_expr(e)
    try:
        a, b = p(hyp), p(ref)
        if a is None or b is None:
            return None
        return bool(sympy.simplify(a - b) == 0 or sympy.simplify(a + b) == 0)
    except Exception:
        return None


def wer(hyp_words, ref_words):
    if not ref_words:
        return 0.0
    return edit_distance(hyp_words, ref_words) / len(ref_words)


def score_item(item, hyp_text):
    """item: dict with reference_expr, spoken_text_he. hyp_text: raw ASR output."""
    ref = canonical(item["reference_expr"])
    hyp = normalize(hyp_text)
    exact = hyp == ref
    one_edit = edit_distance(tokens(hyp), tokens(ref)) <= 1
    return {
        "exact": exact,
        "one_edit": one_edit,
        "equivalent": equivalent(hyp, ref) if not exact else True,
        "wer": wer(hyp_text.split(), item["spoken_text_he"].split()),
        "error_class": None if exact else error_class(hyp, ref),
        "canonical_hyp": hyp,
    }


def summarize(rows):
    """rows: list of dicts with item fields + score fields + speaker, source (tts|human)."""
    def rate(rs, key):
        return sum(1 for r in rs if r[key]) / len(rs) if rs else float("nan")
    out = {"n": len(rows), "exact": rate(rows, "exact"), "one_edit": rate(rows, "one_edit"),
           "mean_wer": sum(r["wer"] for r in rows) / len(rows) if rows else float("nan")}
    eq = [r for r in rows if r["equivalent"] is not None]
    out["equivalent"] = rate(eq, "equivalent") if eq else None
    for key in ("skill_id", "cls", "speaker"):
        g = defaultdict(list)
        for r in rows:
            g[r[key]].append(r)
        out["by_" + key] = {k: {"n": len(v), "exact": rate(v, "exact")} for k, v in sorted(g.items())}
    errs = defaultdict(int)
    for r in rows:
        if r["error_class"]:
            errs[r["error_class"]] += 1
    out["errors"] = dict(errs)
    sources = {r["source"] for r in rows}
    out["sources"] = sorted(sources)
    if sources == {"human"}:
        n_spk = len({r["speaker"] for r in rows})
        out["verdict"] = ("PASS" if out["exact"] >= BAR else "FAIL") + f" (bar {BAR:.0%}, first-pass exact, {n_spk} speakers)"
        if len(rows) < 60 or n_spk < 3:
            out["verdict"] += "; INVALID for AC-09.2: needs >= 60 utterances and >= 3 speakers"
    else:
        out["verdict"] = "NOT DECISIVE: includes non-human (TTS) audio; does not count toward OQ-04 or the bar"
    return out
