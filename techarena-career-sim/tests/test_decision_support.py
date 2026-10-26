import copy
import importlib.util
from pathlib import Path

import pytest

path = Path(__file__).resolve().parents[1] / 'solution/skills/decision/scripts/decision_support.py'
spec = importlib.util.spec_from_file_location('decision_support', path)
support = importlib.util.module_from_spec(spec)
spec.loader.exec_module(support)


def observation(month=18, output=3):
    return {'current_state': {'session_id': 'one', 'time': {'current_month': month},
                             'status': {'level': 'L1', 'energy': 2, 'output': output,
                                        'dignity': 10, 'health': 8}},
            'current_event': {'title': 'Quarterly energy action allocation'},
            'choices': [{'choice': 7, 'action': 'Prepare report materials', 'energy_cost': 1},
                        {'choice': 9, 'action': 'Alternative with delayed benefit', 'energy_cost': 1}]}


def candidate(choice, value, **kwargs):
    return {'choice': choice, 'terminal_gain_range': value, 'elimination_risk': 'screened',
            'survival_evidence': 'public buffers and current warnings checked',
            'terminal_evidence': 'explicit hypothetical scenario; not measured reward', **kwargs}


def test_record_zero_gain_and_require_new_evidence():
    before = observation()
    after = observation()
    after['current_state']['status']['energy'] = 1
    ledger = support.update({}, before)
    ledger = support.update(ledger, after, {'choice': 7, 'success': True})
    assert ledger['last_result']['zero_visible_gain'] is True
    result = support.compare(ledger, [candidate(7, [2, 4]), candidate(9, [1, 3])])
    assert result['recommended_choice'] == 9
    assert result['candidates'][0]['reason'] == 'prior_zero_gain_requires_new_evidence'


def test_recovery_after_real_loss_is_not_blocked_by_prior_plateau():
    ledger = support.update({}, observation())
    ledger = support.update(ledger, observation(), {'choice': 7, 'success': True})
    ledger = support.update(ledger, observation(month=21, output=1))
    assert support.compare(ledger, [candidate(7, [1, 2])])['recommended_choice'] == 7


def test_cross_month_and_failed_actions_do_not_establish_zero_gain():
    for success, month in [(True, 19), (False, 18)]:
        ledger = support.update({}, observation())
        ledger = support.update(ledger, observation(month), {'choice': 7, 'success': success})
        assert ledger['last_result']['confounded'] is True
        assert not ledger.get('stalled_contexts')


def test_weak_review_is_survival_concern_even_with_high_health():
    obs = observation()
    obs['events'] = 'Half-year performance bonus (C): -0.3'
    ledger = support.update({}, obs)
    ledger = support.update(ledger, obs)
    assert ledger['review_recovery_required'] is True
    assert len(ledger['reviews']) == 1
    obs = observation(24)
    obs['events'] = 'Half-year performance bonus (B): 0.15'
    assert support.update(ledger, obs)['review_recovery_required'] is False


def test_terminal_value_can_prefer_delayed_gain_to_immediate_gain():
    ledger = support.update({}, observation())
    # Both are evaluated in terminal-score units; the second preserves a future opportunity.
    result = support.compare(ledger, [candidate(7, [0.1, 0.2]), candidate(9, [1, 2])])
    assert result['recommended_choice'] == 9


def test_known_elimination_cannot_be_bought_with_high_score():
    ledger = support.update({}, observation())
    result = support.compare(ledger, [candidate(7, [99, 100], elimination_risk='known'),
                                      candidate(9, [0, 1])])
    assert result['recommended_choice'] == 9


def test_uncertain_survival_and_missing_estimates_not_fabricated():
    ledger = support.update({}, observation())
    unknown = candidate(7, [1, 2], elimination_risk='uncertain')
    missing = candidate(9, [1, 2])
    del missing['terminal_gain_range']
    assert support.compare(ledger, [unknown, missing])['recommended_choice'] is None


