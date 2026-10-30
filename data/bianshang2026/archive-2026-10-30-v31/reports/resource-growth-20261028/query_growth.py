"""Offline evidence lookup. Reads exported public observations, never dispatches actions."""
import argparse
import json
from pathlib import Path


def query(data, level, target, start=None, environment='engine=1.0.6;data=1.0.8'):
    if start is None:
        matches = [row for row in data['action_matrix'] if row['environment'] == environment and row['level'] == level
                   and target in row['positive_visible_targets']]
    else:
        matches = [row for row in data['condition_matrix'] if row['environment'] == environment and row['level'] == level
                   and row['target'] == target and row['starting_value'] == start]
    results = []
    for row in matches:
        if target not in row['stats']:
            continue
        stat = row['stats'][target]
        results.append({'action': row['action'], 'kind': row.get('kind'),
            'scope': row.get('scope', 'same_month_same_level'), 'exact_start_matched': start,
            'calls': row['n'], 'sessions': row['sessions'], 'positive': stat['positive'], 'zero': stat['zero'],
            'negative': stat['negative'], 'mean_observed_target_change': stat['mean'],
            'target_change_per_energy': stat['net_per_energy'],
            'mean_health_change': row['stats']['health']['mean'],
            'mean_dignity_change': row['stats']['dignity']['mean'], 'examples': row['examples']})
    return {'level': level, 'target': target, 'starting_value': start, 'environment': environment,
            'sample_status': 'observed_examples' if results else 'no_matching_sample', 'results': results,
            'notice': 'Historical observed feedback, not a fixed cap, causal ranking, official rule or automatic best choice; no matching sample is not zero return'}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--level', required=True)
    parser.add_argument('--target', choices=('skill', 'network', 'output', 'health', 'dignity', 'wealth'), required=True)
    parser.add_argument('--start', type=float)
    parser.add_argument('--environment', default='engine=1.0.6;data=1.0.8')
    args = parser.parse_args()
    source = Path(__file__).resolve().parent / 'resource_evidence.json'
    print(json.dumps(query(json.loads(source.read_text(encoding='utf-8')), args.level, args.target, args.start, args.environment),
                     ensure_ascii=False, indent=2))
