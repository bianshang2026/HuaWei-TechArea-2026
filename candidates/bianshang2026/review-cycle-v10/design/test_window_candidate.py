"""Candidate-only public-horizon checks. No model or simulator calls."""
from copy import deepcopy
from pathlib import Path
import runpy

import pytest

ROOT = Path(r'D:\比赛\techarena-career-sim')
CANDIDATE = ROOT / 'strategy_candidates/review-cycle-v10'
core = runpy.run_path(str(CANDIDATE / 'skills/decision/scripts/decision_core.py'))


def observation(month=1, level='L1'):
    return {'current_state': {'session_id': 'fixture', 'time': {'current_month': month},
            'status': {'level': level, 'skill': 1, 'network': 2, 'output': 1,
                       'health': 8, 'dignity': 8, 'wealth': .3, 'energy': 0}},
            'current_event': {'title': 'A public story'}, 'choices': [], 'events': ''}


def remember(state, obs, previous=None):
    core['remember_review'](state, obs, previous)
    return core['context'](state, obs)['promotion_window']


@pytest.mark.parametrize('month,target,phase', [(1, 6, 'build'), (3, 6, 'mid_window_check'),
                                              (5, 6, 'protect_and_repair'),
                                              (6, 6, 'review_confirmation_needed'),
                                              (47, 48, 'protect_and_repair')])
def test_attention_stage_tracks_actual_upcoming_window(month, target, phase):
    obs = observation(month)
    plan = remember({}, obs)
    assert plan['target_month'] == target and plan['phase'] == phase
    assert plan['promotion_guaranteed'] is False


def test_confirmed_review_moves_horizon_and_is_idempotent():
    obs = observation(6)
    obs['events'] = 'Half-year performance bonus (C): -0.3. Show clearer outcomes.'
    state = {}
    plan = remember(state, obs, 'L1')
    remember(state, obs, 'L1')
    assert len(state['review_history']) == 1 and plan['target_month'] == 12
    assert plan['reconsider_failed_hypothesis'] and plan['missed_windows_at_current_level'] == [6]
    assert 'Show clearer outcomes.' in state['review_history'][0]['public_feedback']


def test_net_changes_preserve_wealth_without_comparing_pillar_units():
    state, first = {}, observation()
    remember(state, first)
    later = observation(4)
    later['current_state']['status'].update(skill=7, network=3, output=3, wealth=-.2)
    plan = remember(state, later)
    assert plan['net_changes_since_baseline']['skill'] == 6
    assert plan['net_changes_since_baseline']['wealth'] == pytest.approx(-.5)
    assert plan['survival_attention'] == [{'stat': 'wealth', 'value': -.2, 'kind': 'conservative_attention_flag'}]
    assert plan['net_changes_are_action_effects'] is False and 'weakest_pillar' not in plan


def test_mid_window_start_does_not_claim_complete_history():
    plan = remember({}, observation(26, 'L3'))
    assert plan['target_month'] == 30 and plan['baseline_covers_full_window'] is False


def test_promotion_uses_post_review_baseline_and_clears_missed_role_hypothesis():
    state = {}
    obs = observation(6)
    obs['events'] = 'Half-year performance bonus (C): -0.3'
    remember(state, obs, 'L1')
    promoted = observation(12, 'L2')
    promoted['events'] = 'Half-year performance bonus (A): +0.6'
    plan = remember(state, promoted, 'L1')
    assert plan['target_month'] == 18 and plan['baseline']['status']['level'] == 'L2'
    assert not plan['reconsider_failed_hypothesis'] and plan['missed_windows_at_current_level'] == []


def test_final_horizon_needs_observed_final_review():
    state, obs = {}, observation(48)
    assert remember(state, obs)['target_month'] == 48
    obs['events'] = 'Half-year performance bonus (A): +1'
    assert remember(state, obs, 'L1')['target_month'] is None


def test_repeated_misses_and_story_losses_are_visible_without_inventing_eligibility():
    state = {}
    for month in (18, 24):
        obs = observation(month, 'L3')
        obs['events'] = 'Half-year performance bonus (B): +0.25'
        remember(state, obs, 'L3')
    after = deepcopy(obs)
    after['events'] = ''
    after['current_state']['time']['current_month'] = 29
    after['current_state']['status']['output'] = 0
    plan = remember(state, after)
    assert plan['missed_windows_at_current_level'] == [18, 24]
    assert plan['net_changes_since_baseline']['output'] == -1
    assert plan['phase'] == 'protect_and_repair' and not plan['promotion_guaranteed']
