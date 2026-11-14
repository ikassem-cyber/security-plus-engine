exec(open('load.py').read())
import re
def norm(t): return re.sub(r'[^a-z0-9 ]','',t.lower()).split()
W={q['question_id']:set(w for w in norm(q['prompt']) if len(w)>2) for q in Q}
byid={q['question_id']:q for q in Q}
ids=sorted(W)
exact=defaultdict(list)
for q in Q: exact[' '.join(norm(q['prompt']))].append(q['question_id'])
ex=[v for v in exact.values() if len(v)>1]
print('exact prompt dups',len(ex),ex[:20])
opt=defaultdict(list)
for q in Q: opt[tuple(sorted(' '.join(norm(o)) for o in q['options']))].append(q['question_id'])
os_=[v for v in opt.values() if len(v)>1]
print('identical option sets',len(os_))
for v in os_: print('  ',v,[byid[i].get('purpose','assessment')[:5] for i in v],[byid[i]['correct_answer'] for i in v], '|', byid[v[0]]['prompt'][:90], '||', byid[v[1]]['prompt'][:90])
# near-dup prompts
pairs=[]
for i,a in enumerate(ids):
    wa=W[a]
    if len(wa)<4: continue
    for b in ids[i+1:]:
        wb=W[b]
        if len(wb)<4: continue
        j=len(wa&wb)/len(wa|wb)
        if j>=0.6: pairs.append((round(j,2),a,b))
pairs.sort(reverse=True)
print('near-dup prompt pairs (J>=0.6):',len(pairs))
pc=Counter()
for j,a,b in pairs:
    pa,pb=byid[a].get('purpose','assessment'),byid[b].get('purpose','assessment')
    pc[(pa[:5],pb[:5],'sameconcept' if byid[a]['concept_id']==byid[b]['concept_id'] else 'diffconcept')]+=1
print(pc)
for j,a,b in pairs[:60]:
    qa,qb=byid[a],byid[b]
    same_key= qa['options'][qa['correct_answer']-1].lower()==qb['options'][qb['correct_answer']-1].lower()
    print(j,a,qa.get('purpose','assessment')[:5],qa['concept_id'],b,qb.get('purpose','assessment')[:5],qb['concept_id'],'samekeytext' if same_key else '', '|',qa['prompt'][:80],'||',qb['prompt'][:80])
