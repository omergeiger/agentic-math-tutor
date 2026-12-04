#!/usr/bin/env python3
"""Validation of app/backend/data/mock_replies.yaml (authored mock scenarios, cycle 18; learning-designer data check).

Usage: python3 -I tests/scripts/mock_scenarios_check.py [curriculum_dir]   (default: the highest curriculum/vX.Y)
Exit code 1 on any ERROR. Checks: default layer shape (the layer the current provider reads), one scenario per persona, step order and
rung_after equal to personas.yaml, he/en parity, {term:} and {item:} placeholders resolve, no hand-typed glossary Hebrew term, math
balanced, no forbidden words (session wording, rung/MC ids, em dash), no final answer in steps tagged no_final_answer, artifact params
valid against the template policy (student-acting modes before rung 4; show_solution only at rung 4 or in a worked example).
"""
import os, re, sys
import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.abspath(os.path.join(HERE, '..', '..'))
root = os.path.join(PROJECT, 'curriculum')
if len(sys.argv) > 1: CUR = os.path.abspath(sys.argv[1])
else:
    vs = sorted((d for d in os.listdir(root) if re.fullmatch(r'v\d+\.\d+', d)), key=lambda d: tuple(map(int, d[1:].split('.'))))
    CUR = os.path.join(root, vs[-1])
errors, warns = [], []
def err(m): errors.append(m)
def warn(m): warns.append(m)
load = lambda p: yaml.safe_load(open(p, encoding='utf-8'))

mock = load(os.path.join(PROJECT, 'app', 'backend', 'data', 'mock_replies.yaml'))
gl = load(os.path.join(CUR, 'glossary.yaml'))
pers = load(os.path.join(CUR, 'personas.yaml'))
terms = {t['id']: t for t in gl['terms']}
bank = {}
for f in os.listdir(os.path.join(CUR, 'problems')):
    if f.endswith('.yaml'):
        for p in load(os.path.join(CUR, 'problems', f))['problems']: bank[p['id']] = p
persona = {p['id']: p for p in pers['personas']}
inline = {ip['id']: ip for p in pers['personas'] for ip in p.get('inline_problems', [])}
items = {**bank, **inline}
HEB = r'א-ת'
heb_terms = sorted({t['he'] for t in terms.values() if len(t['he']) >= 3} | {t['he_plural'] for t in terms.values() if t.get('he_plural') and len(t['he_plural']) >= 3}, key=len, reverse=True)
FORBID = [(re.compile(r'סשן'), 'session wording (use שיחה)'), (re.compile(r'\bsession\b', re.I), 'session wording (use conversation)'),
          (re.compile(r'\bMC-'), 'misconception id in student text'), (re.compile(r'\brung\b', re.I), 'rung in student text'),
          (re.compile(r'—'), 'em dash'), (re.compile(r'[\U0001F300-\U0001FAFF☀-➿]'), 'emoji'),
          (re.compile(r'מבחן|הסלמה'), 'forbidden label (C-9, F-8)'), (re.compile(r'worked.example', re.I), 'mode name in student text (AC-16.5)'),
          (re.compile(r'דוגמאות פתורות')  , 'mode label in student text (AC-16.5)')]

# Hebrew attached prefixes before a word: optional ו, then optional כש / מש / ש, then optional one of ב כ ל מ, then optional ה
# (so ב, ל, ה, ו, מ, ש, כש, מה, בה, וה, ולכש ... match; a letter run inside a verb such as שמוכפל does not).
PREFIX = r'ו?(?:כש|מש|ש)?[בכלמ]?ה?'
# Glossary lookup (ladder doc section 9, D-S2-12; replaces the deny-list). Hebrew math words that scenarios may need, QA-curated: when one appears
# inline (with an optional prefix) it must be an entry of some glossary term's `he_forms`; otherwise it is an unglossaried math word. A glossary
# term's own `he` / `he_plural` stays forbidden inline (placeholder rule above). Unknown math words not in this candidate list are not detectable
# by code: Hebrew scenario lines still need teacher review. Extend the candidates when review finds another word.
HE_FORMS = {f for t in terms.values() for f in (t.get('he_forms') or [])}
MATH_WORD_CANDIDATES = ['מחסרים', 'לבודד', 'בודדו', 'מבודדים', 'בידוד', 'מחלקים', 'מכפילים', 'כופלים', 'מוציאים', 'מתהפך', 'מחברים', 'הופכים',
                        'מחסר', 'מחלק', 'כופל', 'מוציא', 'הופך', 'נחסר', 'נחלק', 'נכפול', 'נחבר', 'סכום', 'הפרש', 'מכפלה', 'מנה']

