"""Ground quarterly proposals in public evidence, without choosing a hidden optimum."""
from __future__ import annotations

from copy import deepcopy
import json
import re

CONTRACT = 'quarterly-review-1'
PILLARS = ('skill', 'network', 'output')
ATTRIBUTES = (*PILLARS, 'health', 'dignity')
PUBLIC = {key.title(): key for key in ATTRIBUTES}


def quarterly(observation):
    return 'Quarterly' in str((observation.get('current_event') or {}).get('title', ''))


def remember_review(state, observation, previous_level):
    current = observation['current_state']
    state.setdefault('window_origin', {'month': current['time']['current_month'],
                                       'status': deepcopy(current['status'])})
    text = str(observation.get('events') or '')
    match = re.search(r'Half-year performance bonus \(([SABCD])\)', text)
    if not match:
        return
    month = current['time']['current_month']
    records = state.setdefault('review_history', [])
    if any(item['month'] == month for item in records):
        return
    level = current['status'].get('level')
    records.append({'month': month, 'grade': match[1], 'level': level,
                    'promoted': level != previous_level if previous_level is not None else None,
                    'post_review_status': deepcopy(current['status']),
                    'public_feedback': text[:2000], 'feedback_truncated': len(text) > 2000})
    state['review_history'] = records[-8:]


def remember_transition(state, before, choice, after):
    a, b = before['current_state'], after['current_state']
    if a['status'].get('level') != b['status'].get('level'):
        return  # A new role invalidates marginal-gain comparisons from the old role.
    step = state.get('actions_accepted', 0) + 1
    changes = {k: b['status'][k] - a['status'][k] for k in ATTRIBUTES
               if type(a['status'].get(k)) in (int, float) and type(b['status'].get(k)) in (int, float)}
    item = {'step': step, 'month': b['time']['current_month'], 'level': b['status'].get('level'),
            'action': choice.get('action'), 'same_phase_time': a.get('time') == b.get('time'),
            'public_event': str(before.get('current_event', {}))[:2000],
            'changes': changes, 'before': {k: a['status'].get(k) for k in ATTRIBUTES}}
    state['development_results'] = (state.get('development_results', []) + [item])[-24:]


def current_results(state, observation):
    current = observation['current_state']
    return [item for item in state.get('development_results', [])
            if item['level'] == current['status'].get('level')
            and 0 <= current['time']['current_month'] - item['month'] <= 6]


def reasons_for(state, observation, choice):
    """Permitted reasons are evidence labels, never numeric weights or score forecasts."""
    status = observation['current_state']['status']
    month = observation['current_state']['time']['current_month']
    updates = choice.get('status_updates') or {}
    results = current_results(state, observation)
    reasons = {}
    for public, key in PUBLIC.items():
        if type(updates.get(public)) not in (int, float) or updates[public] <= 0:
            continue
        if key in ('health', 'dignity') and status.get(key, 0) >= 10:
            continue
        if key in PILLARS:
            # This only permits a test of an advertised benefit. It does not
            # assert that the smallest raw stat is the weakest or will grow.
            reasons['probe:' + key] = ['promotion', 'explore']
        loss = next((item for item in reversed(results)
                     if item['changes'].get(key, 0) < 0 and item['before'].get(key, 0) > status.get(key, 0)), None)
        if loss:
            reasons['repair:' + key] = ['promotion'] if key in PILLARS else ['survival']
        gain = next((item for item in reversed(results) if item['same_phase_time']
                     and item['action'] == choice.get('action') and item['changes'].get(key, 0) > 0), None)
        if gain and key in PILLARS:
            reasons['measured:' + key] = ['promotion']
        if key in ('health', 'dignity') and status.get(key, 10) <= 6:
            reasons['buffer:' + key] = ['survival']  # Policy band, not an official failure threshold.
        if key in ('health', 'dignity'):
            texts = str(observation.get('current_event', {})) + ' '.join(item.get('public_event', '') for item in results[-6:])
            pattern = r'medical|hospital|collapse|exhaust|burnout|健康.{0,8}(?:危|警)|住院|崩溃' if key == 'health' else r'humiliat|dignity.{0,12}crisis|尊严.{0,8}危'
            if re.search(pattern, texts, re.I):
                reasons['current_threat:' + key] = ['survival']
    if type(updates.get('HiddenRisk')) in (int, float) and updates['HiddenRisk'] < 0:
        if state.get('risk') in ('some', 'high', 'critical'):
            reasons['risk:' + state['risk']] = ['risk']
        else:
            reasons['uncertain_risk'] = ['explore']
    if not updates or all(value == 0 for value in updates.values()):
        reasons['opportunity_cost'] = ['promotion', 'survival', 'risk', 'explore']
    # Unknown benefits remain testable; do not infer story outcomes from absent stats.
    if any(key not in PUBLIC and key != 'HiddenRisk' and value for key, value in updates.items()):
        reasons['unmodelled_benefit'] = ['explore', 'promotion']
    final_review = any(item['month'] == 48 for item in state.get('review_history', []))
    if month >= 48 and final_review:
        reasons['final_window'] = ['terminal']
    return reasons


