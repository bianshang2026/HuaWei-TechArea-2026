# Experimental v6 checker remains tested from its archived candidate; it is not the active strategy.
import importlib.util
import json
from pathlib import Path
import shutil

import pytest

ROOT = Path(__file__).parents[1]
SOURCE = ROOT / 'strategy_candidates/fusion-v6-86ea2795/skills/review-and-correct/scripts/public_guard.py'
spec = importlib.util.spec_from_file_location('test_public_guard_module', SOURCE)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def observation(m=36, output=26, health=8, level='L4', events='干得还不错', session='s'):
    return {'current_state': {'session_id': session, 'time': {'current_month': m},
                              'status': {'level': level, 'health': health, 'dignity': 10,
                                         'output': output, 'skill': 70, 'network': 36}},
            'current_event': {'title': 'Quarterly action'}, 'events': events,
            'choices': [{'choice': 1, 'action': 'High-intensity work'},
                        {'choice': 2, 'action': 'Apply for a key project'}]}


def result(name, raw, cid):
    return {'kind': 'tool_result', 'payload': {'tool_name': name, 'tool_call_id': cid,
                                             'raw_output': {'result': json.dumps(raw)}}}


def call(choice=1, cid='a', name='mcp_engine_take_action'):
    return {'kind': 'tool_call', 'payload': {'tool_call': {'name': name, 'tool_call_id': cid,
                        'arguments': {'session_id': 's', 'choice': choice}}}}


def test_two_zero_gains_are_specific_to_level_action_and_current_target_value():
    guard = module.PublicGuard()
    a = observation()
    guard.observe(a)
    guard.transition(a, a, 1, True)
    assert not guard.check_choice(a, 1)
    guard.transition(a, a, 1, True)
    assert guard.check_choice(a, 1)[0]['code'] == 'repeat_stalled_target'
    assert not guard.check_choice(observation(output=24), 1)  # Maintenance after loss.
    assert not guard.check_choice(observation(level='L5'), 1)
    assert not guard.check_choice(a, 2)  # No untested cross-action prohibition.


def test_lower_value_maintenance_is_allowed_without_erasing_evidence_at_old_value():
    guard = module.PublicGuard()
    a = observation()
    guard.observe(a)
    guard.transition(a, a, 1, True)
    guard.observe(observation(output=25))
    assert not guard.check_choice(guard.previous, 1)
    guard.observe(a)
    guard.transition(a, a, 1, True)
    assert guard.check_choice(a, 1)[0]['code'] == 'repeat_stalled_target'


@pytest.mark.parametrize('change', ['month', 'level', 'event', 'failed'])
def test_confounded_and_failed_actions_do_not_create_plateau(change):
    guard = module.PublicGuard()
    a, b = observation(), observation()
    if change == 'month':
        b['current_state']['time']['current_month'] = 37
    if change == 'level':
        b['current_state']['status']['level'] = 'L5'
    if change == 'event':
        b['current_event']['title'] = 'Next story'
    for _ in range(3):
        guard.transition(a, b, 1, change != 'failed')
    assert not guard.zeros


def test_partial_project_benefits_are_preserved_in_evidence():
    guard = module.PublicGuard()
    a, b = observation(), observation()
    b['current_state']['status']['skill'] = 71
    guard.transition(a, b, 2, True)
    guard.transition(a, b, 2, True)
    warning = next(w for w in guard.warnings if w['target'] == 'output')
    assert warning['other_gains'] == {'skill': 1}


def test_high_intensity_policy_uses_risk_and_buffer_not_official_threshold_claims():
    guard = module.PublicGuard()
    a = observation(health=6, events='有点风险')
    guard.observe(a)
    codes = {x['code'] for x in guard.check_choice(a, 1)}
    assert codes == {'high_intensity_risk_not_calm', 'high_intensity_low_or_unknown_buffer'}
    guard.observe(observation(events='HR unreadable'))
    assert guard.risk == 'unknown'
    assert guard.check_choice(guard.previous, 1)


def test_calendar_respects_settled_review_and_no_window_after_48():
    guard = module.PublicGuard()
    for m, events, expected in [(35, '', 36), (36, '', 36),
                                (36, '[Half-year talk]', 42), (39, '', 42),
                                (45, '', 48), (48, '[Half-year talk]', None)]:
        guard.observe(observation(m=m, events=events))
        assert guard.report()['next_review'] == expected


def test_duplicate_events_and_rejected_calls_do_not_count_as_zero_gains():
    guard = module.PublicGuard()
    a = observation()
    rows = [result('mcp_engine_observe', a, 'o1'), call(),
            result('mcp_engine_take_action', {'success': False}, 'a'),
            result('mcp_engine_observe', a, 'o2')]
    for row in rows + rows:
        guard.feed(row)
    assert not guard.zeros
    assert guard.revision == 2


