"""Re-read historical public trajectories; does NOT run/evaluate a new model policy."""
from pathlib import Path
import hashlib
import json

stage = Path(__file__).resolve().parent
source = stage / 'public_log_parser_source.py'
namespace = {'__file__': str(source)}
# Reuse the already inspected public-log parser without executing its batch entrypoint.
text = source.read_text(encoding='utf-8').split('records = [parse(')[0]
text = text.replace('    return record', '    record["public_actions"] = actions\n    return record')
exec(compile(text, str(source), 'exec'), namespace)
root = Path(r'<PROJECT>/.career_sim_runner/career_emu/outputs/CareerSurvivor')
runs = {}
for label, path in [('v2', '20261020T195634Z/28b6be7c'), ('v3', '20261020T215549Z/a0f3f7d8'), ('v6', '20261021T005952Z/e39d7157')]:
    folder = root / path
    record = namespace['parse'](folder)
    log = next(folder.glob('events-*.jsonl'))
    runs[label] = record
    record['source'] = {'run': path, 'events_file': log.name, 'sha256': hashlib.sha256(log.read_bytes()).hexdigest()}

reviews = [r for r in runs['v2']['reviews'] if r['month'] in (30, 36, 42)]
assert len(reviews) == 3 and all(r['before']['output'] == 26 for r in reviews)
hi = [q for q in runs['v3']['quarterly'] if 'intensity' in str(q['action']).lower()]
zero = [q for q in hi if q['month'] in (24, 33, 39) and q['delta']['output'] == 0]
repair = [q for q in hi if q['month'] in (30, 36) and q['delta']['output'] > 0]
assert len(zero) == 3 and len(repair) == 2
last = [a for a in runs['v6']['public_actions'] if a['before']['current_state']['time']['current_month'] == 41]
assert len(last) == 1 and last[0]['choice'] == 2
assert runs['v6']['score']['completed'] is False and runs['v6']['score']['survival_months'] == 41
cases = {
    'kind': 'historical_fact_replay_only',
    'not_a_new_policy_evaluation': True, 'paid_model_calls': 0,
    'sources': {k: r['source'] for k, r in runs.items()},
    'report_matches_public_ending': {k: r['report_matches_public_ending'] for k, r in runs.items()},
    'unchanged_output_different_review_outcomes': reviews,
    'same_action_zero_growth': zero,
    'same_action_repairs_loss': repair,
    'terminal_story_with_unsupported_transfer_assumption': last[0],
    'limits': ['No unchosen branch simulation', 'No proof of new model adherence', 'No v7 score'],
}
(stage / 'historical_evidence.json').write_text(json.dumps(cases, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print(json.dumps({'public_endings_matched': 3, 'reviews': len(reviews), 'zero_growth': len(zero), 'loss_repair': len(repair), 'terminal_story': len(last), 'new_policy_evaluated': False}))
