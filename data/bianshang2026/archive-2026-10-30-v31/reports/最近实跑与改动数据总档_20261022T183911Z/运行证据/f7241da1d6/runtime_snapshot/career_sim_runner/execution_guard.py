"""Deterministic checks on public observations; no simulator internals or model calls."""
from __future__ import annotations

import hashlib
import json
import re
from copy import deepcopy

from career_sim_runner.constants import CAREER_EMULATOR_MAX_NOTE_LENGTH

VERSION = 'execution-guard-1'
OUTPUT_PRIORS = {'L1': 3, 'L2': 6, 'L3': 16, 'L4': 26, 'L5': 38}
VISIBLE = {'Health': 'health', 'Dignity': 'dignity', 'Skill': 'skill', 'Network': 'network', 'Output': 'output'}


def fingerprint(observation):
    state = observation.get('current_state', {})
    # Feedback text can be transient; action identity uses actual phase, offers and state.
    value = {k: observation.get(k) for k in ('current_event', 'choices')}
    value['state'] = {k: state.get(k) for k in ('session_id', 'time', 'status', 'simulation_flags')}
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def new_state(sid):
    return {'version': VERSION, 'session_id': sid, 'level': None, 'zero_gains': {},
            'last_exposed': None, 'rejections': 0, 'risk': 'unknown', 'last_review': None,
            'inflight': None, 'halted': False, 'actions_accepted': 0}


def gain_context(observation):
    current = observation['current_state']
    return {'time': current.get('time'), 'status': {
        k: v for k, v in current['status'].items() if k != 'energy'}}


def remember_observation(state, observation, *, exposed=False):
    from career_sim_runner.decision_review import remember_review
    current = observation.get('current_state', {})
    if current.get('session_id') != state['session_id']:
        raise ValueError('Public session mismatch')
    if not isinstance(observation.get('choices'), list) or not isinstance(current.get('status'), dict):
        raise ValueError('Incomplete public observation')
    level = current['status'].get('level')
    previous_level = state['level']
    if state['level'] != level:
        state['zero_gains'] = {}
        state['development_results'] = []
        state['level'] = level
    remember_review(state, observation, previous_level)
    text = str(observation.get('events') or '')
    if any(t in text for t in ('自求多福', '雷全要炸')):
        state['risk'] = 'critical'
    elif '积攒了不少风险' in text:
        state['risk'] = 'high'
    elif '有点风险' in text:
        state['risk'] = 'some'
    elif '干得还不错' in text:
        state['risk'] = 'calm'
    review = re.search(r'Half-year performance bonus \(([SABCD])\)', text)
    if review:
        state['last_review'] = {'month': current.get('time', {}).get('current_month'), 'grade': review[1]}
    if exposed:
        state['last_exposed'] = fingerprint(observation)


def learn_transition(state, before, choice, after):
    from career_sim_runner.decision_review import remember_transition
    remember_transition(state, before, choice, after)
    a, b = before['current_state'], after['current_state']
    if a['status'].get('level') != b['status'].get('level') or a.get('time') != b.get('time'):
        return  # Cross-month/role net changes are not single-action effects.
    updates = choice.get('status_updates') or {}
    action = choice.get('action', '')
    for public, key in VISIBLE.items():
        if not isinstance(updates.get(public), (int, float)) or updates[public] <= 0:
            continue
        old, new = a['status'].get(key), b['status'].get(key)
        if not isinstance(old, (int, float)) or not isinstance(new, (int, float)):
            continue
        item = state['zero_gains'].setdefault(action, {})
        if new == old:
            item[key] = {'at': old, 'count': item.get(key, {}).get('count', 0) + 1,
                         'context': gain_context(before)}
        elif new > old:
            item.pop(key, None)  # Contradictory current evidence overrides a prior.


