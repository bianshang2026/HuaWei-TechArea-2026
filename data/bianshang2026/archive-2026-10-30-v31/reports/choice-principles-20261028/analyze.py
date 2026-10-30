import json,hashlib
from pathlib import Path
from collections import defaultdict,Counter
HERE=Path(__file__).resolve().parent
data=json.loads((HERE.parent/'l4_compare_20261028/combined.json').read_text(encoding='utf-8'))
groups=defaultdict(list); rows=[]
for label,d in data.items():
    folder=Path(d['output']); index={(a['source']['file'],a['source']['line']):a for a in d['actions']}
    for path in folder.glob('events-*.jsonl'):
        current=None
        for number,line in enumerate(path.read_text(encoding='utf-8').splitlines(),1):
            row=json.loads(line); node=row.get('payload',{}); node=node.get('delta',node)
            a=index.get((path.name,number))
            if a and current and 'Quarterly' not in (a['phase'] or ''):
                after=a.get('next_observed_status'); before=a['status']
                if after:
                    r={**a,'version':label,'event':current.get('current_event'),'menu':current.get('choices'),
                       'delta':{k:after[k]-before[k] for k in ('skill','network','output','health','dignity','wealth')},
                       'same_month_role': a['month']==a.get('next_observed_month') and before['level']==after['level']}
                    key=json.dumps([before['level'],r['event'],r['menu']],sort_keys=True,ensure_ascii=False)
                    groups[key].append(r);rows.append(r)
            if row.get('kind')=='tool_result':
                raw=(node.get('raw_output') or {}).get('result')
                try: v=json.loads(raw) if isinstance(raw,str) else raw
                except ValueError: continue
                if isinstance(v,dict) and isinstance(v.get('current_state'),dict):current=v
different=[rs for rs in groups.values() if len({r['offered'].get('action') for r in rs})>1]
same=[rs for rs in groups.values() if len(rs)>1 and len({r['offered'].get('action') for r in rs})==1]
(HERE/'evidence.json').write_text(json.dumps({'story_actions':rows,'different_choices':different,'same_choices':same},ensure_ascii=False,indent=2),encoding='utf-8')
print('COUNTS',len(rows),len(groups),len(different),len(same))
for rs in different[:16]:
    print(json.dumps({'event':rs[0]['event'],'comparisons':[{'v':r['version'],'m':r['month'],'role':r['status']['level'],'choice':r['offered']['action'],'delta':r['delta'],'same_month_role':r['same_month_role']} for r in rs]},ensure_ascii=False))
print('SAME_SAMPLE')
for rs in sorted(same,key=lambda g:-len(g))[:8]:
    print(json.dumps({'event':rs[0]['event']['title'],'choice':rs[0]['offered']['action'],'rows':[{'v':r['version'],'delta':r['delta'],'same_month_role':r['same_month_role']} for r in rs]},ensure_ascii=False))
