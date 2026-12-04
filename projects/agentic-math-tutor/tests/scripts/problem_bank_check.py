#!/usr/bin/env python3
"""Validation of curriculum v0.4 learning-designer data (cycle 12, extended cycle 14): problem bank, demo subset, personas, ladder config, glossary additions.

Usage: python3 -I tests/scripts/problem_bank_check.py [curriculum_dir]   (default: projects/agentic-math-tutor/curriculum/v0.4 relative to the project; the ladder config is diffed against the previous version directory)
Exit code 1 on any ERROR. WARN lines are reported but do not fail. verify_sympy strings are QA-only and evaluated here on trusted
repository data; the application never evaluates them.
"""
import glob, os, re, sys
import yaml
from sympy import sympify, simplify

NS = {}
exec('from sympy import *', NS)  # isolated namespace for verify_sympy

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.abspath(os.path.join(HERE, '..', '..'))
CUR = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.join(PROJECT, 'curriculum', 'v0.4')
errors, warns = [], []
def err(m): errors.append(m)
def warn(m): warns.append(m)
def load(p): return yaml.safe_load(open(p, encoding='utf-8'))

sm = load(os.path.join(CUR, 'skill-map.yaml'))
gl = load(os.path.join(CUR, 'glossary.yaml'))
mc = load(os.path.join(CUR, 'misconceptions.yaml'))
demo = load(os.path.join(CUR, 'demo-subset.yaml'))
pers = load(os.path.join(CUR, 'personas.yaml'))
lad = load(os.path.join(CUR, 'ladder-config.yaml'))
CURVER = os.path.basename(CUR).lstrip('v')
_prev = sorted((d for d in os.listdir(os.path.dirname(CUR)) if re.fullmatch(r'v\d+\.\d+', d) and tuple(map(int, d[1:].split('.'))) < tuple(map(int, CURVER.split('.'))) and os.path.exists(os.path.join(os.path.dirname(CUR), d, 'ladder-config.yaml'))), key=lambda d: tuple(map(int, d[1:].split('.'))))
lad2 = load(os.path.join(os.path.dirname(CUR), _prev[-1], 'ladder-config.yaml')) if _prev else None
if os.path.exists(os.path.join(os.path.dirname(CUR), 'ladder-config.yaml')): warn('root curriculum/ladder-config.yaml exists; it is superseded (ADR-0004 Amendment 1) and must not be present')

skills = {s['id']: s for s in sm['skills']}
mcs = {m['id']: m for m in mc['misconceptions']}
terms = {t['id']: t for t in gl['terms']}
TEMPLATES = {'function-grapher', 'geometry-construction', 'equation-balancer', 'number-line', 'quick-quiz'}
TRACKS = {'basic', 'standard', 'advanced'}

# ---- glossary
if len(terms) != len(gl['terms']): err('glossary: duplicate term IDs')
for t in gl['terms']:
    if t.get('verified') is not False: err(f"glossary: {t['id']} verified is not false")
    for sid in t.get('skill_ids', []):
        if sid not in skills: err(f"glossary: {t['id']} skill {sid} unknown")

# ---- demo subset
d8 = [s['id'] for s in demo['grades'][8]['skills']]
if len(d8) != 8: err(f'demo-subset: grade 8 has {len(d8)} skills, expected 8')
for g, blk in demo['grades'].items():
    for s in blk['skills']:
        sk = skills.get(s['id'])
        if not sk: err(f"demo-subset: {s['id']} not in skill map"); continue
        if sk.get('deprecated'): err(f"demo-subset: {s['id']} deprecated")
        if g not in sk['grades'] and not (g == 9 and 9 in sk['grades']): err(f"demo-subset: {s['id']} grades {sk['grades']} lacks {g}")
        if not sk.get('misconceptions'): err(f"demo-subset: {s['id']} has no misconception")
        if not sk.get('artifact_templates'): err(f"demo-subset: {s['id']} has no artifact template")
        if sk.get('scope') in ('later', 'moe_only', 'spec_only'): err(f"demo-subset: {s['id']} scope {sk.get('scope')}")
cover = set()
for s in demo['grades'][8]['skills']:
    prim = s['artifact_templates']['primary']
    if prim not in skills[s['id']]['artifact_templates']: err(f"demo-subset: {s['id']} primary {prim} not in skill map templates")
    cover |= {prim, *s['artifact_templates'].get('also', [])}
    if not os.path.exists(os.path.join(CUR, s['problems_file'])): err(f"demo-subset: missing {s['problems_file']}")
