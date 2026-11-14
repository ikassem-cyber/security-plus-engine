import json,sys
R='/home/kassemi/projects/security-plus-engine/'
inv={r['concept_id']:r for r in json.load(open(R+'docs/completion/cx8/inventory.json'))['definitions']}
d=json.load(open(R+f'src/security_plus_engine/data/curriculum/objective_{sys.argv[1].replace(".","_")}.json'))
for c in d['concepts']:
  i=inv.get(c['concept_id'],{})
  print(c['concept_id'],'|',c['name'],'|',('LACK' if i.get('lacks_inspected_primary_source') else 'ok'),'|',i.get('prior_category','')[:20],'|',len(i.get('question_ids',[])))
  print('   ',c['definition'])
