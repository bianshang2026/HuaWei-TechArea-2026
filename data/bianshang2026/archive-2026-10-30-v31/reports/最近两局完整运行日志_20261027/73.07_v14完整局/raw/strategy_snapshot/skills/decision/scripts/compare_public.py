"""Compare two supplied public observations without files, network or simulator access."""
import json
import math
import sys

FIELDS = ('health', 'dignity', 'skill', 'network', 'output', 'wealth', 'energy')


def compare(payload):
    if not isinstance(payload, dict):
        raise ValueError('Input must be a JSON object')
    states = []
    for name in ('before', 'after'):
        observation = payload.get(name)
        if not isinstance(observation, dict) or not isinstance(observation.get('current_state'), dict):
            raise ValueError('Both public observations need current_state')
        state = observation['current_state']
        if not isinstance(state.get('status'), dict) or not isinstance(state.get('time'), dict):
            raise ValueError('Each public state needs status and time')
        month = state['time'].get('current_month')
        if isinstance(month, bool) or not isinstance(month, int) or month < 1:
            raise ValueError('Month must be a positive integer')
        states.append(state)
    before, after = states
    session = before.get('session_id')
    if not session or session != after.get('session_id'):
        raise ValueError('Both observations must belong to the same explicit session')
    if after['time']['current_month'] < before['time']['current_month']:
        raise ValueError('Observations cannot move backwards in time')
    changes = {}
    for name in FIELDS:
        values = [state['status'].get(name) for state in states]
        if all(not isinstance(value, bool) and isinstance(value, (int, float)) and math.isfinite(value)
               for value in values):
            changes[name] = values[1] - values[0]
    role_changed = before['status'].get('level') != after['status'].get('level')
    return {'session_id': session, 'net_changes': changes, 'role_changed': role_changed,
            'month_changed': before['time']['current_month'] != after['time']['current_month'],
            'attribution': 'Public net changes only; action causation is unverified',
            'official_action_executed': False}


def main():
    try:
        print(json.dumps(compare(json.load(sys.stdin)), ensure_ascii=True, allow_nan=False))
        return 0
    except (ValueError, TypeError, KeyError) as exc:
        print(json.dumps({'error': str(exc), 'official_action_executed': False}))
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