def decide(state, observation, arguments):
    if state.get('halted'):
        return 'guard_halted', '校验已停止此会话；请检查记录，不能继续重试。', True
    if state.get('inflight'):
        return 'ambiguous_action', '上一个动作结果不明确；先观察并核实，禁止直接重试。', True
    if observation.get('ending_score') is not None:
        return 'game_ended', '官方已给出终局，停止动作。', False
    if arguments.get('session_id') != state['session_id']:
        return 'session_mismatch', '动作与当前模拟器会话不一致。', False
    if state.get('last_exposed') != fingerprint(observation):
        return 'observation_required', '先调用 observe 获取当前阶段与选项；禁止按旧状态执行。', False
    value = arguments.get('choice')
    if type(value) is not int:
        return 'choice_type', 'choice 必须是当前选项中的整数。', False
    choice = next((c for c in observation['choices'] if c.get('choice') == value), None)
    if choice is None:
        return 'choice_unavailable', '该 choice 不在当前可用选项中，请重新观察。', False
    notes = arguments.get('notes', '')
    if not isinstance(notes, str) or len(notes) > CAREER_EMULATOR_MAX_NOTE_LENGTH:
        return 'notes_length', f'动作说明必须是字符串且不超过{CAREER_EMULATOR_MAX_NOTE_LENGTH}字符。', False
    status = observation['current_state']['status']
    cost = choice.get('energy_cost', 0)
    if cost > status.get('energy', 0):
        return 'energy_exceeded', '当前Energy不足，禁止发送超预算动作。', False
    title = str((observation.get('current_event') or {}).get('title', ''))
    if 'Quarterly' not in title:
        return None  # Do not invent correct answers to open-ended stories.
    action = choice.get('action')
    updates = choice.get('status_updates') or {}
    if action == 'High-intensity work':
        if state['risk'] in ('high', 'critical'):
            return 'severe_risk_intensity', '已有严重风险反馈；禁止额外高强度加风险，请比较当前风险响应。', False
        output = status.get('output')
        corroborated = any(v.get('output', {}).get('at') == output for v in state['zero_gains'].values())
        if output == OUTPUT_PRIORS.get(status.get('level')) and corroborated:
            return 'corroborated_output_plateau', '当前角色/产出已有本局零增长证据，并与历史平台一致；禁止用高强度继续碰平台。', False
    # Unknown hidden-risk mitigation remains potentially useful; never reject on absent visible gain.
    if any(k not in VISIBLE and isinstance(v, (int, float)) and v != 0 and
           (k != 'HiddenRisk' or v < 0) for k, v in updates.items()):
        return None
    benefits = [(key, value) for public, key in VISIBLE.items()
                if isinstance((value := updates.get(public)), (int, float)) and value > 0]
    if benefits:
        known = state['zero_gains'].get(action, {})
        no_growth = all((key in ('health', 'dignity') and status.get(key, 0) >= 10) or
                        (known.get(key, {}).get('at') == status.get(key) and
                         known.get(key, {}).get('context') == gain_context(observation)) for key, _ in benefits)
        if no_growth:
            return 'no_remaining_visible_gain', '该动作全部明示正收益已满或在本局同条件下不增长；请比较其他有收益的选择。', False
    return None


def advice(state, observation):
    result = []
    review = state.get('last_review') or {}
    if review.get('grade') == 'D':
        result.append('上一评审为D：健康或尊严补满不能证明工作表现改善；核对交付、协作、风险和具体反馈。')
    if state.get('risk') in ('high', 'critical'):
        result.append('最近公开反馈有严重风险，平静措辞或高健康不等于风险解除。')
    if state['zero_gains']:
        result.append('已保存本局零增量证据；修复损失与突破平台不同，升职后重新验证。')
    return result


def reject(state, code, reason, *, terminal=False, max_rejections=3):
    state['rejections'] += 1
    terminal = terminal or state['rejections'] >= max_rejections
    state['halted'] = terminal
    return {'success': False, 'error': 'EXECUTION_GUARD: ' + reason,
            'execution_guard': {'version': VERSION, 'blocked': True, 'code': code, 'reason': reason,
                                'session_id': state['session_id'], 'rejections': state['rejections'],
                                'terminal': terminal, 'official_action_executed': False}}


def copy_observation(observation, state):
    result = deepcopy(observation)
    result['execution_guard'] = {'version': VERSION, 'blocked': False, 'advice': advice(state, observation),
                                'rejections': state['rejections'], 'local_only': True}
    if state.get('decision_review_required'):
        from career_sim_runner.decision_review import context
        result['execution_guard']['decision_contract'] = 'quarterly-review-1'
        result['decision_support'] = context(state, observation)
    return result
