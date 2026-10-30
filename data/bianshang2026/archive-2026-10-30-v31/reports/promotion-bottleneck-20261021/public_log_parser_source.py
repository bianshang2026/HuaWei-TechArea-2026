"""Read provided public logs and reports only; no execution of handover code."""
from pathlib import Path
from collections import Counter
import json
import statistics

ROOT = Path(r'<USER_HOME>\Documents\xwechat_files\wxid_mvp05f8c22v922_7dfd\msg\file\2026-10\career-sim-outputs-2026-10-20\career-sim-outputs-2026-10-20')
OUT = Path(__file__).parent


def parse(folder):
    report = json.loads((folder / 'score_report.json').read_text(encoding='utf-8'))
    seen = set()
    tools = Counter()
    duplicate = 0
    observations = []
    actions = []
    previous = None
    pending = None
    successes = {}
    end = None
    for line in next(folder.glob('events-*.jsonl')).read_text(encoding='utf-8').splitlines():
        row = json.loads(line)
        node = row.get('payload', {})
        node = node.get('delta', node)
        call = node.get('tool_call', {})
        cid = node.get('tool_call_id') or call.get('tool_call_id')
        kind = row.get('kind')
        if cid and kind in ('tool_call', 'tool_result'):
            if (kind, cid) in seen:
                duplicate += 1
                continue
            seen.add((kind, cid))
        if kind == 'tool_call' and call:
            name = call.get('name', '')
            tools[name] += 1
            if name.endswith('_take_action') and previous:
                args = call.get('arguments', {})
                args = json.loads(args) if isinstance(args, str) else args
                chosen = next((c for c in previous.get('choices', []) if c.get('choice') == args.get('choice')), {})
                pending = {'cid': cid, 'choice': args.get('choice'), 'action': chosen.get('action'),
                           'before': previous, 'offer': chosen, 'note': args.get('notes', '')}
        if kind != 'tool_result':
            continue
        name = node.get('tool_name', '')
        if not name.startswith('mcp_career-emulator-engine_'):
            continue
        raw = node.get('raw_output', {}).get('result')
        try:
            raw = json.loads(raw) if isinstance(raw, str) else raw
        except ValueError:
            continue
        if not isinstance(raw, dict):
            continue
        if name.endswith('_take_action'):
            successes[cid] = raw.get('success') is True
        if name.endswith('_observe') and 'current_state' in raw:
            observations.append(raw)
            if pending:
                a = pending['before']['current_state']
                b = raw['current_state']
                pending['after'] = raw
                pending['same_month'] = a['time']['current_month'] == b['time']['current_month']
                pending['delta'] = {k: b['status'][k] - value for k, value in a['status'].items()
                                    if type(value) in (int, float) and type(b['status'].get(k)) in (int, float)}
                actions.append(pending)
                pending = None
            if raw.get('ending_score') is not None:
                end = raw['ending_score']
            previous = raw
    promotions = []
    level = None
    monthly = {}
    for observation in observations:
        state = observation['current_state']
        month = state['time']['current_month']
        current_level = state['status']['level']
        if level and level != current_level:
            promotions.append({'month': month, 'from': level, 'to': current_level})
        level = current_level
        monthly[month] = state['status']
    quarterly = [a for a in actions if 'Quarterly' in str(a['before'].get('current_event', {}).get('title'))]
    review = []
    used_months = set()
    for action in actions:
        after = action['after']
        month = after['current_state']['time']['current_month']
        if 'Half-year performance bonus' in str(after.get('events', '')) and month not in used_months:
            used_months.add(month)
            review.append({'month': month, 'before_month': action['before']['current_state']['time']['current_month'],
                           'before': action['before']['current_state']['status'],
                           'after': after['current_state']['status'], 'feedback': after.get('events', '')})
    score = report.get('ending_score') or {}
    assert end, f'No public ending_score in {folder}'
    assert score == end, f'Report/public ending mismatch: {folder}'
    assert {o['current_state']['session_id'] for o in observations} == {report['session_id']}
    record = {'submission': report['submission_name'], 'run': folder.name,
              'score': score, 'token_usage': report.get('token_usage'), 'tools': dict(tools),
              'action_successes': sum(successes.values()), 'paired_actions': len(actions),
              'duplicate_wrappers': duplicate, 'promotions': promotions, 'monthly': monthly,
              'quarterly': [{k: v for k, v in a.items() if k not in ('before', 'after')}
                            | {'month': a['before']['current_state']['time']['current_month'],
                               'level': a['before']['current_state']['status']['level'],
                               'phase': a['before'].get('current_event', {}).get('title'),
                               'before': a['before']['current_state']['status'],
                               'after': a['after']['current_state']['status']} for a in quarterly],
              'reviews': review, 'report_matches_public_ending': True,
              'snapshot_manifest_present': (folder / 'run_manifest.json').exists()}
    return record


records = [parse(p.parent) for p in sorted(ROOT.rglob('score_report.json'))]
(OUT / 'raw_run_audit.json').write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding='utf-8')
for r in records:
    dimensions = {x['name']: x for x in r['score']['dimensions']}
    print(json.dumps({'submission': r['submission'], 'run': r['run'], 'score': r['score']['quantitative_score'],
                      'level': dimensions['level']['raw_value'], 'months': r['score']['survival_months'],
                      'risk': dimensions['risk_control']['raw_value'], 'skill': dimensions['skill']['raw_value'],
                      'wealth': dimensions['wealth']['raw_value'], 'tools': r['tools'], 'promotions': r['promotions'],
                      'public_score_matches': r['report_matches_public_ending']}, ensure_ascii=True))
for name in sorted({r['submission'] for r in records}):
    group = [r for r in records if r['submission'] == name]
    print('MEAN', name, round(statistics.mean(r['score']['quantitative_score'] for r in group), 2))
