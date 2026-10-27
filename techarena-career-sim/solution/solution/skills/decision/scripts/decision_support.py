"""Public-state decision ledger and conservative terminal-value comparison.

No simulator imports, model calls, hidden state, or automatic take_action calls.
CLI: python decision_support.py --state memory/career-SESSION.json < request.json
Requests contain observation and optionally executed_action (choice, success),
or candidates. Estimates are supplied hypotheses, never official score formulas.
"""
import argparse
import copy
import json
import math
from pathlib import Path
import re

TARGETS = {
    'Prepare report materials': ['output', 'dignity'],
    'Network maintenance': ['network', 'dignity'],
    'Health recovery': ['health'],
    'Mental recovery': ['dignity'],
    'High-intensity work': ['output'],
    'Intensive work': ['output'],  # label used by older handbook versions
    'Skill learning': ['skill'],
    'Apply for a key project': ['output', 'skill', 'network'],
    'Report results to your manager': ['output', 'network', 'dignity'],
    'Fight for resources': ['output', 'network'],
    'Apply for rotation': ['skill', 'network'],
    'Showcase results': ['output', 'dignity'],
    'Build a mentorship': ['skill', 'network'],
    'Repair a key relationship': ['network', 'dignity'],
    'Lay low and reduce risk': [],  # Hidden-risk benefit must not be marked useless.
}


def _state(observation):
    return observation.get('current_state', {})


def _key(observation, action, targets):
    state = _state(observation)
    stats = state.get('status', {})
    return json.dumps([state.get('session_id'), stats.get('level'),
                       observation.get('current_event', {}).get('title'), action,
                       {k: stats.get(k) for k in targets}], sort_keys=True)


def update(ledger, observation, executed_action=None):
    """Observe a committed action once; unchanged month is needed for attribution."""
    ledger = copy.deepcopy(ledger or {})
    session = _state(observation).get('session_id')
    if not session:
        raise ValueError('A public simulator session_id is required')
    if ledger.get('session_id') not in (None, session):
        raise ValueError('Ledger belongs to a different simulator session')
    ledger['session_id'] = session
    previous = ledger.get('observation')
    if previous and executed_action:
        choice = executed_action.get('choice')
        option = next((c for c in previous.get('choices', []) if c.get('choice') == choice), None)
        if type(choice) is not int or option is None:
            raise ValueError('Executed choice was not offered in the previous observation')
        before, after = _state(previous), _state(observation)
        a, b = before.get('status', {}), after.get('status', {})
        targets = TARGETS.get(option.get('action'), [])
        month_before = before.get('time', {}).get('current_month')
        month_after = after.get('time', {}).get('current_month')
        same_month = type(month_before) is int and month_before == month_after
        same_level = a.get('level') == b.get('level')
        delta = {k: b[k] - a[k] for k in a.keys() & b.keys()
                 if type(a[k]) in (int, float) and type(b[k]) in (int, float)}
        attributable = same_month and same_level and executed_action.get('success') is True
        zero = attributable and bool(targets) and all(k in delta and delta[k] == 0 for k in targets)
        record = {'action': option.get('action'), 'month': before.get('time', {}).get('current_month'),
                  'delta': delta, 'confounded': not attributable, 'zero_visible_gain': zero}
        ledger['last_result'] = record
        ledger['recent_results'] = (ledger.get('recent_results', []) + [record])[-24:]
        key = _key(previous, option.get('action'), targets)
        stalled = ledger.setdefault('stalled_contexts', {})
        if zero:
            stalled[key] = stalled.get(key, 0) + 1
        elif attributable and any(delta.get(k, 0) > 0 for k in targets):
            stalled.pop(key, None)
        # Memory remains bounded; a missing old entry means unknown, not proven gain.
        ledger['stalled_contexts'] = dict(list(stalled.items())[-128:])
    month = _state(observation).get('time', {}).get('current_month')
    feedback = str(observation.get('events') or '')
    grade = re.search(r'Half-year performance bonus\s*\(([SABCD])\)', feedback)
    if grade:
        reviews = ledger.setdefault('reviews', [])
        if not any(item['month'] == month for item in reviews):
            reviews.append({'month': month, 'grade': grade.group(1),
                            'level': _state(observation).get('status', {}).get('level')})
        ledger['reviews'] = reviews[-8:]
    ledger['review_recovery_required'] = bool(ledger.get('reviews') and ledger['reviews'][-1]['grade'] in ('C', 'D'))
    # Public feedback is evidence, never a reconstruction of the hidden counter.
    signal = public_risk_signal(feedback)
    if signal != 'unknown':
        ledger['risk_signal'] = signal
    if executed_action and ledger.get('last_result', {}).get('action') == 'Defuse legacy risk':
        if executed_action.get('success') is True:
            ledger['last_defuse_month'] = ledger['last_result']['month']
    ledger['observation'] = observation
    return ledger