def test_hidden_delayed_effect_can_justify_revisiting_zero_visible_gain():
    ledger = support.update({}, observation())
    ledger = support.update(ledger, observation(), {'choice': 7, 'success': True})
    proposal = candidate(7, [0.2, 0.8], changed_context_or_delayed_benefit_evidence='new public follow-up explicitly requires report')
    assert support.compare(ledger, [proposal])['recommended_choice'] == 7


def test_session_switch_illegal_choice_and_unaffordable_action():
    ledger = support.update({}, observation())
    switched = copy.deepcopy(observation())
    switched['current_state']['session_id'] = 'two'
    with pytest.raises(ValueError, match='different simulator session'):
        support.update(ledger, switched)
    assert support.compare(ledger, [candidate(1, [1, 2])])['recommended_choice'] is None
    low_energy = observation()
    low_energy['current_state']['status']['energy'] = 0
    assert support.compare(support.update({}, low_energy), [candidate(7, [1, 2])])['recommended_choice'] is None


def test_terminal_stops_and_malformed_estimate_is_rejected():
    obs = observation()
    obs['ending_score'] = {'completed': False}
    assert support.compare(support.update({}, obs), [candidate(7, [1, 2])])['reason'] == 'terminal'
    with pytest.raises(ValueError, match='finite ordered'):
        support.compare(support.update({}, observation()), [candidate(7, [float('nan'), 2])])


def test_cli_persists_public_ledger_without_model(tmp_path):
    import json
    import subprocess
    import sys
    state = tmp_path / 'memory/career-one.json'
    for request in [{'observation': observation()},
                    {'observation': observation(), 'executed_action': {'choice': 7, 'success': True}},
                    {'candidates': [candidate(7, [1, 2]), candidate(9, [0.5, 1])]}]:
        result = subprocess.run([sys.executable, str(path), '--state', str(state)], cwd=tmp_path,
                                input=json.dumps(request), text=True, capture_output=True, check=True)
    assert json.loads(result.stdout)['recommended_choice'] == 9
    assert json.loads(state.read_text(encoding='utf-8'))['last_result']['zero_visible_gain']


def test_cli_refuses_state_outside_workspace_or_misnamed(tmp_path):
    import subprocess
    import sys
    (tmp_path / 'memory').mkdir()
    (tmp_path / 'memory/career-link.json').symlink_to(tmp_path.parent / 'escape.json')
    for state in [tmp_path.parent / 'career-x.json', 'memory/other.json', '../career-x.json',
                  'memory/career-link.json']:
        result = subprocess.run([sys.executable, str(path), '--state', str(state)], cwd=tmp_path,
                                input='{}', text=True, capture_output=True)
        assert result.returncode == 2, state
    assert not (tmp_path.parent / 'career-x.json').exists()
    assert not (tmp_path.parent / 'escape.json').exists()


def test_replay_ignores_skill_text_and_detects_actual_zero_gain(tmp_path):
    import json
    script = path.parents[4] / 'scripts/audit_strategy.py'
    audit_spec = importlib.util.spec_from_file_location('audit_strategy', script)
    audit_module = importlib.util.module_from_spec(audit_spec)
    audit_spec.loader.exec_module(audit_module)
    def result(name, data, cid):
        return {'kind': 'tool_result', 'payload': {'tool_name': name, 'tool_call_id': cid,
                'raw_output': {'result': data if isinstance(data, str) else json.dumps(data)}}}
    rows = [result('skill_tool', 'plain skill instructions', 'skill'),
            result('mcp_career-emulator-engine_observe', observation(), 'before'),
            {'kind': 'tool_call', 'payload': {'tool_call': {
                'name': 'mcp_career-emulator-engine_take_action', 'tool_call_id': 'action',
                'arguments': json.dumps({'choice': 7})}}},
            result('mcp_career-emulator-engine_take_action', {'success': True}, 'action'),
            result('mcp_career-emulator-engine_observe', observation(), 'after')]
    events = tmp_path / 'events.jsonl'
    events.write_text('\n'.join(json.dumps(row) for row in rows), encoding='utf-8')
    report = audit_module.audit(events, path)
    assert len(report['zero_visible_gain_actions']) == 1
    assert report['model_calls'] == 0