def strip_math(s): return re.sub(r'\$\$.*?\$\$|\$.*?\$', ' ', s, flags=re.S)
def spans(s): return [m.group(1) or m.group(2) for m in re.finditer(r'\$\$(.*?)\$\$|\$(.*?)\$', s, flags=re.S)]
def norm(m): return re.sub(r'\s+', '', m).replace('\\ge', '>=').replace('\\le', '<=').replace('\\cdot', '*')

def check_text(where, lang, s):
    if not isinstance(s, str) or not s.strip(): err(f'{where} {lang}: empty text'); return
    for m in re.finditer(r'\{(term|item):([A-Za-z0-9_-]+)\}', s):
        kind, ident = m.groups()
        if kind == 'term' and ident not in terms: err(f'{where} {lang}: unknown glossary term {ident}')
        if kind == 'item' and ident not in items: err(f'{where} {lang}: unknown item {ident}')
    left = re.sub(r'\{(term|item|problem)[^}]*\}', ' ', s)
    if re.search(r'\{[^}]*\}', strip_math(left)): err(f'{where} {lang}: unresolved placeholder syntax')
    if strip_math(left).count('$') or left.count('$') % 2: err(f'{where} {lang}: unbalanced $')
    for pat, why in FORBID:
        if pat.search(s): err(f'{where} {lang}: {why}')
    if lang == 'he':
        text = strip_math(left)
        for w in heb_terms:
            if re.search(rf'(?<![{HEB}]){PREFIX}{re.escape(w)}(?![{HEB}])', text): err(f'{where} he: hand-typed glossary term "{w}" (use the {{term:id}} placeholder; prefixed forms count)')
        for w in MATH_WORD_CANDIDATES:
            if w in HE_FORMS: continue
            if re.search(rf'(?<![{HEB}]){PREFIX}{re.escape(w)}(?![{HEB}])', text): err(f'{where} he: Hebrew math word "{w}" is not a glossary he_forms entry (rephrase with a glossary {{term:id}} or add it to the glossary as verified: false)')
        if re.search(r'[A-Za-z]{3,}', text): warn(f'{where} he: Latin words outside math: {re.findall(r"[A-Za-z]{3,}", text)}')
    if re.search(r'[^\x00-\x7F]', strip_math(left)) and lang == 'en' and re.search(rf'[{HEB}]', s): err(f'{where} en: Hebrew letters in English text')

# ---- layer 1 (the only layer the current provider reads)
for k in ('skill_id', 'problem_id', 'opening', 'replies', 'status', 'version'):
    if k not in mock: err(f'default layer: missing {k}')
if mock.get('problem_id') not in bank: err('default layer: problem_id not in the bank')
if mock.get('status') == 'placeholder': err('default layer: still marked placeholder')
rep = mock['replies']
if len(rep['he']) != len(rep['en']): err('default layer: he and en reply counts differ')
if len(rep['he']) not in (1, 2, 4): err('default layer: reply count must divide 4 (backend test: reply(0) == reply(4))')
if not any('$$' in r for r in rep['en']): err('default layer: no display-math reply (backend test expects one)')
if not rep['en'][0].startswith("Let's think"): err("default layer: en reply 0 must start with \"Let's think\" (backend test)")
for lang in ('he', 'en'):
    for i, r in enumerate(rep[lang]):
        check_text(f'default.replies[{i}]', lang, r)
        if '{item:' in r: err(f'default.replies[{i}] {lang}: {{item:}} is not resolved by the current provider')

# ---- layer 2
scs = {s['persona_id']: s for s in mock.get('scenarios', [])}
if set(scs) != set(persona): err(f'scenarios cover {sorted(scs)} but personas are {sorted(persona)}')
ids = [s['id'] for s in mock.get('scenarios', [])]
if len(ids) != len(set(ids)): err('duplicate scenario ids')
LADDER_COVER = set()
def answer_forms(it):
    a = it['answer']; out = set()
    if a['type'] == 'multi_part': return out
    c = str(a['canonical']).replace(' ', '')
    out.add(c)
    if a['type'] == 'number': out |= {f'x={c}', f'AB={c}'}
    if a['type'] == 'inequality': out.add(c.replace('>=', '>=').replace('<=', '<='))
    return out
