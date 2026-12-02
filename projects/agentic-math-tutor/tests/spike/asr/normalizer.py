"""Spoken Hebrew math -> canonical expression string.

Shared by every ASR candidate so spike results transfer to the production normalizer
(docs/feasibility-notes.md section 1.5). Pure functions, no I/O, no network.

Canonical form: no spaces, explicit '*', lowercase variables, a negative operand after a binary
operator is parenthesised (7-(-2)), fractions 'a/b', powers '^n', roots 'sqrt(...)', percent '%',
degrees 'deg', Greek names spelled out (alpha, beta), '=', '<', '>', '<=', '>=', ',' between
statements. ASR output that already contains digits or symbols is accepted as is.
"""
import re

UNITS = {
    "אפס": 0, "אחד": 1, "אחת": 1, "שניים": 2, "שתיים": 2, "שנים": 2, "שתים": 2, "שני": 2, "שתי": 2,
    "שלוש": 3, "שלושה": 3, "ארבע": 4, "ארבעה": 4, "חמש": 5, "חמישה": 5, "שש": 6, "שישה": 6,
    "שבע": 7, "שבעה": 7, "שמונה": 8, "תשע": 9, "תשעה": 9,
}
TENS = {"עשר": 10, "עשרה": 10, "עשרים": 20, "שלושים": 30, "ארבעים": 40, "חמישים": 50, "שישים": 60,
        "שבעים": 70, "שמונים": 80, "תשעים": 90}
HUNDREDS = {"מאה": 100, "מאתיים": 200}
TEEN_WORD = {"עשר", "עשרה"}
FRACTION_DEN = {"שלישים": 3, "שליש": 3, "רבעים": 4, "רבע": 4, "חמישיות": 5, "שישיות": 6, "שביעיות": 7,
                "שמיניות": 8, "תשיעיות": 9, "עשיריות": 10}
VARS = {"איקס": "x", "אקס": "x", "וואי": "y", "זד": "z", "אי": "a", "בי": "b", "סי": "c", "די": "d",
        "אלפא": "alpha", "אלפה": "alpha", "בטא": "beta", "גמא": "gamma"}
OPS = {"ועוד": "+", "פלוס": "+", "מינוס": "-", "פחות": "-", "כפול": "*", "חלקי": "/", "שווה": "=", "וגם": ","}
IGNORED = {"זווית", "הוא", "היא", "הערך", "של_"}
SYMBOL_SUBS = [("−", "-"), ("–", "-"), ("×", "*"), ("·", "*"), ("÷", "/"), ("≥", ">="), ("≤", "<="),
               ("²", "^2"), ("³", "^3"), ("°", "deg"), ("√", " sqrt "), ("π", "pi")]
NIQQUD = re.compile(r"[֑-ׇ]")
TOKEN = re.compile(r"[א-ת]+|[a-zA-Z]+|\d+(?:\.\d+)?|<=|>=|[+\-*/=<>^%(),]")
PREFIXES = "למוהב"


def _clean(text):
    text = NIQQUD.sub("", text)
    for a, b in SYMBOL_SUBS:
        text = text.replace(a, b)
    text = text.replace("-", " - ").replace("־", " ")  # maqaf and hyphen split
    text = text.replace("״", "").replace("׳", "").replace("'", "").replace('"', "")
    # Hebrew-Indic / Arabic-Indic digits to ASCII
    text = text.translate({ord(c): str(i) for i, c in enumerate("٠١٢٣٤٥٦٧٨٩")})
    return text


def _known(w):
    return (w in UNITS or w in TENS or w in HUNDREDS or w in FRACTION_DEN or w in VARS or w in OPS
            or w in ("חצי", "בריבוע", "בשלישית", "בחזקת", "שורש", "ריבועי", "של", "אחוז", "אחוזים", "מעלות",
                     "מעלה", "גדול", "קטן", "או", "סוגריים", "פותחים", "סוגרים", "מאות", "נקודה", "מ", "ל"))


def _strip_prefix(w):
    """Hebrew one-letter prefixes (ל, מ, ו, ה, ב) glued to a known word; exact matches win."""
    if _known(w):
        return w
    if len(w) > 2 and w[0] in PREFIXES and _known(w[1:]):
        return w[1:]
    return w


def _hebrew_words(text):
    out = []
    for t in TOKEN.findall(_clean(text)):
        if re.fullmatch(r"[א-ת]+", t):
            out.append(_strip_prefix(t))
        elif re.fullmatch(r"[a-zA-Z]+", t):
            out.append(t.lower())
        else:
            out.append(t)
    return out


