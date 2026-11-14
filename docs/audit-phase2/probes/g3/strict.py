exec(open('cov.py').read().split("bl=json.load")[0].replace("print(o, dict(r))","pass").replace("print('TOTAL',dict(tot))",""))
for minw in (20,25):
    res=Counter(); per=Counter()
    for cid,c in CON.items():
        if cid in RES: continue
        ms=[q for q in A[cid] if q['question_type']=='scenario' and q['difficulty'] in('medium','hard') and len(q['prompt'].split())>=minw]
        ok=distinct(ms)>=2
        res[ok]+=1
        if not ok: per[c['obj']]+=1
    print('min words',minw,'applied',res[True],'below',res[False], dict(sorted(per.items(),key=lambda x:[int(y) for y in x[0].split('.')])))
