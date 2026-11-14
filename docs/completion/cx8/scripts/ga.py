import sys,glob,re,os
# usage: ga.py phrase [width] [glob] -> search across fetched/*.txt (whitespace-insensitive)
ph=sys.argv[1]; w=int(sys.argv[2]) if len(sys.argv)>2 else 250; g=sys.argv[3] if len(sys.argv)>3 else '*'
q=re.sub(r'\s+','',ph).lower()
for p in sorted(glob.glob(os.path.join(os.path.dirname(os.path.abspath(__file__)),'fetched',g+'.txt'))):
    t=open(p,errors='replace').read()
    idx=[i for i,c in enumerate(t) if not c.isspace()]
    ns=''.join(t[i] for i in idx).lower()
    j=ns.find(q)
    if j<0: continue
    a=idx[j]; b=idx[j+len(q)-1]
    print('['+os.path.basename(p)[:-4]+'] ...'+t[max(0,a-w//3):b+w].replace('\n',' ')+'...')