if cover != TEMPLATES: err(f'demo-subset: template coverage {sorted(cover)} != five templates')

# ---- problem bank
items, by_skill = {}, {}
mc_partial = 0
nsrc = {}
files = sorted(glob.glob(os.path.join(CUR, 'problems', '*.yaml')))
if len(files) != 8: err(f'problems: {len(files)} files, expected 8')
for f in files:
    d = load(f)
    sid = d['skill_id']
    if sid not in d8: err(f'{os.path.basename(f)}: skill {sid} not in demo-subset grade 8')
    if os.path.basename(f) != sid + '.yaml': err(f'{f}: file name does not match skill_id')
    for it in d['problems']:
        if it['id'] in items: err(f"duplicate id {it['id']}")
        it['_skill'] = sid
        items[it['id']] = it
        by_skill.setdefault(sid, []).append(it)

STRIP = re.compile(r'\$[^$]*\$')
def he_texts(it):
    out = [it['statement']['he']]
    out += [p['he'] for p in it['statement'].get('parts', [])]
    for c in it.get('choices', []):
        if 'he' in c['label']: out.append(c['label']['he'])
    return out
def en_texts(it):
    out = [it['statement']['en']]
    out += [p['en'] for p in it['statement'].get('parts', [])]
    for c in it.get('choices', []):
        if 'en' in c['label']: out.append(c['label']['en'])
    return out
by_he = {}
for t in terms.values():
    for k in ('he', 'he_plural'):
        if t.get(k): by_he.setdefault(t[k], set()).add(t['id'])
HE_SORTED = sorted(by_he, key=len, reverse=True)
def lint_terms(it):
    txt = ' | '.join(STRIP.sub(' ', x) for x in he_texts(it))
    listed = set(it['glossary_terms'])
    for form in HE_SORTED:
        pat = re.compile(r'(?<![א-ת])[הוכלמבש]{0,2}' + r'\s+ה?'.join(re.escape(w) for w in form.split(' ')) + r'(?![א-ת])')
        if pat.search(txt):
            txt = pat.sub(' ', txt)
            if not (by_he[form] & listed):
                err(f"{it['id']}: Hebrew term '{form}' used but none of {sorted(by_he[form])} in glossary_terms")

def canon_equal(a, b):
    try:
        return simplify(sympify(a) - sympify(b)) == 0
    except Exception:
        return str(a).replace(' ', '') == str(b).replace(' ', '')
def eq_equal(a, b):
    try:
        la, ra = a.split('='); lb, rb = b.split('=')
        return canon_equal(ra, rb)
    except Exception:
        return False
def val_equal(atype, a, b):
    if atype == 'equation': return eq_equal(a, b)
    if atype == 'number': return canon_equal(a, b)
    return a.replace(' ', '') == b.replace(' ', '')

