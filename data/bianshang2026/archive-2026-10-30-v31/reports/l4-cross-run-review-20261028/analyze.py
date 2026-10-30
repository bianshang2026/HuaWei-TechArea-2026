import json
from pathlib import Path
from collections import Counter
HERE = Path(__file__).resolve().parent
base = (HERE.parent / 'latest_run_analysis_20261027/analyze.py').read_text(encoding='utf-8')
base = base[:base.index("print(json.dumps({'score'")]
runs = {'v19.1':'20261028T162752Z/dd5d9a0d','v14':'20261027T215708Z/7fa5e80b','v17':'20261027T235615Z/6b548f5e', 'v15':'20261027T223500Z/3bd58512'}
all_data = {}
for label, directory in runs.items():
    scope = {'__file__': str(HERE / 'analyze.py')}
    exec(compile(base.replace('20261027T211800Z/clean-context-d83c4319', directory), 'public_analysis', 'exec'), scope)
    d = scope['result']
    all_data[label] = d
    (HERE / (label + '.json')).write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding='utf-8')
    print(label, 'SCORE', d['ending_score_verified'].get('quantitative_score'), 'PROMOTIONS', [(p['month'],p['after']) for p in d['promotions']])
    print('REVIEWS', json.dumps([{'m':r['month'], 'role':r['level'], 's':r['status'], 'feedback':r['feedback']} for r in d['reviews']],ensure_ascii=False))
    l4 = [a for a in d['actions'] if (a['status'] or {}).get('level')=='L4']
    print('L4_SPEND', dict(Counter(a['offered'].get('action') for a in l4 if 'Quarterly' in (a['phase'] or ''))))
    parts = {}
    for a in l4:
        if a.get('next_observed_status',{}).get('level') != 'L4': continue
        part = a['phase'] if 'Quarterly' in (a['phase'] or '') else 'story'
        c = parts.setdefault(part, Counter())
        c['n']+=1
        for k in ('skill','network','output','health'):
            c[k]+=a['next_observed_status'].get(k,0)-a['status'].get(k,0)
    print('L4_DELTA', json.dumps(parts))
    if label=='v19.1':
        print('LATEST_QUARTERS', json.dumps(d['quarterly'],ensure_ascii=False))
(HERE / 'combined.json').write_text(json.dumps(all_data,ensure_ascii=False,indent=2),encoding='utf-8')