def public_risk_signal(feedback):
    """Classify public warnings without estimating hidden risk values."""
    text = str(feedback).lower()
    if any(x in text for x in ('landmines detonate', 'trust crisis', '全要炸', '自求多福')):
        return 'critical'
    if any(x in text for x in ('积攒了不少风险', 'accumulated risk', 'risk signals', 'friction rises')):
        return 'high'
    if any(x in text for x in ('近期有点风险', 'some risk')):
        return 'elevated'
    if '继续保持' in text:
        return 'reassuring'
    return 'unknown'


def policy_checks(ledger):
    """Return actionable public-state checks; no hidden formula or model call."""
    observation = ledger.get('observation', {})
    state = _state(observation)
    stats = state.get('status', {})
    month = state.get('time', {}).get('current_month')
    signal = ledger.get('risk_signal', 'unknown')
    due = signal in ('elevated', 'high', 'critical')
    last = ledger.get('last_defuse_month')
    if type(month) is int and type(last) is int and (month - 1) // 3 == (last - 1) // 3:
        due = False  # Already treated this quarter; warning may still need main-action support.
    rows = []
    for option in observation.get('choices', []):
        action = option.get('action')
        targets = TARGETS.get(action, [])
        repeated = ledger.get('stalled_contexts', {}).get(_key(observation, action, targets), 0)
        cost = option.get('energy_cost')
        affordable = not (type(cost) in (int, float) and type(stats.get('energy')) in (int, float)
                          and cost > stats['energy'])
        hazards = []
        updates = option.get('status_updates', {})
        if not isinstance(updates, dict):
            updates = {}
        risk_gain = updates.get('HiddenRisk', updates.get('hidden_risk', 0))
        if (type(risk_gain) in (int, float) and risk_gain > 0) or action in ('High-intensity work', 'Intensive work'):
            hazards.append('adds_risk: prefer report preparation; avoid under unresolved warnings')
        if repeated:
            hazards.append('same_context_zero_gain: require fresh evidence')
        for field in ('health', 'dignity'):
            change = updates.get(field.capitalize(), updates.get(field, 0))
            value = stats.get(field)
            if type(value) in (int, float) and type(change) in (int, float) and change < 0 and value + change <= 3:
                hazards.append(field + '_buffer_at_risk')
        rows.append({'choice': option.get('choice'), 'action': action, 'affordable': affordable,
                     'hazards': hazards})
    return {'risk_signal': signal, 'defuse_due': due,
            'review_recovery_required': ledger.get('review_recovery_required', False),
            'health_recovery_priority': type(stats.get('health')) in (int, float) and stats['health'] <= 4,
            'dignity_recovery_priority': type(stats.get('dignity')) in (int, float) and stats['dignity'] <= 3,
            'choices': rows,
            'notice': 'Policy margins are strategy choices, not official failure thresholds.'}


def _interval(value):
    if (not isinstance(value, list) or len(value) != 2
            or not all(type(x) in (int, float) and math.isfinite(x) for x in value)
            or value[0] > value[1]):
        raise ValueError('terminal_gain_range must be two finite ordered estimates')
    return value


