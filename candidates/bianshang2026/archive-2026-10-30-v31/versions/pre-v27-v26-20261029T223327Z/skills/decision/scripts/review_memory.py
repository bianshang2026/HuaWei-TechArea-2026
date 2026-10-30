"""Bounded current-run facts from supplied public observations; JSON input/output only."""
from copy import deepcopy
import json
import hashlib
import re
import math
import sys

FIELDS = ('health', 'dignity', 'skill', 'network', 'output', 'wealth', 'energy')
FEEDBACK_LIMIT = 6  # Memory capacity, never a simulation threshold.
TEXT_LIMIT = 280



REVIEW_LIMIT = 8  # Agent-owned memory capacity, not an eligibility threshold.
BONUS_LINE = re.compile(r'Half-year performance bonus\s*\(([SABCD])\)\s*:[^\r\n]*', re.IGNORECASE)


def role_context(observation, previous=None):
    current = observation['current_state']
    after_role = current['status'].get('level')
    after_month = current['time']['current_month']
    result = {'before_role': None, 'after_role': after_role,
              'before_month': None, 'after_month': after_month,
              'change': 'unknown', 'independently_authenticated': False}
    if previous is None:
        return result
    if not isinstance(previous, dict) or not isinstance(previous.get('current_state'), dict):
        raise ValueError('previous_observation must be an original public observation')
    before = previous['current_state']
    sid = current.get('session_id') or observation.get('session_id')
    old_sid = before.get('session_id') or previous.get('session_id')
    month = before.get('time', {}).get('current_month')
    if old_sid != sid:
        raise ValueError('Review context cannot cross sessions')
    if type(month) is not int or month < 1 or month > after_month:
        raise ValueError('Previous review context must not be from the future')
    old_role = before.get('status', {}).get('level')
    result.update(before_role=old_role, before_month=month)
    result['change'] = context_change(result)
    return result


def context_change(context):
    if not isinstance(context, dict):
        return 'unknown'
    before, after = context.get('before_role'), context.get('after_role')
    if not all(isinstance(v, str) and re.fullmatch(r'L(?:[1-9]|10)', v) for v in (before, after)):
        return 'unknown'
    if before == after:
        return 'same_role'
    return 'observed_advancement' if int(after[1:]) > int(before[1:]) else 'other_role_change'


def explicit_reviews(observation, month, context=None):
    """Read only explicit public feedback markers, never infer grades from tone."""
    messages = observation.get('events') or []
    matches = []
    sources = []
    for text in messages if isinstance(messages, list) else [messages]:
        if not isinstance(text, str):
            continue
        found = list(BONUS_LINE.finditer(text))
        if found:
            matches.extend(found)
            sources.append(text)
    if not matches:
        return []
    grades = sorted({match.group(1).upper() for match in matches})
    quotes = list(dict.fromkeys(match.group(0)[:120] for match in matches))[:5]
    source = json.dumps(sources, ensure_ascii=False, separators=(',', ':'))
    return [{'observed_month': month, 'grade': grades[0] if len(grades) == 1 else None,
             'status': 'explicit' if len(grades) == 1 else 'ambiguous',
             'bonus_quote': '\n'.join(quotes),
             'source_sha256': hashlib.sha256(source.encode('utf-8')).hexdigest(),
             'role_context': deepcopy(context or {})}]


def retain_reviews(prior, fresh):
    if not isinstance(prior, list):
        raise ValueError('Stored reviews must be a list')
    kept = []
    for item in prior:
        if not isinstance(item, dict):
            raise ValueError('Stored review entries must be objects')
        item = deepcopy(item)
        quote = item.get('bonus_quote', '')
        grades = {match.group(1).upper() for match in BONUS_LINE.finditer(quote)} if isinstance(quote, str) else set()
        if item.get('grade') and grades != {item['grade']}:
            item.update(grade=None, status='memory_conflict')
        elif not grades:
            item.update(grade=None, status='unverified_memory')
        if 'role_context' in item:
            if not isinstance(item['role_context'], dict):
                raise ValueError('Stored role context must be an object')
            item['role_context']['change'] = context_change(item['role_context'])
        kept.append(item)
    for item in fresh:
        item = deepcopy(item)
        key = (item['observed_month'], item['source_sha256'])
        old = next((entry for entry in kept if (entry.get('observed_month'), entry.get('source_sha256')) == key), None)
        if (old and old.get('status') == 'explicit' and
                context_change(item.get('role_context')) == 'unknown' and
                context_change(old.get('role_context')) != 'unknown' and
                old.get('role_context', {}).get('after_role') == item.get('role_context', {}).get('after_role')):
            item['role_context'] = deepcopy(old['role_context'])
        kept = [old for old in kept if (old.get('observed_month'), old.get('source_sha256')) != key]
        kept.append(item)
    return kept[-REVIEW_LIMIT:]





