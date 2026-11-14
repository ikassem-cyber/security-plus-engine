exec(open('load.py').read())
A=[q for q in Q if q.get('purpose','assessment')=='assessment']
def qn(q): return int(q['question_id'][1:])
def grp(q):
    n=qn(q)
    if 2351<=n<=2611: return 'hardbank'
    if 2217<=n<=2350: return 'supplement'
    if 'acronym' in q['_file']: return 'acr_batch'
    return 'core'
# longest-option bias
for g in ['core','supplement','hardbank']:
    qs=[q for q in A if grp(q)==g]
    L=sum(1 for q in qs if max(range(4),key=lambda i:len(q['options'][i]))==q['correct_answer']-1 and sorted(len(o) for o in q['options'])[-1]>sorted(len(o) for o in q['options'])[-2])
    S=sum(1 for q in qs if min(range(4),key=lambda i:len(q['options'][i]))==q['correct_answer']-1)
    pw=[len(q['prompt'].split()) for q in qs]
    print(g,len(qs),'correct strictly longest %.2f'%(L/len(qs)),'correct shortest %.2f'%(S/len(qs)),'median prompt words',sorted(pw)[len(pw)//2], Counter(q['difficulty'] for q in qs))
# short 'scenario' medium items
short=[q for q in A if q['question_type']=='scenario' and q['difficulty'] in('medium','hard') and len(q['prompt'].split())<20]
print('scenario-labeled medium/hard with prompt <20 words:',len(short), Counter(grp(q) for q in short), Counter(q['objective_id'][0] for q in short))
short15=[q for q in A if q['question_type']=='scenario' and q['difficulty'] in('medium','hard') and len(q['prompt'].split())<15]
print('<15 words',len(short15))
