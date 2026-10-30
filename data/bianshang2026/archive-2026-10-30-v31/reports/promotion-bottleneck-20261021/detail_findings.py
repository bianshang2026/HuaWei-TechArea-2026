from collections import Counter, defaultdict
from pathlib import Path
import json

base = Path(__file__).resolve().parent
data = json.loads((base / 'all_public_run_audit.json').read_text(encoding='utf-8'))
latest = next(r for r in data['runs'] if r['id'].endswith('/24abe4d3'))
best = next(r for r in data['runs'] if r['id'].endswith('CareerSurvivor-RiskFirst/20261020T163144Z'))
for label,r in [('latest',latest),('best',best)]:
    print('EARLY',label)
    for a in r['actions']:
        if 'Quarterly' not in str(a['event']) and a['month'] in (4,5,19,20,21,22,23):
            print(a['month'],a['event']['title'],a['action'],'beforeSNO',
                  [a['before'][k] for k in ('skill','network','output')],
                  'delta',a['delta'],'note',a['notes'])
    print('REVIEWS',label,[(v['month'],v['before']['level'],[v['before'][k] for k in ('skill','network','output')],v['after']['level']) for v in r['reviews']])

losses=[a for a in latest['actions'] if a['same_month'] and (a['delta']['output']<0 or a['delta']['network']<0)]
print('LATEST_LOSSES')
for a in losses:
    print(a['month'],a['event']['title'],a['action'],a['delta'])

level_stats=defaultdict(list)
for r in data['runs']:
    for a in r['quarter_actions']:
        if not a['same_month'] or a['before']['level']!=a['after']['level']:
            continue
        k={'Prepare report materials':'output','Network maintenance':'network'}.get(a['action'])
        if k and a['delta'].get(k)==0:
            level_stats[(a['before']['level'],k)].append((a['before'][k],r['id']))
print('ZERO_GAINS_BY_LEVEL',[(k,dict(Counter(x[0] for x in v)),len(set(x[1] for x in v))) for k,v in sorted(level_stats.items())])

latest_events={}
for a in latest['actions']:
    if 'Quarterly' not in str(a['event']):
        latest_events.setdefault(a['event']['title'],[]).append(a)
print('SAME_EVENT_DIFFERENT_CHOICES_VS_BEST')
for b in best['actions']:
    if b['event']['title'] not in latest_events or 'Quarterly' in str(b['event']):
        continue
    same = [a for a in latest_events[b['event']['title']] if a['event']['description']==b['event']['description'] and a['action']!=b['action']]
    for a in same:
        print('MATCH',b['event']['title'],'LATEST',a['month'],a['before']['level'],a['action'],a['delta'],
              'BEST',b['month'],b['before']['level'],b['action'],b['delta'])
