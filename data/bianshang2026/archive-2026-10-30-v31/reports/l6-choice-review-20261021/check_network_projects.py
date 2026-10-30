from collections import Counter, defaultdict
from pathlib import Path
import json
import gzip
import re

base=Path(__file__).resolve().parent
with gzip.open(base.parent/'promotion-bottleneck-20261021/all_public_run_audit.json.gz','rt',encoding='utf-8') as handle:
    data=json.load(handle)
maxima=defaultdict(list)
network_zero=defaultdict(list)
project_by_run=[]
manager=[]
project_stories=[]
for r in data['runs']:
    for o in r['observations']:
        maxima[o['status']['level']].append(o['status']['network'])
    projects=[a for a in r['actions'] if a['action']=='Apply for a key project']
    project_by_run.append({'run':r['id'],'score':r['score']['quantitative_score'],
                           'end_level':r['final_attributes']['level'],'months':r['score']['survival_months'],
                           'accepted_project_applications':len(projects),'projects':projects,'promotions':r['promotions']})
    for a in r['actions']:
        if a['action']=='Network maintenance' and a['same_month'] and a['before']['level']==a['after']['level'] and a['delta']['network']==0:
            network_zero[(a['before']['level'],a['before']['network'])].append({'run':r['id'],**a})
        if a['action']=='Report results to your manager':
            manager.append({'run':r['id'],**a})
        title=a['event']['title']
        if 'Quarterly' not in title and re.search(r'key project|project.*(finish|complete|deliver)|milestone|promotion panel',title,re.I):
            project_stories.append({'run':r['id'],**a})

latest=next(r for r in data['runs'] if r['id'].endswith('/24abe4d3'))
result={'network_maxima':{k:max(v) for k,v in sorted(maxima.items())},
        'same_month_network_maintenance_zero':[
            {'level':level,'network':value,'count':len(items),'runs':len({a['run'] for a in items})} for (level,value),items in sorted(network_zero.items())],
        'project_applications_by_run':project_by_run,'manager_reporting_actions':manager,
        'public_project_related_story_actions':project_stories,
        'latest_main_action_options':next(a['available_choices'] for a in latest['actions'] if a['action']=='Apply for a key project')}
# Inspect only public observe shape to establish whether a separate leader/project metric is exposed.
example=Path(latest['path'])
for line in next(example.glob('events-*.jsonl')).read_text(encoding='utf-8').splitlines():
    row=json.loads(line)
    p=row.get('payload',{})
    p=p.get('delta',p)
    if row.get('kind')!='tool_result' or not str(p.get('tool_name','')).endswith('_observe'):
        continue
    raw=p.get('raw_output',{}).get('result')
    try: raw=json.loads(raw) if isinstance(raw,str) else raw
    except (TypeError,ValueError): continue
    if isinstance(raw,dict) and 'current_state' in raw:
        result['latest_public_observe_schema']={'root_keys':list(raw),'state_keys':list(raw['current_state']),
                                               'status_keys':list(raw['current_state']['status'])}
        break
(base/'network_project_evidence.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('MAXIMA',result['network_maxima'])
print('MAINTENANCE_ZERO',result['same_month_network_maintenance_zero'])
print('PUBLIC_SCHEMA',result['latest_public_observe_schema'])
for r in project_by_run: print('PROJECT_COUNT',r['run'],r['accepted_project_applications'],r['end_level'],r['months'],r['score'])
print('MANAGER_REPORTS',len(manager))
for a in manager: print('MANAGER',a['run'],a['month'],a['before']['level'],a['before']['network'],a['before']['output'],a['delta'],'same_month',a['same_month'])
print('PROJECT_STORY_TITLES',dict(Counter(a['event']['title'] for a in project_stories)))
print('MAIN_ACTION_OFFERS',result['latest_main_action_options'])
