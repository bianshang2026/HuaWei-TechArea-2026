from collections import Counter, defaultdict
from pathlib import Path
import json
import statistics

base = Path(__file__).resolve().parent
data = json.loads((base / 'all_public_run_audit.json').read_text(encoding='utf-8'))
latest = next(r for r in data['runs'] if r['id'].endswith('/24abe4d3'))
best = next(r for r in data['runs'] if r['id'].endswith('CareerSurvivor-RiskFirst/20261020T163144Z'))
v2 = next(r for r in data['runs'] if r['id'].endswith('/28b6be7c'))
summary = {'level4_reviews': [], 'level5_reviews': [], 'level4_waits': [], 'latest': {}, 'best': {}}
for r in data['runs']:
    for review in r['reviews']:
        level = str(review['before']['level']).lstrip('L')
        if level in ('4','5'):
            summary['level'+level+'_reviews'].append({'id': r['id'], **review})
    entered = next((p['month'] for p in r['promotions'] if str(p['to']) == 'L4'), None)
    exited = next((p['month'] for p in r['promotions'] if str(p['from']) == 'L4'), None)
    if entered and exited:
        summary['level4_waits'].append({'id': r['id'], 'entry': entered, 'exit': exited, 'months': exited-entered})

for label, r in [('latest',latest), ('best',best), ('v2',v2)]:
    same = [a for a in r['actions'] if a['same_month'] and a['before']['level'] == a['after']['level']]
    energy = [a for a in r['quarter_actions'] if a['before']['energy'] > a['after']['energy'] and a['same_month']]
    by_action = defaultdict(lambda: {'count': 0,'energy':0, 'skill_net':0,'network_net':0,'output_net':0,'health_net':0})
    for a in energy:
        result = by_action[a['action']]
        result['count'] += 1
        result['energy'] += -a['delta']['energy']
        for k in ('skill','network','output','health'):
            result[k+'_net'] += a['delta'][k]
    phase_skill = Counter()
    for a in same:
        phase = 'quarter_energy' if a in energy else 'quarter_main' if 'Quarterly' in str(a['event']) else 'story'
        phase_skill[phase] += a['delta']['skill']
    summary[label] = {'id':r['id'],'energy':dict(by_action),'energy_spent':sum(v['energy'] for v in by_action.values()),
                      'within_month_skill_changes':dict(phase_skill),'tools':r['tools'],
                      'promotions':r['promotions'], 'score':r['score'], 'high_buffer_recovery_months':
                      [a['month'] for a in r['quarters_high_buffer_recovery']]}
    print('COMPARISON',label,json.dumps(summary[label],ensure_ascii=True))
print('LEVEL4_WAIT', summary['level4_waits'])
print('REVIEW_COUNTS',{level: Counter(x['promoted'] for x in summary[level+'_reviews']) for level in ('level4','level5')})
print('L4_SUCCESS_SKILL',sorted(x['before']['skill'] for x in summary['level4_reviews'] if x['promoted']))
print('L4_FAIL_BALANCED',[{k:x[k] for k in ('id','month','before')} for x in summary['level4_reviews'] if
                         not x['promoted'] and x['before']['network']>=34 and x['before']['output']>=24])
for m in (6,12,18,24,30,36,42,48):
    a = next((a for a in latest['actions'] if a['after_month'] == m and a['month'] == m-1),None)
    if a:
        print('LATEST_REVIEW_TRANSITION',m, json.dumps(a,ensure_ascii=True))
for m in (27,39,42,45,48):
    a = next((a for a in latest['quarter_actions'] if a['month']==m),None)
    if a:
        print('LATEST_QUARTER_OFFERS',m,json.dumps({'status':a['before'],'event':a['event'],'offers':a['available_choices']},ensure_ascii=True))
(base / 'comparison_summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
