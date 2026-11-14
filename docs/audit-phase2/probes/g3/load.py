import json,glob,os,re
from collections import defaultdict,Counter
R='/home/kassemi/projects/security-plus-engine/src/security_plus_engine/data/'
Q=[]
for f in sorted(glob.glob(R+'questions/domain_*.json')):
    for q in json.load(open(f)): q['_file']=os.path.basename(f); Q.append(q)
P=[p for f in sorted(glob.glob(R+'pbqs/*.json')) for p in json.load(open(f))]
BP=json.load(open(R+'sy0_701_objectives.json'))
RES=set(BP['history_compatibility']['equivalent_concept_ids'])
CON={}
for d in BP['domains']:
    for o in d['objectives']:
        for c in o['concepts']:
            CON[c['concept_id']]=dict(c,obj=o['id'])
MOD={}
for f in glob.glob(R+'curriculum/objective_*.json'):
    m=json.load(open(f))
    for c in m['concepts']: MOD[c['concept_id']]=c
ACR=json.load(open(R+'sy0_701_acronyms.json'))['entries']
COMP={e['entry_id']:e for e in json.load(open(R+'sy0_701_acronym_competency.json'))['entries']}
OFF=json.load(open(R+'sy0_701_official_items.json'))
