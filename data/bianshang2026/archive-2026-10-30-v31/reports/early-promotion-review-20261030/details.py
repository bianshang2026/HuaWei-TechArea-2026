from pathlib import Path
import json
P=Path(__file__).parent
runs=json.loads((P/'public-runs.json').read_text(encoding='utf-8'))
for rid in ['15655b33','c5c73776','6c620541','e91e7d4a','0d193766']:
 r=next(r for r in runs if Path(r['run']).name==rid)
 first=r['first_review'];cut=first['line']
 print('\nRUN',rid,'REVIEWLINE',cut)
 for a in r['actions']:
  if a['line']>=cut:break
  nxt=next((o for o in r['observations'] if o['line']>a['line']),{})
  print(json.dumps({'line':a['line'],'month':a['month'],'phase':a['phase'],'before':a['stats_before'],'choice':a['selected'],'after':nxt.get('stats'),'next_events':nxt.get('events'),'notes':a['notes']},ensure_ascii=False))
 print('REVIEW',json.dumps(first,ensure_ascii=False))
 if rid=='15655b33':(P/'current-handbook.json').write_text(json.dumps(r['handbooks'],ensure_ascii=False,indent=2),encoding='utf-8')