def test_multiple_actions_without_observe_are_not_individually_attributed():
    guard = module.PublicGuard()
    guard.feed(result('mcp_engine_observe', observation(), 'o'))
    for cid in ('a', 'b'):
        guard.feed(call(cid=cid))
        guard.feed(result('mcp_engine_take_action', {'success': True}, cid))
    guard.feed(result('mcp_engine_observe', observation(), 'after'))
    assert not guard.zeros


def test_non_json_file_and_unknown_tool_results_do_not_disable_guard():
    guard = module.PublicGuard()
    guard.feed(result('read_file', 'some plain text', 'file'))
    guard.feed(result('mcp-engine_take_action', 'Unknown tool', 'bad'))
    guard.feed(result('mcp_engine_observe', observation(), 'o'))
    assert guard.revision == 1
    assert guard.unparseable_rows == 1


def test_session_mismatch_is_rejected_and_tool_alias_is_reported():
    guard = module.PublicGuard()
    guard.feed(result('mcp_engine_observe', observation(), 'o'))
    guard.feed(call(name='mcp-engine_take_action'))
    assert guard.warnings[0]['code'] == 'tool_name_mismatch'
    with pytest.raises(ValueError, match='mix public sessions'):
        guard.observe(observation(session='different'))
    assert guard.check_choice(observation(), True)[0]['code'] == 'unoffered_choice'


def setup_live(tmp_path):
    target = tmp_path / 'strategy_snapshot/skills/review-and-correct/scripts/public_guard.py'
    target.parent.mkdir(parents=True)
    shutil.copy2(SOURCE, target)


def test_live_adapter_reads_snapshot_replays_resume_and_writes_real_feedback(tmp_path):
    from career_sim_runner.live_guard import LiveGuard
    setup_live(tmp_path)
    rows = [result('mcp_engine_observe', observation(events='有点风险'), 'o1'), call(),
            result('mcp_engine_take_action', {'success': True}, 'a'),
            result('mcp_engine_observe', observation(events='有点风险'), 'o2')]
    (tmp_path / 'events-old.jsonl').write_text('\n'.join(json.dumps(r) for r in rows), encoding='utf-8')
    live = LiveGuard(tmp_path)
    assert 'guard_feedback.json' in live.prompt
    assert live.guard.zeros[('L4', 'High-intensity work', 'output')]['count'] == 1
    live.feed(call(cid='b'))
    live.feed(result('mcp_engine_take_action', {'success': True}, 'b'))
    live.feed(result('mcp_engine_observe', observation(events='有点风险'), 'o3'))
    feedback = json.loads((tmp_path / 'guard_feedback.json').read_text(encoding='utf-8'))
    assert feedback['revision'] == 3
    assert any(w['code'] == 'repeated_zero_target' for w in feedback['recent_warnings'])
    assert any(c['code'] == 'repeat_stalled_target' for c in feedback['candidate_checks'][0]['checks'])


def test_feedback_io_failure_is_isolated_from_gameplay(tmp_path, monkeypatch):
    from career_sim_runner import live_guard
    setup_live(tmp_path)
    live = live_guard.LiveGuard(tmp_path)
    def fail(*args, **kwargs):
        raise PermissionError('blocked')
    monkeypatch.setattr(live_guard, 'atomic_json', fail)
    live.feed(result('mcp_engine_observe', observation(), 'o'))
    assert live.failed is True  # No exception escapes the callback.
    assert live.prompt == ''


def test_legacy_snapshot_does_not_enable_or_inject_new_strategy(tmp_path):
    from career_sim_runner.live_guard import LiveGuard
    live = LiveGuard(tmp_path)
    assert not live.prompt
    live.feed(result('mcp_engine_observe', observation(), 'o'))
    assert not (tmp_path / 'guard_feedback.json').exists()


def test_portable_request_cli_produces_feedback_without_local_runner(tmp_path, monkeypatch, capsys):
    a = observation()
    request = {'observation': a, 'history': [{'before': a, 'after': a, 'choice': 1, 'success': True}] * 2,
               'proposed_choice': 1}
    path = tmp_path / 'request.json'
    path.write_text(json.dumps(request), encoding='utf-8')
    monkeypatch.setattr('sys.argv', ['public_guard.py', '--request', str(path)])
    module.main()
    output = json.loads(capsys.readouterr().out)
    assert output['next_review'] == 36
    assert output['proposal_checks'][0]['code'] == 'repeat_stalled_target'


def risk_main_observation(events='积攒了不少风险'):
    a = observation(events=events)
    a['choices'] = [{'choice': 1, 'action': 'Apply for a key project'},
                    {'choice': 2, 'action': 'Lay low and reduce risk'}]
    return a


