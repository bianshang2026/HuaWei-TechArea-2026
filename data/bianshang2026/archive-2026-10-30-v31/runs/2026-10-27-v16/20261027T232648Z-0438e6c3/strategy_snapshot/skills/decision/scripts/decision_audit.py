"""Audit supplied public transitions or tool names; JSON I/O only, no dispatch."""
from copy import deepcopy
import hashlib
import json
import math
import sys

FIELDS = ('health', 'dignity', 'skill', 'network', 'output', 'wealth', 'energy')
OFFER_LIMIT = 8  # Agent memory capacities, never simulation thresholds.
RECEIPT_LIMIT = 32
OPERATIONS = ('new_game', 'observe', 'take_action', 'check_latest_logs', 'show_employee_handbook')


def number(value):
    return not isinstance(value, bool) and isinstance(value, (int, float)) and math.isfinite(value)


def object_value(value, label):
    if not isinstance(value, dict):
        raise ValueError(label + ' must be an object')
    return value


def fingerprint(value):
    raw = json.dumps(value, ensure_ascii=True, sort_keys=True, allow_nan=False)
    return hashlib.sha256(raw.encode('utf-8')).hexdigest()


def public_state(observation):
    observation = object_value(observation, 'Observation')
    state = object_value(observation.get('current_state'), 'Public current_state')
    object_value(state.get('status'), 'Public status')
    time = object_value(state.get('time'), 'Public time')
    month = time.get('current_month')
    if isinstance(month, bool) or not isinstance(month, int) or month < 1:
        raise ValueError('Public month must be a positive integer')
    if not isinstance(state.get('session_id'), str) or not state['session_id']:
        raise ValueError('An explicit public session is required')
    if not isinstance(state['status'].get('level'), str) or not state['status']['level']:
        raise ValueError('An explicit public role is required')
    quarter = time.get('current_quarter')
    if quarter is not None and (type(quarter) is not int or quarter != (month - 1) // 3 + 1):
        raise ValueError('Supplied quarter contradicts the public calendar month; use the original observation')
    return state


def transition(payload):
    before = public_state(payload.get('before'))
    after = public_state(payload.get('after'))
    sid = before['session_id']
    if sid != after['session_id']:
        raise ValueError('Public observations cannot cross sessions')
    if after['time']['current_month'] < before['time']['current_month']:
        raise ValueError('Public observations cannot move backwards')
    receipt = object_value(payload.get('action_result'), 'Supplied official action result')
    if receipt.get('success') is not True:
        raise ValueError('Only a confirmed accepted action can be audited')
    if receipt.get('session_id') and receipt['session_id'] != sid:
        raise ValueError('Action result belongs to another session')
    choice = payload.get('choice')
    if isinstance(choice, bool) or not isinstance(choice, int):
        raise ValueError('Choice must be an offered integer')
    choices = payload['before'].get('choices')
    if not isinstance(choices, list):
        raise ValueError('The before observation must include offered choices')
    matches = [item for item in choices if isinstance(item, dict)
               and type(item.get('choice')) is int and item['choice'] == choice]
    if len(matches) != 1:
        raise ValueError('Choice must identify exactly one public offer')
    offer = matches[0]
    identifier = payload.get('transition_id')
    if not isinstance(identifier, str) or not identifier or len(identifier) > 160:
        raise ValueError('A short unique agent-owned transition_id is required')
    goals = payload.get('goals')
    if not isinstance(goals, list) or not goals or any(name not in FIELDS for name in goals):
        raise ValueError('Goals must name observable status fields')
    goals = list(dict.fromkeys(goals))
    memory = deepcopy(object_value(payload.get('memory', {}), 'Memory'))
    if memory.get('session_id') and memory['session_id'] != sid:
        raise ValueError('Current-run audit memory cannot cross sessions')
    receipts = object_value(memory.get('receipts', {}), 'Stored receipts')
    signature = fingerprint({key: payload.get(key) for key in
                             ('before', 'after', 'action_result', 'choice', 'transition_id', 'goals')})
    if identifier in receipts:
        if receipts[identifier] != signature:
            raise ValueError('A transition_id cannot be reused for different evidence')
        return {'duplicate': True, 'memory': memory, 'official_action_executed': False}
    if 'month' in memory and (type(memory['month']) is not int or after['time']['current_month'] < memory['month']):
        raise ValueError('Audit memory cannot move backwards')
    role = after['status']['level']
    role_changed = before['status']['level'] != role or bool(memory.get('role') and memory['role'] != role)
    offers = deepcopy(object_value(memory.get('offers', {}), 'Stored offer history')) if not role_changed else {}
    offer_key = fingerprint({key: value for key, value in offer.items() if key != 'choice'})
    history = object_value(offers.get(offer_key, {}), 'Stored offer evidence')
    shortfalls = deepcopy(object_value(history.get('shortfalls', {}), 'Stored shortfalls'))
    if any(key not in FIELDS or type(value) is not int or value < 0 for key, value in shortfalls.items()):
        raise ValueError('Stored shortfalls must be nonnegative observation counts')
    effects = object_value(offer.get('status_updates', {}), 'Public advertised effects')
    advertised = {str(key).lower(): value for key, value in effects.items()}
    delta = {name: after['status'][name] - before['status'][name] for name in FIELDS
             if number(before['status'].get(name)) and number(after['status'].get(name))}
    checks = {}
    repeated = []
    for name in goals:
        expected = advertised.get(name)
        if role_changed or not number(expected) or expected <= 0 or name not in delta:
            checks[name] = {'assessment': 'unverified', 'reason': 'Role changed, gain not advertised, or public value missing'}
            continue
        missed = delta[name] < expected and not math.isclose(delta[name], expected, rel_tol=1e-9, abs_tol=1e-9)
        count = shortfalls.get(name, 0) + 1 if missed else 0
        shortfalls[name] = count
        checks[name] = {'advertised_gain': expected, 'observed_net_change': delta[name],
                        'assessment': 'shortfall' if missed else 'observed_gain_met',
                        'successive_observed_shortfalls': count}
        if missed and count > 1:
            repeated.append(name)
    if not role_changed:
        offers.pop(offer_key, None)
        offers[offer_key] = {'shortfalls': shortfalls, 'month': after['time']['current_month']}
    receipts[identifier] = signature
    memory = {'session_id': sid, 'role': role, 'month': after['time']['current_month'],
              'offers': dict(list(offers.items())[-OFFER_LIMIT:]),
              'receipts': dict(list(receipts.items())[-RECEIPT_LIMIT:])}
    return {'duplicate': False, 'memory': memory, 'net_changes': delta, 'goal_checks': checks,
            'repeated_shortfall_goals': repeated, 'repeat_requires_new_rationale': bool(repeated),
            'role_changed': role_changed,
            'month_changed': before['time']['current_month'] != after['time']['current_month'],
            'unobserved_effects': [key for key in effects if str(key).lower() not in delta],
            'attribution': 'Net observations include settlement and other changes; neither action causation nor a hidden ceiling is established',
            'decision': 'Compare a feasible alternative; repetition needs a separately evidenced benefit or changed conditions' if repeated else 'Update the next decision from observed evidence',
            'official_action_executed': False}


def dispatch(payload):
    attempted = payload.get('attempted_name')
    registered = payload.get('registered_names')
    operation = payload.get('operation')
    if not isinstance(attempted, str) or not attempted:
        raise ValueError('Attempted name must be a nonempty string')
    if not isinstance(registered, list) or not registered or any(not isinstance(name, str) or not name for name in registered):
        raise ValueError('Supply actual registered function names')
    if operation not in OPERATIONS:
        raise ValueError('Operation must be one of the five official tools')
    exact = attempted in registered
    if exact and not (attempted == operation or attempted.endswith('_' + operation)):
        raise ValueError('Registered name does not match the intended operation')
    candidates = list(dict.fromkeys(name for name in registered if name == operation or name.endswith('_' + operation)))
    comparison = {}
    if not exact and len(candidates) == 1:
        expected = candidates[0]
        index = next((i for i, pair in enumerate(zip(attempted, expected)) if pair[0] != pair[1]),
                     min(len(attempted), len(expected)))
        comparison = {'first_difference_index': index, 'attempted_character': attempted[index:index + 1],
                      'registered_character': expected[index:index + 1]}
    return {'attempted_name': attempted, 'exact_registered_name': exact, 'registered_candidates': candidates,
            'character_comparison': comparison,
            'diagnosis': 'Name matches supplied registration; an actual lookup failure requires inspection, not unchanged retries' if exact
                         else 'Attempted name is absent from supplied registration; correct the function selection before reconsidering',
            'note': 'Notes punctuation does not change a function-name mismatch. This check does not prove dispatch or action execution',
            'official_action_executed': False, 'automatic_retry_performed': False}



def batch(payload):
    """Audit queued accepted investments together before a quarterly main action."""
    current = public_state(payload.get('current'))
    entries = payload.get('transitions')
    if not isinstance(entries, list) or len(entries) > 32:
        raise ValueError('A batch needs at most 32 queued receipts; this is an input capacity')
    memory = deepcopy(object_value(payload.get('memory', {}), 'Memory'))
    sid = current['session_id']
    role = current['status']['level']
    month = current['time']['current_month']
    if memory.get('session_id') and memory['session_id'] != sid:
        raise ValueError('Batch memory cannot cross sessions')
    results = []
    for item in entries:
        item = object_value(item, 'Queued transition')
        result = transition({**item, 'memory': memory})
        memory = result['memory']
        results.append({key: result[key] for key in ('duplicate', 'goal_checks', 'repeated_shortfall_goals',
                         'role_changed', 'month_changed') if key in result})
    if memory.get('session_id') and memory['session_id'] != sid:
        raise ValueError('Batch and current observation cannot cross sessions')
    if memory.get('month', month) > month:
        raise ValueError('Current observation cannot precede the audited evidence')
    if memory.get('role') != role:
        memory['offers'] = {}
    memory.update(session_id=sid, role=role, month=month)
    memory.setdefault('offers', {})
    memory.setdefault('receipts', {})
    repeated = sorted({field for record in memory['offers'].values()
                       for field, count in record.get('shortfalls', {}).items() if count > 1})
    return {'audit_kind': 'batch', 'checkpoint': {'session_id': sid, 'month': month, 'role': role},
            'receipts': results, 'memory': memory, 'repeated_shortfall_goals': repeated,
            'repeat_requires_new_rationale': bool(repeated), 'official_action_executed': False,
            'notice': 'A recorded checkpoint is not action permission or proof of complete evidence; compare alternatives before repeating failed gains'}


def compact_transition(payload):
    """Show one transition without a growing ledger or an automatic action ban."""
    result = transition({**payload, 'memory': {}, 'goals': list(FIELDS), 'transition_id': 'one-public-pair'})
    checks = {name: value for name, value in result['goal_checks'].items()
              if number(value.get('advertised_gain')) and value['advertised_gain'] > 0}
    return {'audit_kind': 'compact', 'net_changes': result['net_changes'], 'gain_checks': checks,
            'role_changed': result['role_changed'], 'month_changed': result['month_changed'],
            'unobserved_effects': result['unobserved_effects'],
            'inference_limits': {'fixed_ceiling_established': False, 'future_gains_ruled_out': False,
                                 'promotion_readiness_established': False, 'risk_resolution_established': False,
                                 'public_input_independently_verified': False},
            'notice': 'A shortfall is uncertainty, not a cap or action prohibition. Consider all visible changes, qualitative value and actual public feedback; never add incompatible stat units',
            'attribution': result['attribution'], 'official_action_executed': False}

def audit(payload):
    payload = object_value(payload, 'Input')
    if payload.get('mode') == 'compact':
        return compact_transition(payload)
    if payload.get('mode') == 'batch':
        return batch(payload)
    if payload.get('mode') == 'transition':
        return {**transition(payload), 'audit_kind': 'transition'}
    if payload.get('mode') == 'dispatch':
        return {**dispatch(payload), 'audit_kind': 'dispatch'}
    raise ValueError('Mode must be transition, dispatch or batch')


def main():
    try:
        result = audit(json.load(sys.stdin))
        print(json.dumps(result, ensure_ascii=True, allow_nan=False))
        return 0
    except (ValueError, TypeError, KeyError, AttributeError, OverflowError) as exc:
        print(json.dumps({'error': str(exc), 'official_action_executed': False}))
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
