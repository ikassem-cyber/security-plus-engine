import sys,re
p,ph=sys.argv[1],sys.argv[2]; w=int(sys.argv[3]) if len(sys.argv)>3 else 300; n=int(sys.argv[4]) if len(sys.argv)>4 else 3
t=open(p).read()
idx=[i for i,c in enumerate(t) if not c.isspace()]
ns=''.join(t[i] for i in idx).lower()
q=re.sub(r'\s+','',ph).lower()
s=0;k=0
while k<n:
    j=ns.find(q,s)
    if j<0: break
    a=idx[j]; b=idx[j+len(q)-1]
    print('>>',t[max(0,a-w//3):b+w]); s=j+1; k+=1
