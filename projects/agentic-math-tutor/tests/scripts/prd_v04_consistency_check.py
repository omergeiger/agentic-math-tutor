import yaml,re,sys,collections
import os; R=os.path.abspath(os.path.join(os.path.dirname(__file__),'..','..'))+'/'
sm=yaml.safe_load(open(R+'curriculum/v0.3/skill-map.yaml'))
gl=yaml.safe_load(open(R+'curriculum/v0.3/glossary.yaml'))
print('skill-map top keys',list(sm.keys()))
sk=sm['skills']; ids=[s['id'] for s in sk]
act=[s for s in sk if not s.get('deprecated')]; dep=[s for s in sk if s.get('deprecated')]
print('skills',len(sk),'active',len(act),'dep',len(dep),'dup ids',[i for i,c in collections.Counter(ids).items() if c>1])
anch=sm.get('assumed_prior_knowledge'); print('anchors',len(anch) if anch else None)
print('domains used',collections.Counter(s['domain'] for s in sk))
print('bad grades',[s['id'] for s in act if not s.get('grades') or any(g not in (7,8,9) for g in s['grades'])])
for g in (7,8,9): print('active incl grade',g,sum(1 for s in act if g in s['grades']))
print('deprecated',[(s['id'],s.get('replaced_by')) for s in dep])
idset=set(ids); actset={s['id'] for s in act}
print('dep replaced_by resolves to active',[ (s['id'],s.get('replaced_by') in actset) for s in dep])
# prereqs
bad=[(s['id'],p) for s in sk for p in s.get('prerequisites',[]) if p not in idset and not p.startswith('g6-')]
print('unresolved prereqs',bad)
print('active -> deprecated prereq',[(s['id'],p) for s in act for p in s.get('prerequisites',[]) if p in {d['id'] for d in dep}])
anchids={a['id'] for a in anch} if isinstance(anch,list) else set()
print('g6 prereqs unresolved',[(s['id'],p) for s in sk for p in s.get('prerequisites',[]) if p.startswith('g6-') and p not in anchids])
# strand
strands=sm.get('strands'); print('strands block',strands)
sp=[s['id'] for s in sk if s.get('strand')]
print('strand skills',len(sp),collections.Counter((s['strand'],s['domain']) for s in sk if s.get('strand')))
# sources
def kind(src):
    if src is None: return 'MISSING'
    src=str(src)
    if src=='unverified': return 'unverified'
    if src.startswith('MoE math_7_9.pdf'): return 'MoE'
    if src.startswith('grade8-spec'): return 'grade8-spec'
    return 'OTHER:'+src[:50]
print('skill source kinds',collections.Counter(kind(s.get('source')) for s in sk))
print('OTHER skills',[(s['id'],s.get('source')) for s in sk if kind(s.get('source')).startswith('OTHER') or kind(s.get('source'))=='MISSING'][:10])
# misconceptions
md=open(R+'docs/pedagogy/misconceptions.md').read()
mcdef=set(re.findall(r'^\|\s*(?:\d+\s*\|\s*)?(MC-[a-z0-9-]+)\s*\|',md,re.M))
print('MC defined',len(mcdef))
mcref={m for s in sk for m in s.get('misconceptions',[])}
print('MC refs in skill-map',len(mcref),'unresolved',sorted(mcref-mcdef),'defined-not-referenced',sorted(mcdef-mcref))
# MC skill ids in catalog
rows=re.findall(r'^\|\s*(?:\d+\s*\|\s*)?(MC-[a-z0-9-]+)\s*\|\s*([^|]+)\|',md,re.M)
bs=[(m,x.strip()) for m,s in rows for x in s.split(',') if x.strip() not in idset]
print('catalog skill ids unresolved',bs)
print('catalog -> deprecated skill',[(m,x.strip()) for m,s in rows for x in s.split(',') if x.strip() in {d['id'] for d in dep}])
# MC he/en names? 
print('catalog columns sample header:',[l for l in md.splitlines() if l.startswith('| ID') or l.startswith('| No.')])
print('hebrew in catalog',bool(re.search(r'[֐-׿]',md)))
# glossary
terms=gl['terms']; print('terms',len(terms),'verified',sum(1 for t in terms if t.get('verified')))
print('gloss skill_ids unresolved',[(t['id'],x) for t in terms for x in t.get('skill_ids',[]) if x not in idset])
print('gloss -> deprecated',[(t['id'],x) for t in terms for x in t.get('skill_ids',[]) if x in {d['id'] for d in dep}])
print('gloss source kinds',collections.Counter(kind(t.get('source')) for t in terms))
print('gloss OTHER',[(t['id'],t.get('source')) for t in terms if kind(t.get('source')).startswith('OTHER') or kind(t.get('source'))=='MISSING'][:8])
print('gloss dup ids',[i for i,c in collections.Counter(t['id'] for t in terms).items() if c>1])
print('gloss strand',collections.Counter(t.get('strand') for t in terms))
print('gloss domain',collections.Counter(t.get('domain') for t in terms))
# personas
pd=open(R+'docs/pedagogy/personas.md').read()
pskills=set(re.findall(r'\b((?:num|alg|geo)-\d-[a-z0-9-]+)',pd)); print('persona skills unresolved',sorted(pskills-idset),'deprecated',sorted(pskills&{d['id'] for d in dep}))
pmc=set(re.findall(r'MC-[a-z0-9-]+',pd)); print('persona MC unresolved',sorted(pmc-mcdef))
# demo subset
ds=sm['grade8_demo_subset_proposal']['skills']; dsi=[x['id'] for x in ds]
byid={s['id']:s for s in sk}
for x in ds:
    s=byid.get(x['id'])
    print('DS',x['id'],'active' if s and not s.get('deprecated') else 'BAD','MC',len(s.get('misconceptions',[])) if s else None,'tpl',s.get('artifact_templates') if s else None,'persona',x['persona'][:10])
