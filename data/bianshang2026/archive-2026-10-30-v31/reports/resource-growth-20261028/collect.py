"""Collect accepted public actions from user-owned logs, with explicit pairing limits."""
from collections import Counter, defaultdict
import csv
import hashlib
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = Path(r'<PROJECT>')
FIELDS = ('health', 'dignity', 'skill', 'network', 'output', 'wealth', 'energy')


def load(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def numeric(value):
    return type(value) in (int, float) and math.isfinite(value)


def raw_result(node):
    raw = (node.get('raw_output') or {}).get('result')
    try:
        return json.loads(raw) if isinstance(raw, str) else raw
    except (ValueError, TypeError):
        return None


def parse(folder):
    report = load(folder / 'score_report.json')
    sid = report.get('session_id')
    if not sid:
        return None
    manifest = load(folder / 'run_manifest.json') if (folder / 'run_manifest.json').is_file() else {}
    packages = manifest.get('environment', {}).get('packages', {})
    environment = f"engine={packages.get('career-emulator-engine', '?')};data={packages.get('career-emulator-techarena', '?')}"
    run = {'session_id': sid, 'folder': str(folder), 'environment': environment,
           'packages': packages, 'score': report.get('ending_score'), 'strategy_digest': manifest.get('strategy_digest'),
           'actions': [], 'monthly': {}, 'issues': [], 'source_hashes': {}, 'tools': Counter(), 'observations': []}
    previous = None
    calls = {}
    pending = []
    processed = set()
    for path in sorted(folder.glob('events-*.jsonl')):
        content = path.read_bytes()
        run['source_hashes'][str(path)] = hashlib.sha256(content).hexdigest()
        for line_number, line in enumerate(content.decode('utf-8-sig').splitlines(), 1):
            try:
                row = json.loads(line)
            except ValueError:
                run['issues'].append({'kind': 'unparseable_row', 'file': path.name, 'line': line_number})
                continue
            node = row.get('payload') or {}
            node = node.get('delta', node)
            call = node.get('tool_call') or {}
            cid = node.get('tool_call_id') or call.get('tool_call_id')
            kind = row.get('kind')
            if cid and (kind, cid) in processed:
                continue
            if cid:
                processed.add((kind, cid))
            source = {'file': str(path), 'line': line_number, 'seq': row.get('seq')}
            if kind == 'tool_call':
                name = call.get('name', '')
                run['tools'][name] += 1
                if name.endswith('_take_action') and 'career-emulator-engine' in name and previous:
                    try:
                        args = call.get('arguments') or {}
                        args = json.loads(args) if isinstance(args, str) else args
                    except ValueError:
                        continue
                    chosen = next((c for c in previous.get('choices', []) if c.get('choice') == args.get('choice')), None)
                    if chosen:
                        state = previous['current_state']
                        calls[cid] = {'call_id': cid, 'choice': args['choice'], 'offer': chosen,
                                      'action': chosen.get('action'), 'month': state['time']['current_month'],
                                      'before': state['status'], 'level': state['status'].get('level'),
                                      'event': (previous.get('current_event') or {}).get('title', ''),
                                      'notes': args.get('notes', ''), 'source': source,
                                      'before_source': run['last_observation_source']}
                continue
            name = node.get('tool_name', '')
            if kind != 'tool_result' or 'career-emulator-engine' not in name:
                continue
            result = raw_result(node)
            if not isinstance(result, dict):
                continue
            if name.endswith('_take_action'):
                if result.get('success') is True and cid in calls:
                    pending.append(calls[cid])
                elif cid in calls:
                    run['issues'].append({'kind': 'rejected_action', 'source': source, 'call_id': cid})
            if name.endswith('_observe') and isinstance(result.get('current_state'), dict):
                state = result['current_state']
                observed_sid = state.get('session_id') or result.get('session_id')
                if observed_sid != sid:
                    run['issues'].append({'kind': 'session_mismatch', 'source': source})
                    continue
                if pending:
                    if len(pending) == 1:
                        item = pending[0]
                        after = state.get('status') or {}
                        updates = item['offer'].get('status_updates') or {}
                        cost = item['offer'].get('energy_cost')
                        item.update(after=after, after_month=state['time']['current_month'], after_source=source,
                                    same_month=item['month'] == state['time']['current_month'],
                                    same_level=item['level'] == after.get('level'),
                                    kind='energy' if numeric(cost) and cost > 0 else 'main' if updates else
                                    'quarter_other' if 'quarter' in item['event'].lower() or '季度' in item['event'] else 'story',
                                    energy_cost=cost if numeric(cost) else 0,
                                    advertised={str(k).lower(): v for k, v in updates.items() if numeric(v)},
                                    delta={k: after[k] - item['before'][k] for k in FIELDS
                                           if numeric(after.get(k)) and numeric(item['before'].get(k))})
                        run['actions'].append(item)
                    else:
                        run['issues'].append({'kind': 'multiple_accepted_before_observe', 'calls': [p['call_id'] for p in pending]})
                    pending = []
                previous = result
                run['last_observation_source'] = source
                run['monthly'][str(state['time']['current_month'])] = state['status']
                run['observations'].append({'month': state['time']['current_month'], 'status': state['status'],
                                            'events': result.get('events'), 'source': source})
        if hashlib.sha256(path.read_bytes()).hexdigest() != run['source_hashes'][str(path)]:
            run['issues'].append({'kind': 'source_changed_during_read', 'file': str(path)})
    if pending:
        run['issues'].append({'kind': 'accepted_without_followup', 'calls': [p['call_id'] for p in pending]})
    return run


folders = {p.parent for p in (ROOT / '.career_sim_runner/career_emu/outputs').rglob('score_report.json')}
old_index = load(ROOT / 'docs/promotion-bottleneck-20261021/run_index.json')
folders.update(Path(item['path']) for item in old_index if (Path(item['path']) / 'score_report.json').is_file())
raw_runs = [run for folder in sorted(folders, key=str) if (run := parse(folder))]
runs = {}
conflicts = []
for raw in raw_runs:
    sid = raw['session_id']
    if sid not in runs:
        runs[sid] = {**raw, 'folders': [raw['folder']], 'actions': {}, 'observations': [], 'source_hashes': {}}
    target = runs[sid]
    if raw['folder'] not in target['folders']:
        target['folders'].append(raw['folder'])
    if raw['score']:
        target['score'] = raw['score']
    if target['environment'].endswith('data=?') and not raw['environment'].endswith('data=?'):
        target['environment'], target['packages'] = raw['environment'], raw['packages']
    target['source_hashes'].update(raw['source_hashes'])
    target['observations'].extend(raw['observations'])
    target['monthly'].update(raw['monthly'])
    for action in raw['actions']:
        cid = action['call_id']
        previous = target['actions'].get(cid)
        if previous and any(previous.get(key) != action.get(key) for key in ('before', 'after', 'choice', 'month', 'after_month')):
            conflicts.append({'session_id': sid, 'call_id': cid})
            continue
        target['actions'][cid] = action
    target['issues'].extend(item for item in raw['issues'] if item not in target['issues'])
for conflict in conflicts:
    runs[conflict['session_id']]['actions'].pop(conflict['call_id'], None)
for run in runs.values():
    run['actions'] = sorted(run['actions'].values(), key=lambda item: (item['month'], str(item['source']['file']), item['source']['line']))
    run['tools'] = dict(run['tools'])
    run.pop('last_observation_source', None)

# Link remote CSV games by entire final-month public-stat trajectories, not scores alone.
reference = HERE / 'references/candidates/Mikaela0127/analysis'
remote_monthly = defaultdict(dict)
with (reference / 'monthly.csv').open(encoding='utf-8', newline='') as handle:
    for item in csv.DictReader(handle):
        remote_monthly[item['game']][item['month']] = {key: item[key] if key == 'level' else int(item[key])
            for key in ('level', *FIELDS)}
matches = {}
for game, months in remote_monthly.items():
    exact = []
    for sid, run in runs.items():
        if set(months) != set(run['monthly']):
            continue
        if all(all(run['monthly'][month].get(k) == v for k, v in values.items()) for month, values in months.items()):
            exact.append(sid)
    matches[game] = {'exact_session_matches': exact, 'deduplicated_against_raw_logs': len(exact) == 1}
with (reference / 'actions.csv').open(encoding='utf-8', newline='') as handle:
    remote_actions = list(csv.DictReader(handle))
remote_counts = Counter(item['game'] for item in remote_actions)
for game, info in matches.items():
    info['csv_action_rows'] = remote_counts[game]
    if info['deduplicated_against_raw_logs']:
        raw = runs[info['exact_session_matches'][0]]
        info['raw_accepted_paired_actions'] = len(raw['actions'])
        info['raw_folders'] = raw['folders']
result = {'source_folders': len(raw_runs), 'distinct_sessions': len(runs), 'conflicting_call_ids_excluded': conflicts,
          'remote_csv_rows': len(remote_actions), 'remote_game_overlap': matches,
          'runs': list(runs.values()), 'limits': ['Only accepted actions with one next public observation are paired',
            'Cross-month/role transitions are confounded; same-month observations can still hide other effects',
            'Missing environment is not filled from the current installation',
            'Remote CSV attempts are not merged as additional independent evidence']}
(HERE / 'public_actions.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps({'folders': len(raw_runs), 'distinct_sessions': len(runs),
    'environment_sessions': dict(Counter(run['environment'] for run in runs.values())),
    'accepted_paired_actions': sum(len(run['actions']) for run in runs.values()),
    'conflicts_excluded': len(conflicts), 'remote_games': matches,
    'issue_types': dict(Counter(issue['kind'] for run in runs.values() for issue in run['issues']))}, ensure_ascii=False))
