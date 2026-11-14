exec(open('load.py').read())
def words(t): return {w for w in re.findall(r"[a-z0-9]+",t.lower()) if len(w)>3}
def distinct(qs,th=0.5):
    kept=[]
    for q in qs:
        w=words(q['prompt'])
        if all(len(w&k)/max(len(w|k),1)<th for k in kept): kept.append(w)
    return len(kept)
A=defaultdict(list);K=defaultdict(list)
for q in Q:
    (K if q.get('purpose')=='knowledge_check' else A)[q['concept_id']].append(q)
# mapping sanity: questions whose concept not in CON or objective mismatch
bad=[q['question_id'] for q in Q if q['concept_id'] not in CON or CON[q['concept_id']]['obj']!=q['objective_id']]
print('mapping mismatches',bad[:10],len(bad))
print('questions on reserved',[q['question_id'] for q in Q if q['concept_id'] in RES])
pbqc=defaultdict(list)
for p in P:
    for c in p['concept_ids']: pbqc[c].append(p['pbq_id'])
acrc=defaultdict(list)
for e in ACR:
    for c in e['concept_ids']: acrc[c].append(e['entry_id'])
rows=defaultdict(lambda:Counter())
tot=Counter()
for cid,c in CON.items():
    if cid in RES: continue
    o=c['obj'];r=rows[o];a=A[cid]
    r['concepts']+=1
    r['assess']+=len(a); r['kc']+=len(K[cid])
    fe=sum(q['difficulty'] in('easy','foundational') for q in a)
    r['c_found_assess']+= fe>0
    r['c_kc']+= len(K[cid])>0
    r['c_found_any']+= (fe>0 or len(K[cid])>0)
    r['c_no_found_no_kc']+= (fe==0 and len(K[cid])==0)
    ms=[q for q in a if q['question_type']=='scenario' and q['difficulty'] in('medium','hard')]
    r['c_applied']+= distinct(ms)>=2
    r['c_applied_raw']+= len(ms)>=2
    r['c_hard']+= any(q['difficulty']=='hard' for q in a)
    r['c_pbq']+= cid in pbqc
    fam=[COMP[x]['pbq_skill_family'] for x in acrc[cid] if COMP.get(x,{}).get('pbq_skill_family')]
    r['c_pbqfam_nopbq']+= bool(fam) and cid not in pbqc
    r['c_none']+= len(a)==0
    r['c_official_term_only']+= MOD.get(cid,{}).get('definition_basis')=='official_term_only'
    r['c_untaught']+= cid not in MOD
for o in sorted(rows,key=lambda s:[int(x) for x in s.split('.')]):
    r=rows[o]; tot.update(r)
    print(o, dict(r))
print('TOTAL',dict(tot))

bl=json.load(open('/home/kassemi/projects/security-plus-engine/docs/content-backlog.json'))
mine={o:{'scenario_diversity':r['concepts']-r['c_applied'],'foundational_assessment':r['concepts']-r['c_found_assess'],'hard_coverage':r['concepts']-r['c_hard'],'pbq_coverage':r['c_pbqfam_nopbq'],'unverified_definitions':r['c_official_term_only']} for o,r in rows.items()}
for b in bl['backlog']:
    o=b['objective_id']
    if o in mine:
        for k,v in mine[o].items():
            if b['counts'][k]!=v: print('DIFF',o,k,b['counts'][k],v)
amb=[e for e in ACR if e['disposition'] in('ambiguous','unresolved')]
print('amb rows',len(amb),Counter(e['disposition'] for e in amb), Counter(e['disposition'] for e in ACR))
links=sum(max(1,len({c.split('-')[0] for c in e['concept_ids']})) for e in amb); print('links',links)
for e in amb: print(e['entry_id'],e['term'],e['disposition'],e['concept_ids'],e['rationale'][:150])
