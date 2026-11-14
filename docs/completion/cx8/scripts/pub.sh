#!/bin/bash
# usage: pub.sh DOM RECMOD -> build to out/, check that existing repo records are unchanged, publish json+md, copy scripts
set -e
S=/tmp/claude-1000/-home-kassemi-projects-security-plus-engine/1a3c9bed-3e34-42d6-bf58-2645480502c5/scratchpad
R=/home/kassemi/projects/security-plus-engine; C=$R/docs/completion/cx8
mkdir -p $S/out
python3 -I $S/build.py $R $S/out $1 $2 > $S/out/summary.txt
python3 -I - $C/d$1-verification.json $S/out/d$1-verification.json <<'PY'
import json,sys,os
new=json.load(open(sys.argv[2]))
if new['problems']: sys.exit('PROBLEMS: '+str(new['problems']))
if os.path.exists(sys.argv[1]):
    old={r['concept_id']:r for r in json.load(open(sys.argv[1]))['definitions']}
    nn={r['concept_id']:r for r in new['definitions']}
    bad=[k for k in old if nn.get(k)!=old[k]]
    if bad: sys.exit('EXISTING RECORDS CHANGED: '+str(bad))
    print('existing unchanged:',len(old),'total now:',len(nn))
else: print('new file, total', len(new['definitions']))
PY
cp $S/out/d$1-verification.json $C/
python3 -I $S/md.py $R $1
cp $S/totext.py $S/dd.py $S/$2.py $S/sources.py $S/build.py $S/md.py $S/ga.py $S/glf.sh $S/df.sh $S/pub.sh $C/scripts/
python3 -c "import json;print(json.load(open('$C/d$1-verification.json'))['summary'])"
