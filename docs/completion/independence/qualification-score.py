import json,sys,collections
S=sys.argv[1]; jid=sys.argv[2]
key={k['test_id']:k for k in json.load(open(f'{S}/answer-key.coordinator-only.json'))}
v={x['test_id']:x for x in json.load(open(f'{S}/judge-{jid}.json'))['verdicts']}
assert set(v)==set(key), 'coverage mismatch'
lk=lambda s: 'LINKED' if s in ('SAME_FAMILY','FLAGGED') else 'INDEPENDENT'
for st in ('real','synthetic'):
    cm=collections.Counter(); fi=[]; exact=0; n=0
    for t,k in key.items():
        if k['set']!=st: continue
        n+=1; g=lk(k['gold']); p=lk(v[t]['verdict']); cm[(g,p)]+=1; exact+= (k['gold']==v[t]['verdict'])
        if g=='LINKED' and p=='INDEPENDENT': fi.append((t,k.get('src'),k['gold'],k.get('difficulty'),v[t]['reason'][:90]))
    TL,FI,FL,TI=cm[('LINKED','LINKED')],cm[('LINKED','INDEPENDENT')],cm[('INDEPENDENT','LINKED')],cm[('INDEPENDENT','INDEPENDENT')]
    print(f"{jid} {st}: n={n} agree(linked/indep)={(TL+TI)}/{n} exact-label={exact}/{n} | true-linked={TL} FALSE-INDEPENDENT={FI} false-linked={FL} true-indep={TI} | linked recall={TL}/{TL+FI}")
    for x in fi: print('   FI:',x)
