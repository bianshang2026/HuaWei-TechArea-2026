import json,re
from pathlib import Path
from collections import Counter
P=Path(__file__).resolve().parent
all_data=json.loads((P/'combined.json').read_text(encoding='utf-8'))
metrics={}
for label,d in all_data.items():
    q=d['quarterly']; energy=[a for a in q if a['phase']=='Quarterly energy allocation']; main=[a for a in q if a['phase']=='Quarterly main action']
    m={'promotions':[(a['month'],a['after']) for a in d['promotions']], 'energy_counts':dict(Counter(a['offered']['action'] for a in energy)), 'main_counts':dict(Counter(a['offered']['action'] for a in main)), 'grades':[], 'review_states':[], 'outcomes':{}}
    for r in d['reviews']:
        grade=re.search(r'performance bonus \(([^)]+)\)',r['feedback'])
        m['grades'].append([r['month'],grade[1] if grade else None])
        m['review_states'].append({'month':r['month'],'level':r['level'], **{k:r['status'][k] for k in ('skill','network','output','health')}})
    for action in ('Prepare report materials','High-intensity work','Skill learning','Network maintenance'):
        rows=[a for a in energy if a['offered']['action']==action and a.get('next_observed_status') and a['month']==a.get('next_observed_month') and a['status']['level']==a['next_observed_status']['level']]
        m['outcomes'][action]={'paired':len(rows),'zero_output':sum(a['status']['output']==a['next_observed_status']['output'] for a in rows),'output':sum(a['next_observed_status']['output']-a['status']['output'] for a in rows)}
    metrics[label]=m
print(json.dumps(metrics,ensure_ascii=False,indent=2))
(P/'metrics.json').write_text(json.dumps(metrics,ensure_ascii=False,indent=2),encoding='utf-8')