def compare(ledger, candidates):
    """Gate legality/survival before ranking net terminal-score gain hypotheses."""
    observation = ledger.get('observation', {})
    if observation.get('ending_score') is not None:
        return {'recommended_choice': None, 'reason': 'terminal', 'candidates': []}
    stats = _state(observation).get('status', {})
    offered = {c['choice']: c for c in observation.get('choices', [])}
    results = []
    for candidate in candidates:
        result = dict(candidate)
        choice = candidate.get('choice')
        result['eligible'] = False
        if type(choice) is not int or choice not in offered:
            result['reason'] = 'unoffered_choice'
        elif candidate.get('elimination_risk') == 'known':
            result['reason'] = 'survival_constraint'
        elif candidate.get('elimination_risk') != 'screened':
            result['reason'] = 'survival_evidence_missing'
        elif not candidate.get('survival_evidence'):
            result['reason'] = 'survival_evidence_missing'
        else:
            option = offered[choice]
            cost = option.get('energy_cost')  # Only explicitly supplied public costs.
            if type(cost) in (int, float) and type(stats.get('energy')) in (int, float) and cost > stats['energy']:
                result['reason'] = 'insufficient_energy'
            else:
                action = option.get('action')
                key = _key(observation, action, TARGETS.get(action, []))
                repeat = ledger.get('stalled_contexts', {}).get(key, 0)
                result['prior_zero_gain_count'] = repeat
                if repeat and not candidate.get('changed_context_or_delayed_benefit_evidence'):
                    result['reason'] = 'prior_zero_gain_requires_new_evidence'
                elif not candidate.get('terminal_evidence'):
                    result['reason'] = 'terminal_evidence_missing'
                elif 'terminal_gain_range' not in candidate:
                    result['reason'] = 'terminal_estimate_missing'
                else:
                    low, high = _interval(candidate['terminal_gain_range'])
                    result.update(eligible=True, reason='estimated_not_verified', lower=low, upper=high)
        results.append(result)
    ranked = sorted((r for r in results if r['eligible']), key=lambda r: (r['lower'], r['upper']), reverse=True)
    return {'recommended_choice': ranked[0]['choice'] if ranked else None,
            'reason': 'conservative_terminal_estimate' if ranked else 'need_public_evidence_or_least_harmful_reassessment',
            'review_recovery_required': ledger.get('review_recovery_required', False),
            'candidates': results,
            'notice': 'Estimates are hypotheses in a shared terminal-score unit, not measured rewards or a survival guarantee.'}


def main():
    import sys
    parser = argparse.ArgumentParser()
    parser.add_argument('--state', type=Path, required=True)
    args = parser.parse_args()
    # Only this helper's own ledger, inside the working directory, may be written.
    # resolve() follows existing symlinks before the check; update() also refuses
    # a ledger that belongs to a different session.
    state = args.state.resolve()
    if not state.is_relative_to(Path.cwd().resolve()) or not re.fullmatch(r'career-[\w-]+\.json', state.name):
        parser.error('--state must be a career-<session>.json file inside the working directory')
    args.state = state
    request = json.load(sys.stdin)
    ledger = json.loads(args.state.read_text(encoding='utf-8')) if args.state.exists() else {}
    if not isinstance(ledger, dict) or (ledger and 'session_id' not in ledger):
        parser.error('--state exists but is not a decision ledger')
    if 'observation' in request:
        ledger = update(ledger, request['observation'], request.get('executed_action'))
    result = compare(ledger, request['candidates']) if 'candidates' in request else {
        'last_result': ledger.get('last_result'), 'reviews': ledger.get('reviews', []),
        'review_recovery_required': ledger.get('review_recovery_required', False),
        'policy_checks': policy_checks(ledger)}
    args.state.parent.mkdir(parents=True, exist_ok=True)
    # Agent-owned memory is separate from simulator storage and evidence logs.
    args.state.write_text(json.dumps(ledger, ensure_ascii=False), encoding='utf-8')
    print(json.dumps(result, ensure_ascii=True))


if __name__ == '__main__':
    main()
