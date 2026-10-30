"""Partition all known public histories at the actual first review observation."""
from pathlib import Path
from collections import Counter,defaultdict
from datetime import datetime
import json,re,hashlib
HERE=Path(__file__).resolve().parent
runs=json.loads((HERE.parent/'v21_review_20261028/runs.json').read_text(encoding='utf-8'))
frames={};hashes={}
for r in runs:
    for name,h in r['source_hashes'].items():
        if name in frames:continue
        p=Path(name);raw=p.read_bytes();assert hashlib.sha256(raw).hexdigest()==h
        hashes[name]=h
        frames[name]={i:json.loads(line) for i,line in enumerate(raw.decode('utf-8-sig').splitlines(),1)}
def stamp(source):
    row=frames[source['file']][source['line']]
    return datetime.fromisoformat(row['ts'].replace('Z','+00:00')).timestamp()
bonus=re.compile(r'Half-year performance bonus\s*\(([SABCD])\)',re.I)
windows=[];by_action={};runinfo=[]
for run in runs:
    obs=sorted(run['observations'],key=lambda o:stamp(o['source']))
    unique={}
    for o in obs:
        grade=bonus.search(str(o.get('events') or ''))
        if grade and o['month'] in range(6,49,6):unique.setdefault(o['month'],(o,grade[1].upper()))
    actions=sorted(run['actions'],key=lambda a:stamp(a['source']))
    start=obs[0] if obs else None;low=float('-inf');prior_review=None
    actual=[]
    for month in range(6,49,6):
        base={'session_id':run['session_id'],'environment':run['environment'],'review_month':month,'folders':run['folders']}
        if month not in unique:
            status='not_reached' if max((o['month'] for o in obs),default=0)<month else 'review_not_recorded'
            windows.append({**base,'status':status});continue
        review,grade=unique[month];high=stamp(review['source'])
        before=[o for o in obs if stamp(o['source'])<high]
        pre=before[-1] if before else None
        selected=[a for a in actions if low<=stamp(a['source'])<high]
        coverage='complete' if (prior_review and prior_review['month']==month-6) or (month==6 and start and start['month']==1) else 'partial'
        level=(pre or {}).get('status',{}).get('level')
        promoted=level is not None and review['status'].get('level')!=level
        w={**base,'status':'observed_review','coverage':coverage,'grade':grade,'pre_review_level':level,
           'post_review_level':review['status'].get('level'),'promoted':promoted,
           'start_status':(prior_review or start or {}).get('status'), 'pre_review_observation':pre,
           'review_observation':review,'actions':selected,'energy_spent':sum(a['energy_cost'] for a in selected),
           'action_counts':dict(Counter(a['action'] for a in selected if a['kind'] in ('energy','main'))),
           'same_month_role_deltas':{},'boundary_actions':[]}
        for a in selected:
            by_action[(run['session_id'],a['call_id'])]=w
            if stamp(a['after_source'])>=high:
                w['boundary_actions'].append(a['call_id']);continue
            if a['same_month'] and a['same_level']:
                c=w['same_month_role_deltas'].setdefault(a['kind'],Counter())
                c['actions']+=1
                for k in ('skill','network','output','health','dignity'):c[k]+=a['delta'].get(k,0)
        windows.append(w);actual.append({'month':month,'level':w['post_review_level'],'grade':grade,'promoted':promoted})
        low=high;prior_review=review
    runinfo.append({'session_id':run['session_id'],'environment':run['environment'],'folders':run['folders'],'score':run.get('score'),'reviews':actual})
valid=[w for w in windows if w['status']=='observed_review']
groups=defaultdict(list)
for w in valid:groups[(w['environment'],w['pre_review_level'])].append(w)
stats=[]
for (env,level),g in groups.items():
    stats.append({'environment':env,'level':level,'windows':len(g),'sessions':len({w['session_id'] for w in g}),
        'promotions':sum(w['promoted'] for w in g),'grade_by_outcome':dict(Counter(f"{w['grade']}/{'promoted' if w['promoted'] else 'stayed'}" for w in g))})
comparison=defaultdict(list)
for r in runs:
    for a in r['actions']:
        w=by_action.get((r['session_id'],a['call_id']))
        if a['kind']!='story' or not w or w['coverage']!='complete':continue
        k=json.dumps([a['source_environment'],a['level'],a['event_details'],a['menu'],w['review_month'],w['pre_review_level']],sort_keys=True,ensure_ascii=False)
        comparison[k].append({'session_id':r['session_id'],'environment':a['source_environment'],'month':a['month'],
            'review_month':w['review_month'],'promoted':w['promoted'],'grade':w['grade'],'action':a})
pairs=[g for g in comparison.values() if len({x['action']['action'] for x in g})>1 and len({x['promoted'] for x in g})>1]
summary={'sessions':len(runs),'all_window_slots':len(windows),'observed_reviews':len(valid),
         'window_status':dict(Counter(w['status'] for w in windows)), 'coverage':dict(Counter(w.get('coverage') for w in valid)),
         'by_environment_role':stats,'different_choice_different_promotion_groups':len(pairs),'source_files':len(hashes)}
for n,v in [('windows.json',windows),('run-index.json',runinfo),('summary.json',summary),('matched-choices.json',pairs),('source-hashes.json',hashes)]:
    (HERE/n).write_text(json.dumps(v,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(summary,ensure_ascii=False))
for w in valid:
    if w['environment']=='engine=1.0.6;data=1.0.8':
        s=(w['pre_review_observation'] or {}).get('status') or {}
        print('CURRENT',w['session_id'][:8],w['review_month'],w['pre_review_level'],w['promoted'],w['grade'],[s.get(k) for k in ('skill','network','output','health')],s.get('duration_in_level'))
for g in pairs:
    if g[0]['environment']=='engine=1.0.6;data=1.0.8':
        print('CHOICE',json.dumps([{'sid':x['session_id'][:8],'window':x['review_month'],'promoted':x['promoted'],'title':x['action']['event'],'action':x['action']['action'],'delta':x['action']['delta'],'same_month_role':x['action']['same_month'] and x['action']['same_level']} for x in g],ensure_ascii=False))