REQ = ['id', 'role', 'difficulty', 'tracks', 'format', 'source', 'verified', 'statement', 'glossary_terms', 'answer', 'verify_sympy', 'solution_outline', 'artifact']
for it in items.values():
    i, sid = it['id'], it['_skill']
    for k in REQ:
        if k not in it: err(f'{i}: missing {k}')
    if it['role'] not in ('main', 'check', 'stepping_stone'): err(f'{i}: bad role')
    if it['difficulty'] not in (1, 2, 3): err(f'{i}: bad difficulty')
    if not set(it['tracks']) <= TRACKS or not it['tracks']: err(f'{i}: bad tracks')
    if it['verified'] is not False: err(f'{i}: verified must be false')
    if not re.fullmatch(r'team|grade8-spec \d+\.\d+', it['source']): err(f"{i}: source '{it['source']}' not team or grade8-spec N.N")
    nsrc[it['source']] = nsrc.get(it['source'], 0) + 1
    for lang in ('he', 'en'):
        if not it['statement'].get(lang): err(f'{i}: statement.{lang} empty')
    for x in he_texts(it) + en_texts(it):
        if x.count('$') % 2: err(f'{i}: unbalanced $ in "{x[:40]}"')
        for m in re.findall(r'\$([^$]*)\$', x):
            if re.search(r'[א-ת]', m): err(f'{i}: Hebrew letters inside math "{m}"')
    for x in he_texts(it) + en_texts(it):
        if re.search(r'סינוס|קוסינוס|תאלס|\\sin|\\cos|\\tan|Thales|trigonometr', x, re.I): err(f'{i}: out-of-scope topic in text')
    for t in it['glossary_terms']:
        if t not in terms: err(f'{i}: glossary term {t} unknown')
    lint_terms(it)
    pk = {p['key'] for p in it['statement'].get('parts', [])}
    if it['answer']['type'] == 'multi_part' and pk and set(it['answer']['parts']) != pk:
        err(f'{i}: answer parts {sorted(it["answer"]["parts"])} != statement parts {sorted(pk)}')
    # verify
    try:
        r = eval(it['verify_sympy'], dict(NS))
        if r is not True and r != True: err(f"{i}: verify_sympy is not true ({r})")
    except Exception as e:
        err(f"{i}: verify_sympy error {e}")
    # artifact
    a = it['artifact']
    if a['template'] not in TEMPLATES: err(f'{i}: unknown template')
    elif a['template'] not in skills[sid]['artifact_templates'] and a['template'] not in demo.get('universal_templates', []): err(f"{i}: template {a['template']} not in skill-map templates of {sid}")
    # misconception links
    def chk_mc(m, where):
        if m not in mcs: err(f'{i}: {where} {m} unknown')
        elif sid not in mcs[m]['skill_ids']: err(f'{i}: {where} {m} not linked to {sid}')
    for ce in it.get('common_errors', []):
        chk_mc(ce['mc_id'], 'common_errors')
        w = ce['wrong_answer']
        if isinstance(w, str) and ' or ' not in w and it['answer']['type'] != 'multi_part' and val_equal(it['answer']['type'], w, it['answer']['canonical']):
            err(f'{i}: common error equals the correct answer')
    if it['format'] == 'multiple_choice':
        ch = it.get('choices', [])
        corr = [c for c in ch if c['correct']]
        dis = [c for c in ch if not c['correct']]
        if len(corr) != 1 or not 2 <= len(dis) <= 3: err(f'{i}: needs 1 correct and 2-3 distractors (has {len(corr)}/{len(dis)})')
        if len({c['value'] for c in ch}) != len(ch): err(f'{i}: duplicate choice values')
        if corr and not val_equal(it['answer']['type'], corr[0]['value'], it['answer']['canonical']): err(f'{i}: correct choice != answer')
        seen = {}
        for c in dis:
            if not c.get('mc_id'): err(f"{i}: distractor {c['id']} unmapped")
            else:
                chk_mc(c['mc_id'], f"distractor {c['id']}")
                if c['mc_id'] in seen and seen[c['mc_id']] == c['value']: err(f'{i}: repeated MC with same value')
                seen[c['mc_id']] = c['value']
            if it['answer']['type'] in ('number', 'equation') and val_equal(it['answer']['type'], c['value'], it['answer']['canonical']): err(f"{i}: distractor {c['id']} equals the answer")
            if c.get('mc_fit') not in ('direct', 'partial'): err(f"{i}: distractor {c['id']} mc_fit missing")
            if c.get('mc_fit') == 'partial': mc_partial += 1; warn(f"{i}: distractor {c['id']} is a partial MC fit ({c['mc_id']})")
        if corr and corr[0].get('mc_id') is not None: err(f'{i}: correct choice has mc_id')
    elif it['format'] != 'free_response': err(f'{i}: bad format')
    # pools
    if it['role'] == 'main':
        cp = it.get('check_pool', [])
        if len(cp) < 2: err(f'{i}: check_pool needs at least 2 items')
        for c in cp:
            o = items.get(c)
            if not o: err(f'{i}: check_pool {c} unknown'); continue
            if o['_skill'] != sid: err(f'{i}: check {c} other skill')
            if o['difficulty'] > it['difficulty']: err(f"{i}: check {c} is harder ({o['difficulty']} > {it['difficulty']})")
            if c == i: err(f'{i}: check_pool contains itself')
            if o['role'] == 'stepping_stone': err(f'{i}: check {c} is a stepping stone')
        if len([c for c in cp if items.get(c, {}).get('role') == 'check']) < 2: err(f'{i}: needs at least 2 role=check items in check_pool')
        for c in it.get('stepping_stone_pool', []):
            o = items.get(c)
            if not o: err(f'{i}: stone {c} unknown'); continue
            if o['_skill'] != sid or o['difficulty'] >= it['difficulty']: err(f'{i}: stone {c} not strictly easier, same skill')
        if it['difficulty'] > 1 and not it.get('stepping_stone_pool'): warn(f'{i}: main difficulty>1 without stepping_stone_pool')
        if 'stepping_stone_pool' not in it: err(f'{i}: stepping_stone_pool key missing')

