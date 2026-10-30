from collections import defaultdict, Counter
from pathlib import Path
import json
import gzip

base=Path(__file__).resolve().parent
with gzip.open(base.parent/'promotion-bottleneck-20261021/all_public_run_audit.json.gz','rt',encoding='utf-8') as handle:
    data=json.load(handle)
candidate={'L1':3,'L2':6,'L3':16,'L4':26,'L5':38}
states=defaultdict(list)
same_counts=defaultdict(Counter)
main_counts=defaultdict(Counter)
selected=[]
for r in data['runs']:
    for obs in r['observations']:
        states[obs['status']['level']].append({'run':r['id'],'month':obs['month'],'status':obs['status']})
    for a in r['actions']:
        level=a['before']['level']
        if level not in candidate or a['before']['output']!=candidate[level] or level!=a['after']['level']:
            continue
        if a['action'] not in ('Prepare report materials','High-intensity work','Apply for a key project'):
            continue
        bucket='positive' if a['delta']['output']>0 else 'zero' if a['delta']['output']==0 else 'negative'
        group=same_counts if a['same_month'] else main_counts
        group[(level,a['action'])][bucket]+=1
        selected.append({'run':r['id'],**a})

maxima=[{'level':level,'max_observed_output':max(x['status']['output'] for x in items),
         'runs':len(set(x['run'] for x in items))} for level,items in sorted(states.items())]
crossings=[x for level,items in states.items() if level in candidate for x in items if x['status']['output']>candidate[level]]
result={'source':'19 verified terminal public-event runs','candidate_platforms':candidate,
        'maxima':maxima,'observations_above_candidate_platform':crossings,
        'same_month_same_level_actions_at_platform':[{'level':level,'action':action,'counts':dict(counts)} for (level,action),counts in sorted(same_counts.items())],
        'cross_month_same_level_net_changes_at_platform':[{'level':level,'action':action,'counts':dict(counts)} for (level,action),counts in sorted(main_counts.items())],
        'selected_actions':selected,
        'limits':['Candidate empirical ceilings, not official hidden constants',
                  'Cross-month project net changes are not pure action effects',
                  'No L6 ceiling inferred from one run; no new model calls']}
assert not crossings
(base/'level_output_plateau_evidence.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({k:v for k,v in result.items() if k!='selected_actions'},ensure_ascii=True))
