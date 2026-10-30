"""Bounded current-run facts from supplied public observations; JSON input/output only."""
from copy import deepcopy
import json
import math
import sys

FIELDS = ('health', 'dignity', 'skill', 'network', 'output', 'wealth', 'energy')
FEEDBACK_LIMIT = 6  # Memory capacity, never a simulation threshold.
TEXT_LIMIT = 280


def advance(memory, observation):
    if not isinstance(memory, dict) or not isinstance(observation, dict):
        raise ValueError('Memory and observation must be objects')
    current = observation.get('current_state')
    if not isinstance(current, dict) or not isinstance(current.get('status'), dict):
        raise ValueError('Public observation must contain current_state and status')
    sid = current.get('session_id') or observation.get('session_id')
    month = current.get('time', {}).get('current_month')
    if not isinstance(sid, str) or not sid:
        raise ValueError('An explicit public session is required')
    if isinstance(month, bool) or not isinstance(month, int) or month < 1:
        raise ValueError('Public month must be a positive integer')
    if memory.get('session_id') and memory['session_id'] != sid:
        raise ValueError('Current-run memory cannot cross sessions')
    if isinstance(memory.get('month'), int) and month < memory['month']:
        raise ValueError('Current-run memory cannot move backwards')
    state = deepcopy(memory)
    status = current['status']
    stats = {name: value for name in FIELDS if not isinstance(value := status.get(name), bool)
             and isinstance(value, (int, float)) and math.isfinite(value)}
    role = str(status.get('level', 'unknown'))[:80]
    previous = state.get('stats', {})
    role_changed = bool(state) and role != state.get('role')
    month_changed = bool(state) and month != state.get('month')
    delta = {name: stats[name] - previous[name] for name in stats.keys() & previous.keys()}
    if not state or role_changed:
        state['baseline'] = {'month': month, 'role': role, 'stats': dict(stats)}
    feedback = state.get('feedback', [])
    if not isinstance(feedback, list):
        raise ValueError('Stored feedback must be a list')
    for key in ('events', 'warning'):
        messages = observation.get(key)
        if not messages:
            continue
        for item in messages if isinstance(messages, list) else [messages]:
            text = item if isinstance(item, str) else json.dumps(item, ensure_ascii=False, sort_keys=True)
            entry = {'month': month, 'role': role, 'text': text[:TEXT_LIMIT], 'truncated': len(text) > TEXT_LIMIT}
            if entry not in feedback:
                feedback.append(entry)
    state.update(session_id=sid, month=month, role=role, stats=stats, feedback=feedback[-FEEDBACK_LIMIT:],
                 event=str((observation.get('current_event') or {}).get('title', ''))[:160],
                 last_net_change=delta, month_changed=month_changed, role_changed=role_changed,
                 attribution='Net change only; action causation and review confirmation are unverified')
    return state


def compact(memory):
    if not isinstance(memory, dict) or not memory.get('session_id'):
        return {}
    keys = ('session_id', 'month', 'role', 'stats', 'baseline', 'last_net_change', 'month_changed',
            'role_changed', 'event', 'feedback', 'attribution')
    result = {key: deepcopy(memory[key]) for key in keys if key in memory}
    while len(json.dumps(result, ensure_ascii=False)) > 2800 and result.get('feedback'):
        result['feedback'].pop(0)
    result['notice'] = 'Bounded prior public facts, not a fresh observation or hidden rule; empty feedback does not clear a warning'
    return result


def main():
    try:
        payload = json.load(sys.stdin)
        if not isinstance(payload, dict):
            raise ValueError('Input must be an object')
        state = advance(payload.get('memory', {}), payload.get('observation'))
        print(json.dumps({'memory': state, 'summary': compact(state), 'official_action_executed': False},
                         ensure_ascii=True, allow_nan=False))
        return 0
    except (ValueError, TypeError, KeyError, AttributeError) as exc:
        print(json.dumps({'error': str(exc), 'official_action_executed': False}))
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