# per-skill structure
rows = []
for sid in d8:
    its = by_skill.get(sid, [])
    mains = [x for x in its if x['role'] == 'main']
    checks = [x for x in its if x['role'] == 'check']
    if len(mains) < 3: err(f'{sid}: fewer than 3 main problems')
    if sorted({x['difficulty'] for x in mains}) != [1, 2, 3]: err(f'{sid}: mains do not cover difficulty 1, 2, 3')
    if not any(x['format'] == 'multiple_choice' for x in its): err(f'{sid}: no multiple-choice item')
    linked = set(skills[sid]['misconceptions'])
    used = {c['mc_id'] for x in its for c in x.get('choices', []) if c.get('mc_id')} | {e['mc_id'] for x in its for e in x.get('common_errors', [])}
    if used != linked: warn(f'{sid}: misconceptions linked {sorted(linked)} vs used {sorted(used)}')
    for tr in TRACKS:
        if not [x for x in mains if tr in x['tracks']]: err(f'{sid}: no main item for track {tr}')
    rows.append((sid, len(mains), len(checks), len(its) - len(mains) - len(checks), sum(1 for x in its if x['format'] == 'multiple_choice')))

# ---- personas
roster = open(os.path.join(PROJECT, 'docs', 'pedagogy', 'personas.md'), encoding='utf-8').read()
md_rows = {}
for line in roster.splitlines():
    m = re.match(r'\|\s*(P\d\d)\s*\|\s*([^|]+)\|\s*(\d)\s*\|\s*(\w+)\s*\|\s*(\w+)\s*\|\s*([^|]+)\|\s*(MC-[\w-]+)\s*\|', line)
    if m: md_rows[m.group(1)] = dict(label=m.group(2).strip(), grade=int(m.group(3)), track=m.group(4), lang=m.group(5), skill=m.group(6).strip(), mc=m.group(7))