ex=sm['grade8_demo_subset_proposal']['excluded_from_demo']; print('excluded unresolved',[e for e in ex if e not in idset])
print('scope of subset',[(i,byid[i].get('scope'),kind(byid[i].get('source')),byid[i].get('conflict')) for i in dsi])
print('subset templates union',sorted({t for i in dsi for t in byid[i].get('artifact_templates',[])}))
# PRD refs
prd=open(R+'docs/PRD.md').read()
prdsk=set(re.findall(r'`((?:num|alg|geo)-\d-[a-z0-9-]+)`',prd)); print('PRD skill ids unresolved',sorted(prdsk-idset))
print('PRD MC refs',set(re.findall(r'MC-[a-z0-9-]+',prd))-mcdef)
# scope field
print('scope counts',collections.Counter(s.get('scope') for s in sk))
print('subset prereqs outside?',[(i,p) for i in dsi for p in byid[i].get('prerequisites',[]) if p not in dsi and p in idset])
# grade8 skills for D-14
print('conflicts',[c.get('id') for c in sm.get('grade8_conflicts',[])] if isinstance(sm.get('grade8_conflicts'),list) else list(sm.get('grade8_conflicts',{}).keys()))
print('scope_limits',sm.get('grade8_scope_limits') if len(str(sm.get('grade8_scope_limits')))<1500 else 'long')
# PRD AC / US id integrity
us=re.findall(r'^### (US-\d+)',prd,re.M); print('US',len(us),us[0],us[-1])
acdef=re.findall(r'^- (AC-[A-Z0-9]+\.\d+(?:\.\d+)?)\b',prd,re.M)
acdef+= re.findall(r'^  - (AC-NFR-5\.1)',prd,re.M)
print('AC defs',len(acdef),'dups',[a for a,c in collections.Counter(acdef).items() if c>1])
ui=[a for a in acdef if re.match(r'AC-(1[6-9]|2\d)\.',a)]; print('UI ACs',len(ui))
new=['AC-06.4','AC-06.5','AC-06.6','AC-08.5','AC-10.9','AC-11.5','AC-11.6','AC-11.7','AC-11.8']; print('curr ACs',len(new),[n for n in new if n not in acdef])
# story/AC mismatch
for a in acdef: pass
# referenced ACs not defined
refs=set(re.findall(r'AC-\d\d\.\d+',prd))
print('ACs referenced but undefined',sorted(refs-set(acdef)))
# ranges "AC-X to Y" expansions in traceability
tr=prd.split('### AC traceability')[1].split('## 6.')[0]
covered=set()
for m in re.finditer(r'AC-(\d\d)\.(\d+)(?:\s*(?:to|-)\s*(?:AC-)?(?:\d\d\.)?(\d+))?',tr):
    n,a,b=m.group(1),int(m.group(2)),m.group(3)
    for k in range(a,(int(b) if b else a)+1): covered.add(f'AC-{n}.{k}')
# also "AC-01.1, 01.4" style
for m in re.finditer(r'(?<![\w.-])(\d\d)\.(\d)(?!\d)',tr):
    pass
rows=[l for l in tr.splitlines() if l.startswith('| AC')]
for l in rows:
    first=l.split('|')[1]
    for m in re.finditer(r'(?:AC-)?(\d\d)\.(\d+)',first): covered.add(f'AC-{m.group(1)}.{int(m.group(2))}')
    m=re.search(r'AC-(\d\d)\.(\d+) to (?:\d\d\.)?(\d+)',first)
    if m:
        for k in range(int(m.group(2)),int(m.group(3))+1): covered.add(f'AC-{m.group(1)}.{k}')
print('ACs not in traceability',sorted(set(a for a in acdef if a.startswith('AC-') and not a.startswith('AC-NFR'))-covered))
# US coverage in each US count
cnt=collections.Counter(re.match(r'AC-(\d\d)',a).group(1) for a in acdef if not a.startswith('AC-NFR')); print(sorted(cnt.items()))
print('DS ids',re.findall(r'^- (DS-\d+)',prd,re.M))
