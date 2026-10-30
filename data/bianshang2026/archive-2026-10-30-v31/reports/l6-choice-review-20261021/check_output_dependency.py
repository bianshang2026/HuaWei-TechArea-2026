"""Compare accepted report actions using public snapshots only."""
from pathlib import Path
from collections import defaultdict
import json
import gzip

base=Path(__file__).resolve().parent
with gzip.open(base.parent/'promotion-bottleneck-20261021/all_public_run_audit.json.gz','rt',encoding='utf-8') as handle:
    data=json.load(handle)
rows=[]
for r in data['runs']:
    for a in r['actions']:
        if a['action'] != 'Prepare report materials' or not a['same_month'] or a['before']['level']!=a['after']['level']:
            continue
        rows.append({'run':r['id'],'call_id':a['call_id'],'month':a['month'],
                     **{k:a['before'][k] for k in ('level','skill','network','output','health','dignity')},
                     'output_delta':a['delta']['output']})
groups=defaultdict(list)
for a in rows:
    groups[(a['skill'],a['output'])].append(a)
pairs=[]
for key, group in groups.items():
    zero=[a for a in group if a['output_delta']==0]
    gains=[a for a in group if a['output_delta']>0]
    for a in zero:
        b=next((b for b in gains if b['level']!=a['level']),None)
        if b:
            pairs.append({'same_skill_output':key,'no_gain':a,'gain':b})

platforms=[]
for level in ('L1','L2','L3','L4','L5','L6'):
    zero=[a for a in rows if a['level']==level and a['output_delta']==0]
    by_o=defaultdict(list)
    for a in zero: by_o[a['output']].append(a)
    for output, items in by_o.items():
        platforms.append({'level':level,'output':output,'zero_actions':len(items),
                          'runs':len(set(a['run'] for a in items)),
                          'skill_min':min(a['skill'] for a in items),'skill_max':max(a['skill'] for a in items)})

best='outputs/CareerSurvivor-RiskFirst/20261020T163144Z'
best_rows=[a for a in rows if a['run']==best]
sample=[a for a in best_rows if (a['level']=='L4' and a['output']==26 and a['month'] in (21,27,30)) or
                             (a['level']=='L5' and a['month']==36)]
assert any(a['skill']==51 and a['output']==26 and a['output_delta']==0 for a in sample)
assert any(a['skill']==84 and a['output']==26 and a['output_delta']==0 for a in sample)
assert any(a['level']=='L5' and a['output_delta']==1 for a in sample)
results={'source':'19 previously verified public-event runs; accepted same-month report actions only',
         'n':len(rows),'platform_skill_ranges':platforms,'same_skill_output_different_level_pairs':pairs,
         'verified_L6_run_examples':sample,'all_report_actions':rows,
         'limits':['Does not identify hidden cap formula','Role, skill, network and history can be confounded',
                   'No counterfactual model/simulator calls','No new paid runs']}
(base/'output_dependency_evidence.json').write_text(json.dumps(results,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('REPORT_ACTIONS',len(rows))
print('PLATFORMS',json.dumps(platforms,ensure_ascii=True))
print('EXACT_SKILL_OUTPUT_PAIRS',len(pairs))
for pair in pairs[:8]: print('PAIR',json.dumps(pair,ensure_ascii=True))
print('SAME_RUN_EXAMPLES',json.dumps(sample,ensure_ascii=True))