neg = set(lad['negative_reply_list']['entries'])
ids = [p['id'] for p in pers['personas']]
if len(set(ids)) != len(ids): err('personas: duplicate ids')
if set(ids) != set(md_rows): err(f'personas: ids {sorted(ids)} != roster {sorted(md_rows)}')
for p in pers['personas']:
    pid = p['id']
    if p.get('synthetic') is not True: err(f'{pid}: not synthetic')
    r = md_rows.get(pid)
    if r:
        if (p['grade'], p['track'], p['language'], p['primary_mc']) != (r['grade'], r['track'], r['lang'], r['mc']): err(f'{pid}: differs from roster table')
        if p['label'] != r['label']: err(f"{pid}: label {p['label']} != {r['label']}")
        if p['skill_id'] not in r['skill']: err(f"{pid}: skill {p['skill_id']} not in roster '{r['skill']}'")
    sk = skills.get(p['skill_id'])
    if not sk or sk.get('deprecated'): err(f"{pid}: skill unknown or deprecated")
    elif p['grade'] not in sk['grades'] and p['skill_id'] != 'geo-8-triangle-similarity': err(f"{pid}: grade {p['grade']} not in skill grades {sk['grades']}")
    if p['primary_mc'] not in mcs or p['skill_id'] not in mcs[p['primary_mc']]['skill_ids']: err(f"{pid}: primary_mc not linked to skill")
    inl = {x['id']: x for x in p.get('inline_problems', [])}
    def resolve(ref):
        if 'ref' in ref:
            if ref['ref'] not in items: err(f"{pid}: ref {ref['ref']} not in bank"); return None
            if items[ref['ref']]['_skill'] != p['skill_id']: err(f"{pid}: ref {ref['ref']} other skill")
            return items[ref['ref']]
        if ref['inline'] not in inl: err(f"{pid}: inline {ref['inline']} undefined"); return None
        return inl[ref['inline']]
    op = resolve(p['scenario']['opening'])
    if 'stepping_stone' in p['scenario']: resolve(p['scenario']['stepping_stone'])
    for x in inl.values():
        for t in x['glossary_terms']:
            if t not in terms: err(f"{pid}: inline glossary term {t} unknown")
        for ce in x.get('common_errors', []):
            if ce['mc_id'] not in mcs or p['skill_id'] not in mcs[ce['mc_id']]['skill_ids']: err(f"{pid}: inline MC {ce['mc_id']} not linked to skill")
    seqs = [t['seq'] for t in p['scenario']['turns']]
    if seqs != list(range(1, len(seqs) + 1)): err(f'{pid}: turn seq not 1..n')
    for t in p['scenario']['turns']:
        st = t['student']
        if st.get('mc_id') and (st['mc_id'] not in mcs or p['skill_id'] not in mcs[st['mc_id']]['skill_ids']): err(f"{pid}: turn {t['seq']} MC not linked")
        if st['kind'] == 'negative_reply' and st.get('list_entry') not in neg: err(f"{pid}: turn {t['seq']} negative reply not in ladder list")
        if st['kind'] == 'stated_preference' and st['preference_type'] not in ('worked_examples', 'try_alone', 'hints_sooner'): err(f'{pid}: bad preference type')
        if t['pause'] not in lad['logging']['duration_buckets']: err(f"{pid}: turn {t['seq']} bad pause bucket")
        for k in ('check_item', 'example_item', 'followup_item'):
            if k in t:
                o = resolve(t[k])
                if k == 'check_item' and o is not None and 'ref' in t[k] and op is not None and 'check_pool' in op and t[k]['ref'] not in op['check_pool']: err(f"{pid}: check item {t[k]['ref']} not in opening check_pool")
                if k == 'followup_item' and o is not None and 'ref' in t[k] and 'check_pool' in op and t[k]['ref'] not in op['check_pool']: err(f"{pid}: follow-up {t[k]['ref']} not in opening check_pool")
        for e in t['expect']:
            if e['event'] not in lad['logging']['events']: err(f"{pid}: event {e['event']} not in allow-list")
            if e['event'] == 'threshold_adjusted':
                f = e['fields']; lo, hi = lad['ranges'][f['parameter']]
                if not lo <= f['new'] <= hi: err(f"{pid}: threshold {f['parameter']} {f['new']} outside range")
            for k in e.get('fields', {}):
                if e['event'] in lad['logging']['events'] and k not in lad['logging']['events'][e['event']] and not k.endswith('_include'):
                    if not (e['event'] == 'rung_transition' and k.startswith('trigger_signal_ids')):
                        err(f"{pid}: field {k} not allowed on event {e['event']}")
    for line in re.findall(r'(?:utterance|intent)_?\w*', 'x'): pass
    if not p['assertions']: err(f'{pid}: no assertions')

# ---- cycle 14 additions (QA N-5, N-6, N-8)
pos = {}
for it in items.values():
    if it['format'] == 'multiple_choice':
        ci = [c['correct'] for c in it['choices']].index(True)
        pos[ci] = pos.get(ci, 0) + 1
        if it['choices'][ci]['id'] != 'abcd'[ci]: err(f"{it['id']}: choice ids must follow list position (N-5)")
        if it['answer']['type'] == 'enum' and it['answer']['canonical'] != it['choices'][ci]['id']: err(f"{it['id']}: enum canonical != correct choice id")
if len(pos) < 2 or max(pos.values()) > 0.6 * sum(pos.values()): err(f'MC correct-position distribution is skewed: {pos} (N-5)')
print('MC correct position (list index):', dict(sorted(pos.items())))
WEAK = {'True', '1', 'true'}
for it in items.values():
    v = it['verify_sympy'].strip()
    if v in WEAK or re.fullmatch(r'\d+\s*(!=|==|<|>)\s*\d+', v): err(f"{it['id']}: verify_sympy '{v}' is a constant, not a re-derivation (N-6)")
for it in items.values():
    if it['role'] == 'main' and it['difficulty'] >= 2:
        pool = it.get('stepping_stone_pool', [])
        stones = [x for x in pool if items[x]['role'] == 'stepping_stone']
        if len(pool) < 2 or not stones: err(f"{it['id']}: stepping_stone_pool needs >= 2 items incl. a role stepping_stone item (N-8), has {pool}")
print('skills with a stepping_stone item:', sorted({it['_skill'] for it in items.values() if it['role'] == 'stepping_stone'}))