def test_high_risk_main_action_requires_offered_mitigation_even_after_defuse():
    guard = module.PublicGuard()
    a = risk_main_observation()
    guard.observe(a)
    guard.mitigations.add((36, 'Defuse legacy risk'))
    assert guard.check_choice(a, 1)[0]['code'] == 'severe_risk_mitigation_pending'
    assert not guard.check_choice(a, 2)


def test_calm_hr_after_blowup_does_not_erase_incident_or_authorize_high_intensity():
    guard = module.PublicGuard()
    guard.observe(observation(events='Old landmines detonate together — half a year of work goes up in smoke!'))
    guard.observe(risk_main_observation(events='干得还不错'))
    assert guard.risk == 'calm'
    assert guard.report()['incident_response_pending'] is True
    assert guard.check_choice(guard.previous, 1)[0]['code'] == 'severe_risk_mitigation_pending'
    codes = {c['code'] for c in guard.check_choice(observation(), 1)}
    assert 'high_intensity_prior_blowup' in codes


def test_accepted_mitigation_pair_records_response_but_does_not_erase_blowup():
    guard = module.PublicGuard()
    a = observation(events='Old landmines detonate together')
    a['choices'] = [{'choice': 1, 'action': 'Defuse legacy risk'}, {'choice': 2, 'action': 'Lay low and reduce risk'}]
    guard.feed(result('mcp_engine_observe', a, 'o'))
    for choice in (1, 2):
        guard.feed(call(choice=choice, cid=str(choice)))
        guard.feed(result('mcp_engine_take_action', {'success': True}, str(choice)))
    assert guard.report()['incident_response_pending'] is False
    assert len(guard.incidents) == 1


def test_unoffered_or_unaffordable_defuse_is_not_recommended_over_urgent_recovery():
    guard = module.PublicGuard()
    a = observation(health=2, events='自求多福')
    a['current_state']['status']['energy'] = 1
    a['choices'] = [{'choice': 1, 'action': 'Health recovery'},
                    {'choice': 2, 'action': 'Defuse legacy risk', 'energy_cost': 2}]
    guard.observe(a)
    assert not guard.check_choice(a, 1)


@pytest.mark.asyncio
@pytest.mark.parametrize('broken_checker', [False, True])
async def test_real_stream_callback_updates_feedback_without_changing_ending(tmp_path, monkeypatch, broken_checker):
    from career_sim_runner import ws_client
    setup_live(tmp_path)
    if broken_checker:
        (tmp_path / 'strategy_snapshot/skills/review-and-correct/scripts/public_guard.py').write_text('raise RuntimeError("broken diagnostic")')
    ending = {'completed': True, 'quantitative_score': 63.57}
    final_obs = observation(m=49)
    final_obs['ending_score'] = ending
    final_obs['choices'] = []
    rows = [result('mcp_career-emulator-engine_observe', observation(), 'o1'),
            call(name='mcp_career-emulator-engine_take_action'),
            result('mcp_career-emulator-engine_take_action', {'success': True}, 'a'),
            result('mcp_career-emulator-engine_observe', final_obs, 'o2')]
    frames = [json.dumps({'body': dict(row['payload'], event_type='chat.'+row['kind'])}) for row in rows]
    frames.append(json.dumps({'is_final': True, 'response_kind': 'e2a.complete'}))
    sent = []
    class Socket:
        async def __aenter__(self):
            return self
        async def __aexit__(self, *args):
            pass
        async def send(self, payload):
            sent.append(json.loads(payload))
        async def recv(self):
            return frames.pop(0)
    monkeypatch.setattr(ws_client.websockets, 'connect', lambda *a, **k: Socket())
    driven = await ws_client.drive('ws://fake', 'Play', 'drive', 'agent', 10, tmp_path)
    assert driven.exit_code == 0
    assert driven.session_id == 's'
    assert driven.termination_reason is None
    if broken_checker:
        assert sent[0]['params']['content'] == 'Play'
        assert json.loads((tmp_path/'guard_status.json').read_text())['status'] == 'failed'
    else:
        feedback = json.loads((tmp_path/'guard_feedback.json').read_text())
        assert feedback['month'] == 49 and feedback['next_review'] is None
        assert 'guard_feedback.json' in sent[0]['params']['content']
    rows_saved = [json.loads(line) for line in driven.events_path.read_text(encoding='utf-8').splitlines()]
    last_observe = next(row for row in rows_saved if row.get('payload', {}).get('tool_call_id') == 'o2')
    original = json.loads(last_observe['payload']['raw_output']['result'])
    assert original['ending_score'] == ending
