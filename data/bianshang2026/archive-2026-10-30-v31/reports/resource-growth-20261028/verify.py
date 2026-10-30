"""Independent checks against known raw run counts, budgets and remote CSV rows."""
from collections import defaultdict
import csv
import hashlib
import json
from pathlib import Path
from query_growth import query

HERE = Path(__file__).resolve().parent
data = json.loads((HERE / 'public_actions.json').read_text(encoding='utf-8'))
evidence = json.loads((HERE / 'resource_evidence.json').read_text(encoding='utf-8'))
current = [run for run in data['runs'] if run['environment'] == 'engine=1.0.6;data=1.0.8']
assert sorted(len(run['actions']) for run in current) == [94, 199, 199, 200, 200]
assert sum(row['energy_cost'] for run in current for row in run['actions'] if row['kind'] == 'energy') == 213
assert sum(item['energy_spent'] for item in evidence['overview']['current_energy_actions'].values()) == 213
for run in current:
    sid = run['session_id']
    assert len({row['call_id'] for row in run['actions']}) == len(run['actions'])
    for row in run['actions']:
        if row['kind'] == 'energy':
            assert row['delta']['energy'] == -row['energy_cost']
        for field, change in row['delta'].items():
            assert change == row['after'][field] - row['before'][field]
csv_rows = list(csv.DictReader((HERE / 'references/candidates/Mikaela0127/analysis/actions.csv').open(encoding='utf-8', newline='')))
runs = {run['session_id']: run for run in data['runs']}
indexes = {}
for game, match in data['remote_game_overlap'].items():
    assert match['deduplicated_against_raw_logs'] and len(match['exact_session_matches']) == 1
    run = runs[match['exact_session_matches'][0]]
    indexes[game] = {row['source']['seq']: row for row in run['actions']}
checked, mismatches = 0, []
for item in csv_rows:
    row = indexes[item['game']].get(int(item['seq']))
    if not row or any(float(item[field]) != row['delta'].get(field) for field in ('skill', 'network', 'output', 'health', 'dignity', 'wealth', 'energy')):
        mismatches.append({'game': item['game'], 'seq': item['seq'], 'found': row is not None})
    else:
        checked += 1
assert not mismatches, mismatches[:8]
assert checked == 1057
exact = query(evidence, 'L4', 'output', 26)
assert len(exact['results']) == 1 and exact['results'][0]['zero'] == 3 and exact['results'][0]['positive'] == 0
assert exact['results'][0]['kind'] == 'energy'
missing = query(evidence, 'L9', 'skill', 999999)
assert missing['sample_status'] == 'no_matching_sample' and missing['results'] == []
skill = query(evidence, 'L4', 'skill')
assert all(row['action'] not in ('Defuse legacy risk', 'Health recovery') for row in skill['results'])
sources = {path: digest for run in data['runs'] for path, digest in run['source_hashes'].items()}
assert all(hashlib.sha256(Path(path).read_bytes()).hexdigest() == digest for path, digest in sources.items())
result = {'known_current_session_action_counts': True, 'current_energy_budget_reconciled': 213,
          'remote_csv_actions_independently_matched_to_raw': checked, 'remote_csv_mismatches': mismatches,
          'distinct_raw_source_files_unchanged': len(sources), 'model_calls': 0,
          'not_an_agent_performance_test': True}
(HERE / 'validation.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
print(json.dumps(result))
