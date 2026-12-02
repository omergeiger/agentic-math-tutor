"""Read-only v0.5 checks: misconceptions.yaml against skill-map, glossary, catalog md, PRD ID consistency."""
import yaml, re, os, collections
R = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')) + '/'
sm = yaml.safe_load(open(R+'curriculum/v0.3/skill-map.yaml'))
gl = yaml.safe_load(open(R+'curriculum/v0.3/glossary.yaml'))
mc = yaml.safe_load(open(R+'curriculum/v0.3/misconceptions.yaml'))
md = open(R+'docs/pedagogy/misconceptions.md').read()
prd = open(R+'docs/PRD.md').read()
sk = sm['skills']; idset = {s['id'] for s in sk}; act = {s['id'] for s in sk if not s.get('deprecated')}
terms = {t['id']: t for t in gl['terms']}
M = mc['misconceptions']
print('entries', len(M), 'dup ids', [i for i, c in collections.Counter(m['id'] for m in M).items() if c > 1])
mdids = set(re.findall(r'^\|\s*(?:\d+\s*\|\s*)?(MC-[a-z0-9-]+)\s*\|', md, re.M))
yids = {m['id'] for m in M}
print('yaml-not-md', sorted(yids-mdids), 'md-not-yaml', sorted(mdids-yids))
mref = {m for s in sk for m in s.get('misconceptions', [])}
print('skillmap refs not in yaml', sorted(mref-yids), 'yaml not referenced', sorted(yids-mref))
heb = re.compile(r'[֐-׿]')
print('missing name_he', [m['id'] for m in M if not m.get('name_he') or not heb.search(m['name_he'])])
print('missing name_en', [m['id'] for m in M if not m.get('name_en')])
print('verified true', [m['id'] for m in M if m.get('verified') is not False])
print('domain bad', [m['id'] for m in M if m['domain'] not in ('numbers-operations', 'algebra', 'geometry')])
print('skill ids unresolved', [(m['id'], x) for m in M for x in m['skill_ids'] if x not in idset])
print('skill ids deprecated', [(m['id'], x) for m in M for x in m['skill_ids'] if x in idset and x not in act])
# bidirectional consistency skill-map <-> yaml skill_ids
smlinks = {(s['id'], x) for s in sk for x in s.get('misconceptions', [])}
ylinks = {(x, m['id']) for m in M for x in m['skill_ids']}
print('links in skillmap not yaml', sorted(smlinks-ylinks)[:10], len(smlinks-ylinks))
print('links in yaml not skillmap', sorted(ylinks-smlinks)[:10], len(ylinks-smlinks))
# domain matches linked skill domain
sd = {s['id']: s['domain'] for s in sk}
print('domain mismatch', [(m['id'], m['domain'], sorted({sd[x] for x in m['skill_ids']})) for m in M if {sd.get(x) for x in m['skill_ids']} != {m['domain']}][:10])
# glossary_terms resolve and he/he_plural occurs in name_he
unres = []; notin = []; nogloss = []
for m in M:
    gt = m.get('glossary_terms') or []
    if not gt: nogloss.append(m['id'])
    for g in gt:
        if g not in terms: unres.append((m['id'], g)); continue
        t = terms[g]; forms = [t.get('he'), t.get('he_plural')]
        forms = [f for f in forms if f]
        if not any(f in m['name_he'] for f in forms): notin.append((m['id'], g, forms))
print('glossary_terms unresolved', unres)
print('glossary term he form not in name_he', len(notin), notin[:12])
print('no glossary_terms', nogloss)
# forms with niqqud/ prefix tolerance: strip leading ה/ו/ל/ב/מ
def loose(f, name):
    return any(p+f in name for p in ('', 'ה', 'ו', 'ל', 'ב', 'מ', 'ש', 'כ'))
print('not even loose', [(i, g) for i, g, fs in notin if not any(loose(f, [m for m in M if m['id'] == i][0]['name_he']) for f in fs)])
# source forms
def k(s):
    s = str(s)
    return 'team' if s == 'team' else 'MoE' if s.startswith('MoE ') else 'grade8-spec' if s.startswith('grade8-spec ') else 'BAD:'+s
print('source kinds', collections.Counter(k(m.get('source')) for m in M))
print('bad sources', [(m['id'], m.get('source')) for m in M if k(m.get('source')).startswith('BAD')])
print('also_supported_by', collections.Counter(str(m.get('also_supported_by'))[:12] for m in M if m.get('also_supported_by')))
# name_he words not in glossary: report words (rough)
print('Latin in name_he', [(m['id'], m['name_he']) for m in M if re.search('[A-Za-z]', m['name_he'])][:10])
# demo subset
dem = sm.get('grade8_demo_subset_proposal')
print('demo block keys', list(dem.keys()) if isinstance(dem, dict) else type(dem))
sub = dem.get('skills') if isinstance(dem, dict) else None
if sub:
    sub = [x['id'] if isinstance(x, dict) else x for x in sub]
    by = {s['id']: s for s in sk}
    for sid in sub:
        n = len(by[sid].get('misconceptions', []))
        print(' demo', sid, 'MCs', n, 'scope', by[sid].get('scope'))
# PRD ACs
defs = re.findall(r'\*\*(AC-[A-Z0-9.\-]+)\*\*|^\|\s*(AC-[A-Z0-9.\-]+)\s*\|', prd, re.M)
print('PRD AC-19.6 mentions', len(re.findall('AC-19.6', prd)))
refs = set(re.findall(r'AC-(?:NFR-)?\d+\.\d+', prd))
print('distinct AC ids referenced', len(refs))
