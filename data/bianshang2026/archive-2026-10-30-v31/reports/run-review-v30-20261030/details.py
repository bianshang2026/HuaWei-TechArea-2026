from pathlib import Path
import json
P=Path(__file__).parent;d=json.loads((P/'analysis.json').read_text(encoding='utf-8'))
for a in d['actions']:
 if a['line'] in (40,68,84,94,100,124):
  print(json.dumps({'line':a['line'],'before':a['before'],'selected':a['selected'],'notes':a['notes']},ensure_ascii=False))
print('PLAN REQUESTS')
for c in d['calls']:
 if c['name'] in ('todo_create','todo_modify'):print(json.dumps(c,ensure_ascii=False))
print('FIRST REVIEW')
for o in d['observations']:
 if 'Half-year performance bonus' in str(o['observation'].get('events')):
  print(json.dumps(o,ensure_ascii=False));break