for pid, sc in scs.items():
    P = persona.get(pid)
    if not P: continue
    if sc['skill_id'] != P['skill_id']: err(f'{pid}: skill_id differs from personas.yaml')
    turns = P['scenario']['turns']
    steps = sc['steps']
    if len(steps) != len(turns): err(f'{pid}: {len(steps)} steps but {len(turns)} persona turns')
    LADDER_COVER |= set(sc.get('covers', []))
    opening = P['scenario']['opening']; oid = opening.get('ref') or opening.get('inline')
    scen_items = {oid}
    for st in steps:
        for m in st['messages']:
            for lang in ('he', 'en'):
                for x in re.findall(r'\{item:([A-Za-z0-9_-]+)\}', m.get(lang, '')): scen_items.add(x)
    leak = set()
    for i in scen_items:
        if i in items: leak |= {f for f in answer_forms(items[i])}
    for n, st in enumerate(steps, 1):
        where = f'{pid} step {n}'
        t = turns[n - 1] if n - 1 < len(turns) else None
        if st['after_turn'] != n: err(f'{where}: after_turn {st["after_turn"]} != {n}')
        if t and st['rung_after'] != t.get('rung_after', st['rung_after']): err(f'{where}: rung_after {st["rung_after"]} != personas.yaml {t.get("rung_after")}')
        if t and (t['student']['kind'] == 'idle') != (st.get('trigger') == 'idle'): err(f'{where}: trigger idle must match the persona turn kind')
        tags = st.get('tags', [])
        rung = st['rung_after']
        if not st.get('messages'): err(f'{where}: no messages'); continue
        for j, m in enumerate(st['messages']):
            w = f'{where} msg {j}'
            if m.get('kind') not in ('tutor', 'stepping_stone', 'check_question'): err(f'{w}: bad kind')
            for lang in ('he', 'en'):
                check_text(w, lang, m.get(lang))
                if m.get('kind') == 'check_question' and not re.fullmatch(r'\{item:[A-Za-z0-9_-]+\}', m.get(lang, '')): err(f'{w} {lang}: a check_question bubble is exactly one {{item:id}} (divider is the only cue)')
            a = m.get('artifact')
            if a:
                if a['template'] not in ('function-grapher', 'geometry-construction', 'equation-balancer', 'number-line', 'quick-quiz'): err(f'{w}: bad template')
                mode = a.get('mode'); reveals = mode in ('show_solution', 'reveal_answer')
                allowed = rung == 4 or 'worked_example' in tags
                if reveals and not allowed: err(f'{w}: revealing mode {mode} before rung 4 outside worked-example mode')
                if a['template'] == 'equation-balancer' and rung < 2: err(f'{w}: equation-balancer is not offered at rung 1')
                if a['template'] == 'equation-balancer' and 'alg-8-inequality-1var' == sc['skill_id']: err(f'{w}: equation-balancer is not mapped to alg-8-inequality-1var (OQ-31)')
                if not (a.get('from_problem') or a.get('params')): err(f'{w}: artifact needs from_problem or params')
                if a.get('from_problem') and a['from_problem'] not in bank: err(f'{w}: from_problem not in the bank')
                if a.get('params') and a['template'] == 'number-line':
                    pr = a['params']
                    if pr['range'][0] >= pr['range'][1]: err(f'{w}: bad range')
                    for pt in pr.get('points', []) + [float(eval(x)) for x in pr.get('mark', []) if re.fullmatch(r'-?\d+(\.\d+)?', x)]:
                        if not pr['range'][0] <= pt <= pr['range'][1]: err(f'{w}: value {pt} outside range')
            if 'no_final_answer' in tags or (rung <= 3 and 'worked_example' not in tags and m.get('kind') == 'tutor' and not any(t.startswith('acknowledge') or t == 'check_passed' or t.startswith('followup_success') for t in tags)):
                if rung <= 3 and m.get('kind') == 'tutor':
                    for lang in ('he', 'en'):
                        for sp in spans(m[lang]):
                            ns = norm(sp)
                            if ns in leak: err(f'{w} {lang}: final answer or its form "{sp.strip()}" before rung 4')
                    if 'no_final_answer' in tags and sum(m[lang].count('?') for lang in ('he',)) > 2: warn(f'{w}: more than 2 questions in one rung 1/2 message')
        # rung 4 only in P05, as the entry conditions require
        if rung == 4 and not (pid == 'P05' and n == 8): err(f'{where}: rung 4 outside the P05 entry step')
    # structural expectations
    tagset = {t for st in steps for t in st.get('tags', [])}
    if 'rung_4_full_worked_solution' in tagset and pid != 'P05': err(f'{pid}: full solution outside P05')
    last_checks = [m for st in steps for m in st['messages'] if m['kind'] == 'check_question']
    if not last_checks and pid != 'P03' and False: pass
    if pid not in ('P08',) and not last_checks: err(f'{pid}: no check_question bubble (D9 3b)')
need = {'rung_1', 'rung_2', 'rung_3a_stepping_stone', 'rung_4', 'check_after_success', 'worked_example_mode'}
if need - LADDER_COVER: err(f'coverage missing: {sorted(need - LADDER_COVER)}')
print(f'mock_replies: default layer {len(rep["he"])} replies; {len(scs)} scenarios, {sum(len(s["steps"]) for s in scs.values())} steps, curriculum {os.path.basename(CUR)}')
for w in warns: print('WARN', w)
for e in errors: print('ERROR', e)
print('RESULT:', 'FAIL' if errors else 'PASS', f'| {len(warns)} warnings')
sys.exit(1 if errors else 0)
