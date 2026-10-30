"""Conditional observed returns, separated by environment and transition scope."""
from collections import Counter, defaultdict
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
data = json.loads((HERE / 'public_actions.json').read_text(encoding='utf-8'))
CURRENT = 'engine=1.0.6;data=1.0.8'
FIELDS = ('skill', 'network', 'output', 'health', 'dignity', 'wealth')


def group_summary(rows):
    summary = {'n': len(rows), 'sessions': len({r['session_id'] for r in rows}), 'stats': {}}
    for field in FIELDS:
        available = [r for r in rows if field in r['delta']]
        values = [r['delta'][field] for r in available]
        costs = sum(r['energy_cost'] for r in available)
        summary['stats'][field] = {'observed': len(values), 'positive': sum(v > 0 for v in values),
            'zero': sum(v == 0 for v in values), 'negative': sum(v < 0 for v in values),
            'net': sum(values), 'mean': sum(values) / len(values) if values else None,
            'net_per_energy': sum(values) / costs if costs else None}
    summary['energy_spent'] = sum(r['energy_cost'] for r in rows)
    summary['examples'] = [{key: r[key] for key in ('session_id', 'month', 'action', 'before', 'delta', 'source')} for r in rows[:3]]
    return summary


all_rows = []
for run in data['runs']:
    for row in run['actions']:
        all_rows.append({**row, 'session_id': run['session_id'], 'environment': run['environment']})
direct = [r for r in all_rows if r['same_month'] and r['same_level']]
current = [r for r in all_rows if r['environment'] == CURRENT]
current_direct = [r for r in current if r['same_month'] and r['same_level']]
groups = defaultdict(list)
for row in all_rows:
    scope = 'same_month_same_level' if row['same_month'] and row['same_level'] else 'transition_net_only'
    groups[(row['environment'], row['level'], row['kind'], row['action'], scope)].append(row)
matrix = [{'environment': key[0], 'level': key[1], 'kind': key[2], 'action': key[3], 'scope': key[4],
           'positive_visible_targets': sorted({target for r in rows for target, gain in r['advertised'].items() if target in FIELDS and gain > 0}),
           **group_summary(rows)} for key, rows in sorted(groups.items()) if key[2] in ('energy', 'main')]

conditions = defaultdict(list)
for row in direct:
    if row['kind'] not in ('energy', 'main'):
        continue
    for target, gain in row['advertised'].items():
        if target in FIELDS and gain > 0 and target in row['before']:
            conditions[(row['environment'], row['level'], row['action'], target, row['before'][target])].append(row)
condition_matrix = [{'environment': key[0], 'level': key[1], 'action': key[2], 'target': key[3], 'starting_value': key[4],
                     'kind': rows[0]['kind'], 'scope': 'same_month_same_level',
                     **group_summary(rows)} for key, rows in sorted(conditions.items())]

skill_sources = []
for env in sorted({r['environment'] for r in all_rows}):
    for level in sorted({r['level'] for r in all_rows if r['environment'] == env}):
        for kind in ('story', 'energy', 'main'):
            rows = [r for r in all_rows if r['environment'] == env and r['level'] == level
                    and r['same_level'] and r['kind'] == kind]
            if rows:
                skill_sources.append({'environment': env, 'level': level, 'kind': kind,
                                      'cross_month_rows': sum(not r['same_month'] for r in rows), **group_summary(rows)})

# Technical titles are an offline descriptive tag, never an event-answer policy.
technical_terms = ('architect', 'automati', 'framework', 'learn', 'certif', 'technical',
                   'method', 'training', 'mentor', 'ai tool', 'ai-generated', 'refactor', 'code review')
story_groups = defaultdict(list)
for row in current:
    if row['kind'] == 'story' and row['same_level']:
        tag = 'technical_learning_delivery' if any(term in row['event'].lower() for term in technical_terms) else 'other_story'
        story_groups[(row['level'], tag)].append(row)
story_types = [{'level': key[0], 'tag': key[1], **group_summary(rows)} for key, rows in sorted(story_groups.items())]

def aggregate(rows, kind, action):
    selected = [r for r in rows if r['kind'] == kind and r['action'] == action]
    return group_summary(selected)

overview = {'distinct_sessions': data['distinct_sessions'], 'raw_folders': data['source_folders'],
            'accepted_paired_actions': len(all_rows), 'same_month_same_level_actions': len(direct),
            'current_environment_sessions': len({r['session_id'] for r in current}), 'current_environment_actions': len(current),
            'current_same_month_same_level_actions': len(current_direct),
            'current_energy_actions': {a: aggregate(current_direct, 'energy', a)
                                     for a in sorted({r['action'] for r in current_direct if r['kind'] == 'energy'})},
            'source_environments': dict(Counter(run['environment'] for run in data['runs'])),
            'remote_game_overlap': data['remote_game_overlap']}
result = {'overview': overview, 'action_matrix': matrix, 'condition_matrix': condition_matrix,
          'skill_sources': skill_sources, 'descriptive_story_types': story_types,
          'limits': ['Observed marginal deltas are not randomised causal estimates',
                     'Different actions are selected in different states; missing alternatives cannot be counterfactually filled',
                     'Each target statistic is reported separately; incompatible raw points are not added',
                     'Visible zero for defusing risk does not imply no benefit',
                     'State-conditioned historical patterns are not official thresholds or fixed ceilings']}
(HERE / 'resource_evidence.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
print('OVERVIEW', json.dumps({k: v for k, v in overview.items() if k not in ('current_energy_actions', 'remote_game_overlap')}, ensure_ascii=False))
print('CURRENT_ENERGY', json.dumps({a: {k: v for k, v in s.items() if k != 'examples'} for a, s in overview['current_energy_actions'].items()}, ensure_ascii=False))
print('CURRENT_L4_SOURCES', json.dumps([{k: v for k, v in s.items() if k != 'examples'} for s in skill_sources if s['environment'] == CURRENT and s['level'] == 'L4'], ensure_ascii=False))
print('CURRENT_MAIN', json.dumps([{k: v for k, v in s.items() if k != 'examples'} for s in matrix if s['environment'] == CURRENT and s['kind'] == 'main'], ensure_ascii=False))
print('CONDITIONS', json.dumps([{'level': r['level'], 'action': r['action'], 'target': r['target'], 'start': r['starting_value'],
    'n': r['n'], 'sessions': r['sessions'], **r['stats'][r['target']]} for r in condition_matrix if r['environment'] == CURRENT and r['n'] >= 3], ensure_ascii=False))