def promotion_window(state, observation):
    """Describe the six-month public-evidence horizon, never certify eligibility."""
    current = observation['current_state']
    month, status = current['time']['current_month'], current['status']
    reviews = state.get('review_history', [])
    confirmed = {item['month'] for item in reviews}
    target = next((m for m in range(6, 49, 6) if m > month or (m == month and m not in confirmed)), None)
    if target is None:
        return {'target_month': None, 'phase': 'after_final_review', 'promotion_guaranteed': False,
                'limits': 'No remaining public six-month window; final review confirmation is evidence, not a forecast.'}
    previous = next((item for item in reversed(reviews) if item['month'] < target), None)
    origin = state.get('window_origin')
    if previous:
        baseline = {'month': previous['month'], 'status': previous['post_review_status'],
                    'source': 'public_review_observation'}
    elif origin:
        baseline = {**origin, 'source': 'first_observed_state'}
    else:
        baseline = None
    tracked = ('skill', 'network', 'output', 'health', 'dignity', 'wealth')
    changes = {key: status[key] - baseline['status'][key] for key in tracked
               if baseline and type(status.get(key)) in (int, float)
               and type(baseline['status'].get(key)) in (int, float)}
    remaining = target - month
    phase = 'build'
    if remaining == 0:
        phase = 'review_confirmation_needed'
    elif remaining <= 1:
        phase = 'protect_and_repair'
    elif remaining <= 3:
        phase = 'mid_window_check'
    alerts = []
    # Conservative planning flags, not official failure thresholds or safe bands.
    for key, bound in (('health', 3), ('dignity', 3), ('wealth', 0), ('network', 0)):
        if type(status.get(key)) in (int, float) and status[key] <= bound:
            alerts.append({'stat': key, 'value': status[key], 'kind': 'conservative_attention_flag'})
    latest = reviews[-1] if reviews else None
    missed = [r['month'] for r in reviews if r['level'] == status.get('level') and r['promoted'] is False]
    return {'target_month': target, 'months_until_review': remaining,
            'previous_window_boundary': max(0, target - 6), 'phase': phase,
            'baseline': baseline, 'net_changes_since_baseline': changes,
            'baseline_covers_full_window': bool(baseline and baseline['month'] <= max(1, target - 6)),
            'same_role_as_baseline': baseline['status'].get('level') == status.get('level') if baseline else None,
            'net_changes_are_action_effects': False,
            'missed_windows_at_current_level': missed,
            'reconsider_failed_hypothesis': bool(latest and latest['promoted'] is False
                                                and latest['level'] == status.get('level')),
            'survival_attention': alerts, 'promotion_guaranteed': False,
            'limits': 'Stage labels guide attention, not a fixed action schedule. Growth is not eligibility; '
                      'raw pillar magnitudes cannot be ranked. Baseline deltas include stories and settlement. '
                      'Survival flags are conservative policy, not published elimination thresholds. '
                      'An unconfirmed review must not be assumed already passed.'}


