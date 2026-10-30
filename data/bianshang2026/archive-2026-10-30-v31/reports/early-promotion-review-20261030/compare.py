from pathlib import Path
import json
P=Path(__file__).parent;runs=json.loads((P/'public-runs.json').read_text(encoding='utf-8'))
index=[];ci=[];review=[]
for r in runs:
 rd=Path(r['run']);m=rd/'run_manifest.json'
 meta=json.loads(m.read_text(encoding='utf-8')) if m.is_file() else {}
 pk=(meta.get('environment') or {}).get('packages') or {}
 env={'engine':pk.get('career-emulator-engine'),'data':pk.get('career-emulator-techarena')}
 current=env=={'engine':'1.0.6','data':'1.0.8'}
 f=r['first_review']
 if f:
  index.append({'run':rd.name,'session':f['state'].get('session_id'),'env':env,'current':current,'stats':f['stats'],'line':f['line'],'text':f['events']})
 for a in r['actions']:
  if a['phase']=='Whether to invest in a CI automation suite' and a['selected']:
   nxt=next((o for o in r['observations'] if o['line']>a['line']),{})
   ci.append({'run':rd.name,'current':current,'env':env,'line':a['line'],'before':a['stats_before'],'obs':a['observation'],'choice':a['selected'],'after':nxt,'notes':a['notes']})
 for rv in r['reviews']:
  if rv['month'] in (6,12,18):review.append({'run':rd.name,'current':current,'month':rv['month'],'stats':rv['stats']})
(P/'comparison.json').write_text(json.dumps({'index':index,'ci':ci,'early_reviews':review},ensure_ascii=False,indent=2),encoding='utf-8')
rows=[x for x in index if x['current']];unique={x['session']:x for x in rows}
print('CURRENT first reviews',len(rows),'unique sessions',len(unique))
for x in unique.values():print(json.dumps({'run':x['run'],'stats':x['stats']},ensure_ascii=False))
print('CURRENT CI')
for x in ci:
 if x['current']:print(json.dumps({'run':x['run'],'line':x['line'],'description':x['obs']['event']['description'],'before':x['before'],'choice':x['choice'],'after':x['after'].get('stats')},ensure_ascii=False))
print('v29 key full menus')
r=next(r for r in runs if Path(r['run']).name=='15655b33')
for a in r['actions']:
 if a['phase'] in ['How blunt to be in a code-review comment','Hosting an important client visit','Whether to invest in a CI automation suite']:
  print(json.dumps({'phase':a['phase'],'line':a['line'],'obs':a['observation']},ensure_ascii=False))