# ---- ladder
EXTRA_ALLOWED = {'logging'}  # logging.events may only gain entries
# Deliberate additive field changes per event (v0.6, D-S2-13): an existing event may gain exactly these fields and lose none.
ALLOWED_EVENT_FIELD_ADDITIONS = {'problem_closed': {'role'}}
if lad2:
    for k in lad2:
        if k in ('ladder_config_version', 'bound_curriculum_version'): continue
        if k == 'logging':
            for ek, ev in lad2['logging'].items():
                if ek == 'events':
                    for en, ef in ev.items():
                        new = lad['logging']['events'].get(en)
                        if new == ef: continue
                        if not isinstance(new, list) or not isinstance(ef, list): err(f'ladder: logging.events.{en} changed vs previous version'); continue
                        lost, gained = set(ef) - set(new), set(new) - set(ef)
                        if lost: err(f'ladder: logging.events.{en} lost fields {sorted(lost)} vs previous version')
                        if gained - ALLOWED_EVENT_FIELD_ADDITIONS.get(en, set()): err(f'ladder: logging.events.{en} gained undeclared fields {sorted(gained - ALLOWED_EVENT_FIELD_ADDITIONS.get(en, set()))} vs previous version')
                elif lad['logging'].get(ek) != ev: err(f'ladder: logging.{ek} changed vs previous version')
        elif lad.get(k) != lad2[k]: err(f'ladder differs from previous version on existing key {k}')
if lad['ladder_config_version'] != CURVER or lad['bound_curriculum_version'] != CURVER: err('ladder version fields do not equal the curriculum directory version')
ae = lad.get('artifact_events')
if ae:
    for en in ('artifact_shown', 'artifact_event', 'artifact_failed'):
        if en not in lad['logging']['events']: err(f'ladder: {en} missing from logging.events')
    for en in ('artifact_shown', 'artifact_event', 'artifact_failed'):
        bad = set(lad['logging']['events'].get(en, [])) & set(ae['forbidden_fields'])
        if bad: err(f'ladder: {en} has forbidden fields {sorted(bad)}')
    if lad['logging'].get('content_allowed') is not False: err('ladder: content_allowed must be false')
    if set(ae['template_id_values']) != TEMPLATES: err('ladder: artifact_events.template_id_values != template ids')
    rowtypes = {r['type'] for r in lad.get('teacher_view_row_types', {}).get('rows', [])}
    for need in ('escalation', 'de_escalation', 'stepping_stone', 'check_question', 'worked_example', 'artifact_interaction', 'threshold_adjustment'):
        if need not in rowtypes: err(f'ladder: teacher_view_row_types lacks {need}')
    for r in lad.get('teacher_view_row_types', {}).get('rows', []):
        for ev in r['from_events']:
            if ev not in lad['logging']['events']: err(f"ladder: row {r['type']} uses unknown event {ev}")
if lad['easier_question']['stepping_stone']['enter_when']['max_guided_steps_used'] != lad['default']['min_guided_steps'] - 1: err('max_guided_steps_used != min_guided_steps - 1')
m = lad['mastery']
if not (0 < m['struggling_at'] < m['mastered_at'] <= 1) or m['window'] < 1: err('mastery thresholds inconsistent')

print('Problem bank: %d items in %d files' % (len(items), len(files)))
print('%-34s %5s %6s %6s %4s' % ('skill', 'main', 'check', 'stone', 'MC'))
for r in rows: print('%-34s %5d %6d %6d %4d' % r)
print('roles:', {r: sum(1 for x in items.values() if x['role'] == r) for r in ('main', 'check', 'stepping_stone')})
print('difficulty:', {d: sum(1 for x in items.values() if x['difficulty'] == d) for d in (1, 2, 3)})
print('formats:', {f: sum(1 for x in items.values() if x['format'] == f) for f in ('free_response', 'multiple_choice')})
print('sources:', nsrc)
print('MC distractors: %d total, %d partial fit' % (sum(len([c for c in x.get('choices', []) if not c['correct']]) for x in items.values()), mc_partial))
print('glossary: %d terms, %d verified' % (len(terms), sum(1 for t in terms.values() if t.get('verified') is True)))
print('personas:', len(pers['personas']), '| demo grade 8 persona gaps:', [s['id'] for s in demo['grades'][8]['skills'] if s['persona_gap']])
for w in warns: print('WARN', w)
for e in errors: print('ERROR', e)
print('RESULT:', 'FAIL (%d errors)' % len(errors) if errors else 'PASS', '| %d warnings' % len(warns))
sys.exit(1 if errors else 0)
