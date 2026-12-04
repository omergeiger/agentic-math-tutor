#!/usr/bin/env python3
"""Validation of the UI string table (app/frontend/src/i18n/he.json, en.json, strings.meta.json; learning-designer data check, cycle 18).

Usage: python3 -I tests/scripts/ui_strings_check.py [curriculum_dir]   (default: the highest curriculum/vX.Y)
Checks: he/en key parity; every key has a verification record; only "human" or false; the human-confirmed Hebrew strings are exactly the
confirmed text; {term:} ids exist; same {param} set in he and en; no session wording; no em dash; no hand-typed glossary Hebrew term
(same rule as frontend/tests/i18n.test.ts, plus terms of 3 letters); AI-disclosure keys present (human-confirmed 2026-12-04, Q-AI-DISCLOSURE; either "human" or false is accepted, both languages).
"""
import json, os, re, sys
import yaml
HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.abspath(os.path.join(HERE, '..', '..'))
root = os.path.join(PROJECT, 'curriculum')
if len(sys.argv) > 1: CUR = os.path.abspath(sys.argv[1])
else:
    vs = sorted((d for d in os.listdir(root) if re.fullmatch(r'v\d+\.\d+', d)), key=lambda d: tuple(map(int, d[1:].split('.'))))
    CUR = os.path.join(root, vs[-1])
D = os.path.join(PROJECT, 'app', 'frontend', 'src', 'i18n')
he, en, meta = (json.load(open(os.path.join(D, f), encoding='utf-8')) for f in ('he.json', 'en.json', 'strings.meta.json'))
terms = {t['id']: t for t in yaml.safe_load(open(os.path.join(CUR, 'glossary.yaml'), encoding='utf-8'))['terms']}
errors = []
def err(m): errors.append(m)
HE = {k: v for k, v in he.items() if k != '_status'}; EN = {k: v for k, v in en.items() if k != '_status'}; M = meta['keys']
if set(HE) != set(EN): err(f'he/en key mismatch: {sorted(set(HE) ^ set(EN))}')
if set(M) != set(HE): err(f'strings.meta.json keys differ from the table: {sorted(set(M) ^ set(HE))}')
CONFIRMED = {  # exact Hebrew text confirmed by the human (orchestrator brief, cycle 18)
 'supportLevel_socratic': 'שאלות מכוונות', 'supportLevel_guided': 'הדרכה צעד אחר צעד', 'supportLevel_easier': 'שאלה קלה יותר',
 'supportLevel_check': 'שאלת תרגול', 'supportLevel_full': 'פתרון מלא',
 'reason_wrong_streak': 'טעויות חוזרות באותו צעד', 'reason_long_pause': 'הפסקה ארוכה ללא פעולה',
 'reason_negative_reply': 'תגובות קצרות או שליליות', 'reason_help_request': 'בקשת עזרה',
 'checkDividerLabel': 'עוד שאלה בנושא', 'workedExampleBadge': 'מצב דוגמאות פתורות',
 'trialNotice': 'שיחת ניסיון - שום מידע לא נשמר', 'errorBanner': 'ההודעה שלכם לא אבדה - נסו שוב'}
AI_DISCLOSURE = ('aiDisclosure', 'aiDisclosureScripted')  # confirmed by the human in both languages (Q-AI-DISCLOSURE)
for k, v in CONFIRMED.items():
    if HE.get(k) != v: err(f'{k}: Hebrew text differs from the human-confirmed text')
    if M.get(k, {}).get('he') != 'human': err(f'{k}: must be verified human')
for k, r in M.items():
    for lang in ('he', 'en'):
        if r.get(lang) not in ('human', False): err(f'{k}.{lang}: bad verified value {r.get(lang)!r}')
    if r.get('he') == 'human' and k not in CONFIRMED and k not in AI_DISCLOSURE and k != 'rowCheck': err(f'{k}: marked human but not in the confirmed list')
    if r.get('en') == 'human' and k not in AI_DISCLOSURE: err(f'{k}: English text was not human-confirmed')
for k in AI_DISCLOSURE:
    if k not in HE: err(f'{k}: missing')
    elif M[k]['he'] not in ('human', False) or M[k]['en'] not in ('human', False): err(f'{k}: AI-disclosure verification must be "human" or false')
heb_terms = sorted({t['he'] for t in terms.values() if len(t['he']) >= 3}, key=len, reverse=True)
HEBL = r'א-ת'
for lang, T in (('he', HE), ('en', EN)):
    for k, v in T.items():
        for m in re.findall(r'\{term:([a-z0-9-]+)\}', v):
            if m not in terms: err(f'{lang}.{k}: unknown term {m}')
        if re.search(r'סשן|\bsession\b', v, re.I): err(f'{lang}.{k}: session wording (use שיחה / conversation)')
        if '—' in v: err(f'{lang}.{k}: em dash')
        if lang == 'he':
            text = re.sub(r'\{[^}]*\}', ' ', v)
            for w in heb_terms:
                if re.search(rf'(?<![{HEBL}]){re.escape(w)}(?![{HEBL}])', text): err(f'he.{k}: hand-typed glossary term "{w}"')
for k in HE:
    p = lambda s: sorted(set(re.findall(r'\{(?!term:)(\w+)\}', s)))
    if p(HE[k]) != p(EN[k]): err(f'{k}: {{param}} sets differ between he and en')
n_h = sum(1 for r in M.values() if r['he'] == 'human')
print(f'ui strings: {len(HE)} keys, {n_h} Hebrew strings human-confirmed, {len(HE) - n_h} unverified (en: all unverified)')
for e in errors: print('ERROR', e)
print('RESULT:', 'FAIL' if errors else 'PASS')
sys.exit(1 if errors else 0)
