from pathlib import Path
import json,hashlib,re
ROOT=Path(r'<PROJECT>');OUT=Path(__file__).with_suffix('');OUT.mkdir(exist_ok=True)
def obj(v):
 try:return json.loads(v) if isinstance(v,str) else v
 except (ValueError,TypeError):return None
runs=[]
for ep in (ROOT/'.career_sim_runner/career_emu/outputs').rglob('events-*.jsonl'):
 rd=ep.parent
 if any(x['run']==str(rd) for x in runs):continue
 observations=[];actions=[];handbooks=[];last=None
 for p in sorted(rd.glob('events-*.jsonl')):
  for ln,line in enumerate(p.read_text(encoding='utf-8').splitlines(),1):
   r=obj(line)
   if not isinstance(r,dict):continue
   v=r.get('payload') or {};call=v.get('tool_call') or {};name=v.get('tool_name') or call.get('name') or ''
   if r.get('kind')=='tool_result':
    d=obj((v.get('raw_output') or {}).get('result'))
    if name.endswith('show_employee_handbook') and isinstance(d,dict):handbooks.append(d)
    if isinstance(d,dict) and isinstance(d.get('current_state'),dict):
     cs=d['current_state'];m=(cs.get('time') or {}).get('current_month')
     rec={'line':ln,'month':m,'stats':cs.get('status'),'event':d.get('current_event'),'events':d.get('events'),'choices':d.get('choices'),'state':cs}
     observations.append(rec);last=rec
   elif r.get('kind')=='tool_call' and name.endswith('take_action'):
    a=obj(call.get('arguments')) or {};choice=a.get('choice')
    menu=(last or {}).get('choices') or []
    selected=next((c for c in menu if c.get('choice')==choice),None)
    actions.append({'line':ln,'month':(last or {}).get('month'),'phase':((last or {}).get('event') or {}).get('title'),'stats_before':(last or {}).get('stats'),'selected':selected,'notes':a.get('notes'),'choice':choice,'source_obs_line':(last or {}).get('line'),'observation':last})
 manifest=obj((rd/'strategy_snapshot/manifest.json').read_text(encoding='utf-8')) if (rd/'strategy_snapshot/manifest.json').is_file() else {}
 # Record first observation of each formal review, not repeated event copies.
 reviews=[];seen=set()
 for o in observations:
  texts=o.get('events') or [];texts=texts if isinstance(texts,list) else [texts]
  for text in texts:
   if isinstance(text,str) and re.search(r'Half-year performance bonus\s*\([SABCD]\)',text,re.I):
    key=(o['month'],text)
    if key not in seen:reviews.append(o);seen.add(key)
 initial=next((o for o in observations if o['month']==1),None)
 first=next((o for o in reviews if o['month']==6),None)
 item={'run':str(rd),'strategy':manifest.get('name'),'initial':initial,'first_review':first,'reviews':reviews,'actions':actions,'observations':observations,'handbooks':handbooks,
       'hashes':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in rd.glob('events-*.jsonl')}}
 runs.append(item)
(OUT/'public-runs.json').write_text(json.dumps(runs,ensure_ascii=False,indent=2),encoding='utf-8')
print('runs',len(runs))
for r in runs:
 f=r['first_review']
 if f:
  before=[a for a in r['actions'] if isinstance(a['month'],int) and a['month']<=6]
  quarter=[{'phase':a['phase'],'choice':(a['selected'] or {}).get('action'),'month':a['month']} for a in before if 'Quarterly' in (a['phase'] or '')]
  print(json.dumps({'run':Path(r['run']).name,'strategy':r['strategy'],'first_review':f['stats'],'review_messages':f['events'],'quarter':quarter},ensure_ascii=False))