def context(state, observation):
    current = observation['current_state']
    status = current['status']
    reviews = state.get('review_history', [])
    current_reviews = [r for r in reviews if r['level'] == status.get('level') and r['promoted'] is False]
    window = promotion_window(state, observation)
    next_review = window['target_month']
    results = current_results(state, observation)
    losses = []
    for key in ATTRIBUTES:
        item = next((item for item in reversed(results) if item['changes'].get(key, 0) < 0
                     and item['before'].get(key, 0) > status.get(key, 0)), None)
        if item:
            losses.append({'stat': key, 'from': item['before'][key], 'now': status.get(key),
                           'month': item['month'], 'source_step': item['step'],
                           'confounded': not item['same_phase_time']})
    data = {'source': 'public_observations_only', 'next_review': next_review, 'promotion_window': window,
            'last_review': reviews[-1] if reviews else None,
            'missed_reviews_at_current_level': [r['month'] for r in current_reviews],
            'unrepaired_recent_losses': losses,
            'last_quarterly_review': state.get('last_decision_review'),
            'limits': 'No known promotion formula. Raw Skill/Network/Output magnitudes are incomparable. '
                      'Cross-month deltas include settlement. A permitted reason is not proof of an optimal action.'}
    if quarterly(observation):
        energy = status.get('energy', 0)
        choices = [c for c in observation['choices'] if c.get('energy_cost', 0) <= energy]
        data['contract'] = CONTRACT
        data['notes_schema'] = {'goal': 'promotion|survival|risk|explore|terminal',
                                'reason': 'one offered reason id for the chosen action',
                                'alternative': 'another affordable integer choice, or null if none',
                                'why': 'short comparison of expected benefit, cost and uncertainty'}
        data['action_reasons'] = {str(c['choice']): reasons_for(state, observation, c) for c in choices}
    return data


def assess(state, observation, arguments):
    if not quarterly(observation):
        return None
    try:
        review = json.loads(arguments.get('notes', ''))
    except (ValueError, TypeError):
        review = None
    if not isinstance(review, dict) or set(review) != {'goal', 'reason', 'alternative', 'why'}:
        return ('decision_review_required', '季度动作的notes须为JSON：goal、reason、alternative、why；复制本次decision_support中的可用依据。', False)
    if any(not isinstance(review[key], str) for key in ('goal', 'reason', 'why')) or not review['why'].strip():
        return 'decision_review_invalid', '目标、依据和比较说明必须为非空文本。', False
    choice = next(c for c in observation['choices'] if c['choice'] == arguments['choice'])
    reasons = reasons_for(state, observation, choice)
    if review['goal'] == 'terminal' and 'final_window' not in reasons:
        return 'premature_terminal_goal', '最终评审尚未结束，不能把当前动作按终局补分处理；重新比较下一评审与长期收益。', False
    goals = reasons.get(review['reason'])
    if not goals or review['goal'] not in goals:
        return 'unsupported_decision_reason', '依据不符合当前公开证据或目标；使用该choice在decision_support.action_reasons中列出的依据，不能仅按数值大小认定短板。', False
    energy = observation['current_state']['status'].get('energy', 0)
    alternatives = {c['choice'] for c in observation['choices']
                    if c['choice'] != arguments['choice'] and c.get('energy_cost', 0) <= energy}
    alternative = review['alternative']
    if alternatives and (type(alternative) is not int or alternative not in alternatives):
        return 'decision_alternative_invalid', '必须比较另一个当前可行且Energy足够的整数choice。', False
    if not alternatives and alternative is not None:
        return 'decision_alternative_invalid', '当前没有其他可行选项，alternative应为null。', False
    return None


def accepted_review(state, observation, arguments, after):
    if not quarterly(observation):
        return
    review = json.loads(arguments['notes'])
    a, b = observation['current_state'], after['current_state']
    state['last_decision_review'] = {**review, 'month': a['time']['current_month'], 'level': a['status'].get('level'),
        'choice': arguments['choice'], 'observed_changes': {k: b['status'][k] - a['status'][k] for k in ATTRIBUTES
        if type(a['status'].get(k)) in (int, float) and type(b['status'].get(k)) in (int, float)},
        'confounded': a.get('time') != b.get('time') or a['status'].get('level') != b['status'].get('level')}
