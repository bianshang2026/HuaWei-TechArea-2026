"""Audit all saved public career trajectories; no simulator or model calls."""
from collections import Counter, defaultdict
from pathlib import Path
import hashlib
import json
import re

STAGE = Path(__file__).resolve().parent
ROOT = Path(r'<PROJECT>')
LOCAL = ROOT / '.career_sim_runner/career_emu/outputs'
EXTERNAL = Path(r'<USER_HOME>\Documents\xwechat_files\wxid_mvp05f8c22v922_7dfd\msg\file\2026-10\career-sim-outputs-2026-10-20\career-sim-outputs-2026-10-20')
PARSER = STAGE / 'public_log_parser_source.py'
namespace = {'__file__': str(PARSER)}
source = PARSER.read_text(encoding='utf-8').split('records = [parse(')[0]
source = source.replace('    return record', '    record["actions"] = actions\n    record["accepted_ids"] = [k for k, v in successes.items() if v]\n    record["observations"] = observations\n    return record')
exec(compile(source, str(PARSER), 'exec'), namespace)


def slim(a):
    b, c = a['before'], a['after']
    return {
        'call_id': a['cid'], 'month': b['current_state']['time']['current_month'],
        'event': b.get('current_event'), 'before': b['current_state']['status'],
        'after': c['current_state']['status'], 'after_month': c['current_state']['time']['current_month'],
        'choice': a['choice'], 'action': a['action'], 'offer': a['offer'],
        'available_choices': b.get('choices', []),
        'notes': a['note'], 'same_month': a['same_month'], 'delta': a['delta'],
        'feedback_before': b.get('events'), 'feedback_after': c.get('events'),
    }


records, interrupted = [], []
for origin, base in [('local', LOCAL), ('collaborator', EXTERNAL)]:
    for path in sorted(base.rglob('score_report.json')):
        report = json.loads(path.read_text(encoding='utf-8'))
        if not report.get('ending_score'):
            interrupted.append({'path': str(path), 'termination_reason': report.get('termination_reason')})
            continue
        r = namespace['parse'](path.parent)
        r['origin'], r['path'] = origin, str(path.parent)
        r['id'] = str(path.parent.relative_to(base)).replace('\\', '/')
        r['model'] = list((report.get('token_usage') or {}).get('by_model', {}))
        accepted = set(r.pop('accepted_ids'))
        r['actions'] = [slim(a) for a in r['actions'] if a['cid'] in accepted]
        r['quarter_actions'] = [a for a in r['actions'] if 'Quarterly' in str(a['event'])]
        r['quarter_counts'] = dict(Counter(a['action'] for a in r['quarter_actions']))
        r['version'] = None
        snapshot = path.parent / 'strategy_snapshot/manifest.json'
        if snapshot.exists():
            r['version'] = json.loads(snapshot.read_text(encoding='utf-8')).get('name')
        events_path = next(path.parent.glob('events-*.jsonl'))
        r['source_sha256'] = hashlib.sha256(events_path.read_bytes()).hexdigest()
        r['reviews_caution'] = 'before is last pre-settlement action input; its action and passive events can affect eligibility before observe'
        for review in r['reviews']:
            review['promoted'] = review['after']['level'] > review['before']['level']
            review['grade'] = re.findall(r'bonus \(([SABCD])\)', review['feedback'])
        r['review_count'] = len(r['reviews'])
        r['failed_reviews'] = sum(not x['promoted'] for x in r['reviews'])
        r['final_attributes'] = next(reversed(r['monthly'].values()))
        r['quarters_high_buffer_recovery'] = [a for a in r['quarter_actions'] if
            a['action'] == 'Health recovery' and a['before']['health'] >= 7 and a['month'] < 45]
        r['plateau_actions'] = [a for a in r['quarter_actions'] if a['same_month'] and
            a['before']['level'] == a['after']['level'] and
            ((a['action'] == 'Prepare report materials' and a['delta'].get('output') == 0) or
             (a['action'] == 'Network maintenance' and a['delta'].get('network') == 0) or
             (a['action'] == 'Apply for a key project' and all(a['delta'].get(k) == 0 for k in ('skill', 'network', 'output'))))]
        r['observations'] = [
            {'month': o['current_state']['time']['current_month'], 'status': o['current_state']['status'],
             'events': o.get('events'), 'current_event': o.get('current_event')}
            for o in r['observations']]
        records.append(r)

output = {'terminal_runs': len(records), 'interrupted': interrupted, 'runs': records,
          'limits': ['Uncontrolled random scenarios/model aliases/versions',
                     'No private promotion formula or branch counterfactual',
                     'Pre-settlement action input is not exact internal review input']}
(STAGE / 'all_public_run_audit.json').write_text(json.dumps(output, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
for r in records:
    s = r['score']
    print('RUN', r['origin'], r['id'], s['quantitative_score'], 'L'+str(r['final_attributes']['level']),
          'months', s['survival_months'], 'promotions', [p['month'] for p in r['promotions']],
          'SNO', [r['final_attributes'][k] for k in ('skill','network','output')],
          'highH',len(r['quarters_high_buffer_recovery']), 'zero',len(r['plateau_actions']))
print('TOTAL',len(records),'INTERRUPTED',len(interrupted))
latest = next(r for r in records if r['id'].endswith('20261021T152746Z/24abe4d3'))
print('LATEST_VERSION', latest['version'], latest['model'])
for v in latest['reviews']:
    print('LATEST_REVIEW', v['month'], 'L', v['before']['level'],
          'SNO', [v['before'][k] for k in ('skill','network','output')],
          '->L', v['after']['level'], 'grade', v['grade'])
print('LATEST_QUARTERS', latest['quarter_counts'])
for a in latest['quarter_actions']:
    print('LATEST_Q',a['month'],a['action'],'SNOH',
          [a['before'][k] for k in ('skill','network','output','health')],
          'delta',a['delta'], 'same_month',a['same_month'], 'NOTE',a['notes'])
print('L4_L5_REVIEWS')
for r in records:
    for v in r['reviews']:
        if str(v['before']['level']).lstrip('L') in ('4','5'):
            print('REVIEW',r['origin'],r['id'], v['month'],v['before']['level'],
                  [v['before'][k] for k in ('skill','network','output')],
                  '->',v['after']['level'],v['grade'])