def decision_focus(memory):
    """Keep an explicit poor review relevant until newer verified review evidence."""
    reviews = retain_reviews(memory.get('reviews', []), [])
    verified = [item for item in reviews if item.get('status') == 'explicit' and item.get('grade')]
    last = verified[-1] if verified else None
    change = context_change(last.get('role_context')) if last else 'unknown'
    attention = ('performance_recovery' if last and last['grade'] == 'D' else
                 'review_reassessment' if last and last['grade'] == 'C' and change != 'observed_advancement' else
                 'advancement' if last else 'verify_review_when_available')
    return {'primary_objective': 'performance_and_advancement',
            'review_attention': attention,
            'observed_role_change': change,
            'official_failure_count_reset': False,
            'last_verified_review': {key: last[key] for key in ('observed_month', 'grade')} if last else None,
            'health_objective': 'adequate_working_buffer',
            'health_recovery_proves_performance_repair': False,
            'official_failure_count_inferred': False,
            'promotion_readiness_proven': False,
            'notice': 'Agent policy attention only: link actions to exact feedback; assess physical threats separately; no health threshold or automatic action selection'}


def review_only(payload):
    observation = payload.get('observation')
    state = advance(payload.get('memory', {}), observation, payload.get('previous_observation'))
    fresh = explicit_reviews(observation, state['month'])
    latest = state['reviews'][-1] if fresh else None
    return {'audit_kind': 'review', 'memory': {'session_id': state['session_id'], 'month': state['month'],
                                              'reviews': state['reviews']},
            'latest_review': latest, 'review_status': latest['status'] if latest else 'absent',
            'decision_focus': decision_focus(state),
            'official_action_executed': False,
            'notice': 'Literal supplied public feedback only; observed month is not an inferred review date and a grade does not prove promotion readiness'}


def advance(memory, observation, previous_observation=None):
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
    state['reviews'] = retain_reviews(state.get('reviews', []), explicit_reviews(observation, month, role_context(observation, previous_observation)))
    state.update(session_id=sid, month=month, role=role, stats=stats, feedback=feedback[-FEEDBACK_LIMIT:],
                 event=str((observation.get('current_event') or {}).get('title', ''))[:160],
                 last_net_change=delta, month_changed=month_changed, role_changed=role_changed,
                 attribution='Net change only; action causation and review confirmation are unverified')
    state['decision_focus'] = decision_focus(state)
    return state


def compact(memory):
    if not isinstance(memory, dict) or not memory.get('session_id'):
        return {}
    keys = ('session_id', 'month', 'role', 'stats', 'baseline', 'last_net_change', 'month_changed',
            'role_changed', 'event', 'feedback', 'attribution', 'decision_focus')
    result = {key: deepcopy(memory[key]) for key in keys if key in memory}
    reviews = memory.get('reviews') or []
    if reviews:
        result['latest_review'] = deepcopy(reviews[-1])
        result['review_history'] = [{key: item.get(key) for key in ('observed_month', 'grade', 'status')} for item in reviews[-REVIEW_LIMIT:]]
    while len(json.dumps(result, ensure_ascii=False)) > 2800 and result.get('feedback'):
        result['feedback'].pop(0)
    result['notice'] = 'Bounded prior public facts, not a fresh observation or hidden rule; empty feedback does not clear a warning'
    return result


def main():
    try:
        payload = json.load(sys.stdin)
        if not isinstance(payload, dict):
            raise ValueError('Input must be an object')
        if payload.get('mode') == 'review':
            print(json.dumps(review_only(payload), ensure_ascii=True, allow_nan=False))
            return 0
        if payload.get('mode', 'advance') != 'advance':
            raise ValueError('Mode must be advance or review')
        state = advance(payload.get('memory', {}), payload.get('observation'), payload.get('previous_observation'))
        print(json.dumps({'memory': state, 'summary': compact(state), 'official_action_executed': False},
                         ensure_ascii=True, allow_nan=False))
        return 0
    except (ValueError, TypeError, KeyError, AttributeError) as exc:
        print(json.dumps({'error': str(exc), 'official_action_executed': False}))
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