def normalize(text):
    w = _hebrew_words(text)
    # relation words first
    merged, i = [], 0
    while i < len(w):
        a = w[i]
        nxt = w[i + 1] if i + 1 < len(w) else None
        nxt2 = w[i + 2] if i + 2 < len(w) else None
        if a in ("גדול", "קטן") and nxt == "או" and nxt2 == "שווה":
            merged.append(">=" if a == "גדול" else "<="); i += 3
        elif a in ("גדול", "קטן"):
            merged.append(">" if a == "גדול" else "<"); i += 1
            if i < len(w) and w[i] == "מ":
                i += 1
        elif a == "שווה" and nxt == "ל":
            merged.append("="); i += 2
        elif a == "שורש":
            merged.append("SQRT"); i += 1
            if i < len(w) and w[i] == "ריבועי":
                i += 1
            if i < len(w) and w[i] == "של":
                i += 1
        elif a == "סוגריים" and nxt in ("פותחים", "פותח"):
            merged.append("("); i += 2
        elif a == "סוגריים" and nxt in ("סוגרים", "סוגר"):
            merged.append(")"); i += 2
        elif a in ("פותחים", "סוגרים"):
            i += 1
        elif a in ("זווית", "הוא", "היא", "הערך"):
            i += 1
        else:
            merged.append(a); i += 1
    # numbers, fractions, powers
    toks, i = [], 0
    while i < len(merged):
        a = merged[i]
        if a in UNITS or a in TENS or a in HUNDREDS:
            val, i = _parse_number(merged, i)
            # decimal
            if i < len(merged) and merged[i] == "נקודה":
                i += 1
                digits = ""
                while i < len(merged) and merged[i] in UNITS and UNITS[merged[i]] <= 9:
                    digits += str(UNITS[merged[i]]); i += 1
                toks.append(("num", f"{val}.{digits}"))
            elif i < len(merged) and merged[i] in FRACTION_DEN:
                toks.append(("num", f"{val}/{FRACTION_DEN[merged[i]]}")); i += 1
            else:
                toks.append(("num", str(val)))
        elif a == "חצי":
            toks.append(("num", "1/2")); i += 1
        elif a in ("שליש", "רבע"):
            toks.append(("num", f"1/{FRACTION_DEN[a]}")); i += 1
        elif a in VARS:
            toks.append(("var", VARS[a])); i += 1
        elif a in OPS:
            toks.append(("op", OPS[a])); i += 1
        elif a == "בריבוע":
            toks.append(("op", "^")); toks.append(("num", "2")); i += 1
        elif a == "בשלישית":
            toks.append(("op", "^")); toks.append(("num", "3")); i += 1
        elif a == "בחזקת":
            toks.append(("op", "^")); i += 1
        elif a in ("אחוז", "אחוזים"):
            toks.append(("unit", "%")); i += 1
        elif a in ("מעלות", "מעלה"):
            toks.append(("unit", "deg")); i += 1
        elif a == "SQRT":
            toks.append(("sqrt", "sqrt")); i += 1
        elif a in (">", "<", ">=", "<="):
            toks.append(("op", a)); i += 1
        elif re.fullmatch(r"\d+(?:\.\d+)?", a):
            if i + 1 < len(merged) and merged[i + 1] in FRACTION_DEN:  # '3 חמישיות' (digits from the ASR)
                toks.append(("num", f"{a}/{FRACTION_DEN[merged[i + 1]]}")); i += 2
            else:
                toks.append(("num", a)); i += 1
        elif re.fullmatch(r"[a-z]+", a):
            toks.append(("var", a)); i += 1
        elif a in "+-*/=^%(),":
            if a == "%":
                toks.append(("unit", "%"))
            elif a in "(":
                toks.append(("lp", "("))
            elif a == ")":
                toks.append(("rp", ")"))
            else:
                toks.append(("op", a))
            i += 1
        elif a == "(":
            toks.append(("lp", "(")); i += 1
        else:
            i += 1  # unknown word: dropped (counts as an error against the reference)
    return _emit(toks)


def _parse_number(w, i):
    """Parse a run of Hebrew number words starting at i. Returns (value, next_index)."""
    v = 0
    first = True
    while i < len(w):
        a = w[i]
        if a in HUNDREDS:
            if v != 0:
                break
            v = HUNDREDS[a]
        elif a in TENS and a in TEEN_WORD:
            if first or not (1 <= v <= 9) or v >= 10:
                if first:
                    v = 10
                else:
                    break
            else:
                v += 10  # unit + 'esre' = teen
        elif a in TENS:
            if v == 0 or v % 100 == 0 and v >= 100:
                v += TENS[a]
            else:
                break
        elif a in UNITS:
            if v == 0:
                v = UNITS[a]
            elif v >= 10 and v % 10 == 0:
                v += UNITS[a]
            else:
                break
        elif a == "מאות" and 1 <= v <= 9 and not first:
            v *= 100
            first = False; i += 1
            # allow tens/units after "four hundred"
            continue
        else:
            break
        first = False
        i += 1
    return v, i


def _emit(toks):
    # wrap sqrt operand
    out = []
    i = 0
    while i < len(toks):
        k, v = toks[i]
        if k == "sqrt" and i + 1 < len(toks) and toks[i + 1][0] in ("num", "var"):
            out.append(("num", f"sqrt({toks[i + 1][1]})")); i += 2
            continue
        out.append((k, v)); i += 1
    # parenthesise a negative operand that follows a binary operator
    res = []
    i = 0
    while i < len(out):
        k, v = out[i]
        prev = res[-1] if res else None
        if (k == "op" and v == "-" and prev and prev[0] == "op" and prev[1] in "+-*/^"
                and i + 1 < len(out) and out[i + 1][0] in ("num", "var")):
            res.append(("lp", "(")); res.append(("op", "-")); res.append(out[i + 1]); res.append(("rp", ")"))
            i += 2
            continue
        res.append((k, v)); i += 1
    # implicit multiplication
    s = []
    for j, (k, v) in enumerate(res):
        if s:
            pk, pv = s[-1]
            left_operand = pk in ("num", "var", "rp") or (pk == "unit" and pv == "%" and False)
            right_start = k in ("var", "lp") or (k == "num" and pk in ("rp",))
            if left_operand and right_start and not (pk == "var" and k == "lp"):
                s.append(("op", "*"))
        s.append((k, v))
    return "".join(v for _, v in s)


def canonical(ref):
    """Canonicalise a reference expression string (strips spaces, lowercases)."""
    return re.sub(r"\s+", "", ref).lower()


def tokens(expr):
    return re.findall(r"[a-z]+|\d+(?:\.\d+)?|<=|>=|[^\sa-z0-9]", expr)


def edit_distance(a, b):
    prev = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        cur = [i]
        for j, y in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (x != y)))
        prev = cur
    return prev[-1]
