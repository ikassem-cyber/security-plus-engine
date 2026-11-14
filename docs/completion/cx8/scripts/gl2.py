import sys
for p in sys.argv[1:]:
    t=open(p).read(); i=t.find('Definition'); j=t.find(' About See the identified')
    n=p.split('/')[-1][5:-4]
    print('==',n,'::',(t[i+13:j][:int(__import__('os').environ.get('W','260'))] if i>=0 else 'NO DEFINITION (acronym-only/redirect)'))
