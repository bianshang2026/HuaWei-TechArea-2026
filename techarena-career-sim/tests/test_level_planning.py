# Experimental v6 checker remains tested from its archived candidate; it is not the active strategy.
import importlib.util
from pathlib import Path

SOURCE = Path(__file__).parents[1] / 'strategy_candidates/fusion-v6-86ea2795/skills/review-and-correct/scripts/public_guard.py'
spec = importlib.util.spec_from_file_location('level_planning_guard', SOURCE)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def obs(m=24, level='L4', skill=60, network=30, output=26, events=''):
    return {'current_state': {'session_id': 's', 'time': {'current_month': m},
                             'status': {'level': level, 'skill': skill, 'network': network, 'output': output,
                                        'health': 9, 'dignity': 10}},
            'current_event': {'title': 'Story'}, 'events': events, 'choices': []}


def test_level_change_resets_comparison_anchor_and_old_plateau_but_preserves_incident():
    guard = module.PublicGuard()
    guard.observe(obs(events='Old landmines detonate together'))
    guard.zeros[('L4', 'High-intensity work', 'output')] = {'value': 26, 'count': 2}
    guard.observe(obs(m=30, level='L5', network=25, events='[Half-year talk] Promotion notice:'))
    context = guard.report()['development_context']
    assert context['last_observed_level_change'] == {'month': 30, 'from': 'L4', 'to': 'L5'}
    assert context['first_observed_at_level_month'] == 30
    assert context['observed_pillar_changes_at_this_level'] == {'skill': 0, 'network': 0, 'output': 0}
    assert not guard.zeros
    assert len(guard.incidents) == 1
    assert guard.report()['incident_response_pending'] is True
    assert any(w['code'] == 'level_changed_replan' for w in guard.warnings)


def test_current_level_trends_and_failed_reviews_are_not_old_level_history():
    guard = module.PublicGuard()
    guard.observe(obs(m=18, level='L3', events='[Half-year talk]'))
    guard.observe(obs(m=24, events='[Half-year talk] Promotion notice:'))
    guard.observe(obs(m=30, skill=75, network=28, output=26, events='[Half-year talk]'))
    context = guard.report()['development_context']
    assert context['missed_reviews_observed_at_this_level'] == [30]
    assert context['observed_pillar_changes_at_this_level'] == {'skill': 15, 'network': -2, 'output': 0}
    assert context['next_review'] == 36


def test_initial_midcareer_observation_does_not_invent_a_promotion_date():
    guard = module.PublicGuard()
    guard.observe(obs(m=39, level='L5'))
    context = guard.report()['development_context']
    assert context['first_observed_at_level_month'] == 39
    assert context['last_observed_level_change'] is None
    assert context['remaining_review_windows'] == 2


def test_promotion_at_final_review_does_not_plan_another_window():
    guard = module.PublicGuard()
    guard.observe(obs(m=45))
    guard.observe(obs(m=48, level='L5', events='[Half-year talk] Promotion notice:'))
    context = guard.report()['development_context']
    assert context['remaining_review_windows'] == 0
    assert context['planning_horizon'] == 'survival_and_realizable_terminal_value'


def test_unknown_level_has_no_fabricated_role_or_baseline():
    guard = module.PublicGuard()
    guard.observe(obs(level='unknown'))
    context = guard.report()['development_context']
    assert context['scope_known'] is False
    assert context['first_observed_at_level_month'] is None
    assert context['observed_pillar_changes_at_this_level'] == {}


def test_top_level_still_keeps_survival_and_terminal_horizon():
    guard = module.PublicGuard()
    guard.observe(obs(level='L10', m=42, events='[Half-year talk]'))
    context = guard.report()['development_context']
    assert context['scope_known'] is True
    assert context['planning_horizon'] == 'survival_and_realizable_terminal_value'
    assert context['next_review'] == 48
