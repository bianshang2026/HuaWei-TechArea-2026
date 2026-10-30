from pathlib import Path
import json
ROOT=Path(r'<PROJECT>')
runs=json.loads((Path(__file__).parent.parent/'early_promotion_review_20261030/public-runs.json').read_text(encoding='utf-8'))
for r in runs:
 p=Path(r['run']);m=p/'run_manifest.json'
 if not m.is_file():continue
 env=json.loads(m.read_text(encoding='utf-8')).get('environment',{}).get('packages',{})
 if (env.get('career-emulator-engine'),env.get('career-emulator-techarena'))!=('1.0.6','1.0.8'):continue
 for a in r['actions']:
  if a['phase']!='The client praises a feature you did not build' or not a['selected']:continue
  if a['selected'].get('choice') not in (1,2):continue
  obs=a['observation'];choices=obs.get('choices') or []
  if not any(x.get('action')=='Keep quiet in the room and clarify in writing after the meeting' for x in choices):continue
  aft=next((o for o in r['observations'] if o['line']>a['line']),{})
  print(json.dumps({'run':p.name,'line':a['line'],'month':a['month'],'choice':a['selected'],'before':a['stats_before'],'after':aft.get('stats'),'feedback':aft.get('event')},ensure_ascii=False))
