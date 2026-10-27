"""Exercise real MCP forwarding boundaries without an LLM or paid API."""
from copy import deepcopy
from contextlib import asynccontextmanager

from fastmcp import Client, FastMCP
import pytest

from career_sim_runner.execution_guard import decide, learn_transition, new_state, remember_observation
from career_sim_runner.guarded_mcp import GuardMiddleware


def observation(sid='s', output=3, dignity=10):
    return {'current_state': {'session_id': sid, 'time': {'current_month': 15},
            'status': {'level': 'L1', 'output': output, 'network': 3, 'skill': 9,
                       'health': 8, 'dignity': dignity, 'energy': 3}},
            'events': '', 'current_event': {'title': 'Quarterly energy action allocation'},
            'choices': [
                {'choice': 1, 'action': 'Prepare report materials', 'energy_cost': 1,
                 'status_updates': {'Output': 1, 'Dignity': 1}},
                {'choice': 2, 'action': 'High-intensity work', 'energy_cost': 2,
                 'status_updates': {'Output': 2, 'Health': -1, 'Dignity': -1, 'HiddenRisk': 1}},
                {'choice': 3, 'action': 'Defuse legacy risk', 'energy_cost': 2,
                 'status_updates': {'HiddenRisk': -1}},
                {'choice': 4, 'action': 'Health recovery', 'energy_cost': 1,
                 'status_updates': {'Health': 2}},
                {'choice': 5, 'action': 'Skill learning', 'energy_cost': 2,
                 'status_updates': {'Skill': 1, 'Health': -1}},
            ]}


@asynccontextmanager
async def boundary(tmp_path, *, mutate_then_raise=False, consumptive=False, feedback_after_action=None, require_review=False):
    official = FastMCP('official-fixture')
    world = {'s': observation(), 'other': observation('other')}
    calls = []

    @official.tool
    def observe(session_id: str) -> dict:
        result = deepcopy(world[session_id])
        if consumptive:
            world[session_id]['events'] = ''
        return result

    @official.tool
    def take_action(session_id: str, choice: int, notes: str = '') -> dict:
        calls.append((session_id, choice))
        state = world[session_id]['current_state']['status']
        offer = next(c for c in world[session_id]['choices'] if c['choice'] == choice)
        state['energy'] -= offer['energy_cost']
        if choice == 1:
            state['output'] = min(3, state['output'] + 1)
            state['dignity'] = min(10, state['dignity'] + 1)
        if choice == 5:
            state['skill'] += 1
        if feedback_after_action:
            world[session_id]['events'] = feedback_after_action
        if mutate_then_raise:
            raise RuntimeError('fixture mutated but response lost')
        return {'success': True, 'official_marker': 'unchanged'}

    async with Client(official) as upstream:
        proxy = FastMCP.as_proxy(upstream)
        guard = GuardMiddleware(upstream, tmp_path, require_review=require_review)
        proxy.add_middleware(guard)
        async with Client(proxy) as client:
            yield client, world, calls, guard


@pytest.mark.asyncio
async def test_requires_observe_before_any_mutation(tmp_path):
    async with boundary(tmp_path) as (client, world, calls, guard):
        result = (await client.call_tool('take_action', {'session_id': 's', 'choice': 1})).data
        assert result['execution_guard']['code'] == 'observation_required'
        assert calls == [] and world['s']['current_state']['status']['energy'] == 3


@pytest.mark.asyncio
async def test_blocked_action_never_reaches_official_and_productive_reselection_works(tmp_path):
    async with boundary(tmp_path) as (client, world, calls, guard):
        await client.call_tool('observe', {'session_id': 's'})
        actual = (await client.call_tool('take_action', {'session_id': 's', 'choice': 1})).data
        assert actual == {'success': True, 'official_marker': 'unchanged'}
        await client.call_tool('observe', {'session_id': 's'})
        result = (await client.call_tool('take_action', {'session_id': 's', 'choice': 2})).data
        assert result['execution_guard']['code'] == 'corroborated_output_plateau'
        assert calls == [('s', 1)]  # Costly bad action physically did not execute.
        result = (await client.call_tool('take_action', {'session_id': 's', 'choice': 5})).data
        assert result['success'] and calls[-1] == ('s', 5)
        import json
        audit = [row for line in guard.state_path('s').with_suffix('.jsonl').read_text(encoding='utf-8').splitlines()
                 if (row := json.loads(line))['event'] != 'observation_delivered']
        assert audit[0]['event'] == 'dispatch' and audit[0]['public_observation']['current_state']['status']['energy'] == 3
        assert audit[1]['event'] == 'result' and audit[1]['public_observation']['current_state']['status']['energy'] == 2
        assert audit[2]['event'] == 'blocked' and audit[2]['public_observation']['current_state']['status']['output'] == 3


@pytest.mark.asyncio
async def test_consumptive_feedback_is_delivered_once_and_sessions_stay_separate(tmp_path):
    async with boundary(tmp_path, consumptive=True) as (client, world, calls, guard):
        text = 'Monthly base salary: +0.5 (L3)\n\n经理要求提前准备材料。'
        world['s']['events'] = text
        first = (await client.call_tool('observe', {'session_id':'s'})).data
        assert first['events'] == text
        assert (await client.call_tool('observe', {'session_id':'s'})).data['events'] == ''
        assert (await client.call_tool('observe', {'session_id':'other'})).data['events'] == ''
        world['s']['events'] = text  # Equal text can describe a distinct later official event.
        assert (await client.call_tool('observe', {'session_id':'s'})).data['events'] == text


@pytest.mark.asyncio
async def test_internal_post_action_read_preserves_exact_review_for_model(tmp_path):
    text = 'Half-year performance bonus (A): +1.05\n\n经理：下一窗口支持你。\n\nHR：干得还不错'
    async with boundary(tmp_path, consumptive=True, feedback_after_action=text) as (client, world, calls, guard):
        await client.call_tool('observe', {'session_id':'s'})
        result = (await client.call_tool('take_action', {'session_id':'s','choice':5})).data
        assert result == {'success':True,'official_marker':'unchanged'}
        assert world['s']['events'] == ''  # Upstream consumed by the guard's internal read.
        recovered = GuardMiddleware(None,tmp_path).load('s')
        assert recovered['pending_feedback'][0]['events'] == text
        delivered = (await client.call_tool('observe', {'session_id':'s'})).data
        assert delivered['events'] == text
        assert delivered['execution_guard']['public_feedback_sources']
        assert (await client.call_tool('observe', {'session_id':'s'})).data['events'] == ''


@pytest.mark.asyncio
async def test_unseen_feedback_found_before_action_requires_observation(tmp_path):
    async with boundary(tmp_path, consumptive=True) as (client, world, calls, guard):
        await client.call_tool('observe', {'session_id':'s'})
        text = 'Half-year performance bonus (D): -0.6\n\n你自求多福吧'
        world['s']['events'] = text
        denied = (await client.call_tool('take_action', {'session_id':'s','choice':5})).data
        assert denied['execution_guard']['code'] == 'observation_required' and calls == []
        delivered = (await client.call_tool('observe', {'session_id':'s'})).data
        assert delivered['events'] == text
        assert (await client.call_tool('take_action', {'session_id':'s','choice':5})).data['success']


@pytest.mark.asyncio
async def test_after_action_requires_observation_again(tmp_path):
    async with boundary(tmp_path) as (client, world, calls, guard):
        await client.call_tool('observe', {'session_id': 's'})
        await client.call_tool('take_action', {'session_id': 's', 'choice': 1})
        result = (await client.call_tool('take_action', {'session_id': 's', 'choice': 5})).data
        assert result['execution_guard']['code'] == 'observation_required' and len(calls) == 1


@pytest.mark.asyncio
async def test_external_state_change_invalidates_old_offer(tmp_path):
    async with boundary(tmp_path) as (client, world, calls, guard):
        await client.call_tool('observe', {'session_id': 's'})
        world['s']['current_event']['title'] = 'A new story'
        result = (await client.call_tool('take_action', {'session_id': 's', 'choice': 1})).data
        assert result['execution_guard']['code'] == 'observation_required' and not calls


@pytest.mark.asyncio
async def test_three_rejections_halt_instead_of_spinning(tmp_path):
    async with boundary(tmp_path) as (client, world, calls, guard):
        await client.call_tool('observe', {'session_id': 's'})
        for i in range(3):
            result = (await client.call_tool('take_action', {'session_id': 's', 'choice': 99})).data
            assert result['execution_guard']['terminal'] == (i == 2)
        await client.call_tool('observe', {'session_id': 's'})
        result = (await client.call_tool('take_action', {'session_id': 's', 'choice': 1})).data
        assert result['execution_guard']['code'] == 'guard_halted' and not calls


@pytest.mark.asyncio
async def test_loss_repair_and_other_real_benefits_are_not_blocked(tmp_path):
    async with boundary(tmp_path) as (client, world, calls, guard):
        await client.call_tool('observe', {'session_id': 's'})
        await client.call_tool('take_action', {'session_id': 's', 'choice': 1})
        world['s']['current_state']['status'].update(output=2, energy=3)
        await client.call_tool('observe', {'session_id': 's'})
        assert (await client.call_tool('take_action', {'session_id': 's', 'choice': 1})).data['success']
        world['s']['current_state']['status'].update(dignity=8, energy=3)
        await client.call_tool('observe', {'session_id': 's'})
        assert (await client.call_tool('take_action', {'session_id': 's', 'choice': 1})).data['success']
        world['s']['current_state']['status']['energy'] = 3
        await client.call_tool('observe', {'session_id': 's'})
        assert (await client.call_tool('take_action', {'session_id': 's', 'choice': 3})).data['success']


@pytest.mark.asyncio
async def test_session_isolation_and_persistent_zero_evidence(tmp_path):
    async with boundary(tmp_path) as (client, world, calls, guard):
        await client.call_tool('observe', {'session_id': 's'})
        await client.call_tool('take_action', {'session_id': 's', 'choice': 1})
        assert guard.load('s')['zero_gains']
        assert guard.load('other')['zero_gains'] == {}
        await client.call_tool('observe', {'session_id': 'other'})
        assert (await client.call_tool('take_action', {'session_id': 'other', 'choice': 1})).data['success']


@pytest.mark.asyncio
async def test_corrupt_guard_state_fails_closed(tmp_path):
    async with boundary(tmp_path) as (client, world, calls, guard):
        guard.state_path('s').write_text('broken', encoding='utf-8')
        result = (await client.call_tool('take_action', {'session_id': 's', 'choice': 1})).data
        assert result['execution_guard']['terminal'] and not calls


@pytest.mark.asyncio
async def test_audit_failure_prevents_forwarding(tmp_path, monkeypatch):
    async with boundary(tmp_path) as (client, world, calls, guard):
        await client.call_tool('observe', {'session_id': 's'})
        def fail(*args, **kwargs):
            raise PermissionError('fixture audit lock')
        monkeypatch.setattr(guard, 'audit', fail)
        result = (await client.call_tool('take_action', {'session_id': 's', 'choice': 1})).data
        assert result['execution_guard']['terminal'] and not calls


@pytest.mark.asyncio
async def test_ambiguous_execution_is_not_retried(tmp_path):
    async with boundary(tmp_path, mutate_then_raise=True) as (client, world, calls, guard):
        await client.call_tool('observe', {'session_id': 's'})
        result = (await client.call_tool('take_action', {'session_id': 's', 'choice': 1})).data
        assert result['execution_guard']['official_action_executed'] == 'unknown'
        await client.call_tool('observe', {'session_id': 's'})
        again = (await client.call_tool('take_action', {'session_id': 's', 'choice': 1})).data
        assert again['execution_guard']['terminal'] and len(calls) == 1


def test_unknown_story_choices_remain_available_and_level_change_clears_prior():
    obs = observation()
    state = new_state('s')
    remember_observation(state, obs, exposed=True)
    learn_transition(state, obs, obs['choices'][0], obs)
    obs['current_event']['title'] = 'A difficult story'
    remember_observation(state, obs, exposed=True)
    assert decide(state, obs, {'session_id': 's', 'choice': 1}) is None
    obs['current_state']['status']['level'] = 'L2'
    remember_observation(state, obs, exposed=True)
    assert state['zero_gains'] == {}


def test_changed_public_conditions_allow_reevaluating_zero_gain_action():
    obs = observation()
    state = new_state('s')
    remember_observation(state, obs, exposed=True)
    learn_transition(state, obs, obs['choices'][0], obs)
    assert decide(state, obs, {'session_id': 's', 'choice': 1})[0] == 'no_remaining_visible_gain'
    obs['current_state']['status']['skill'] += 1
    remember_observation(state, obs, exposed=True)
    assert decide(state, obs, {'session_id': 's', 'choice': 1}) is None
    assert decide(state, obs, {'session_id': 's', 'choice': 1, 'notes': 'x'*500}) is None


@pytest.mark.parametrize('arguments,expected', [
    ({'choice': True}, 'choice_type'), ({'choice': 99}, 'choice_unavailable'),
    ({'choice': 1, 'notes': 'x'*1001}, 'notes_length'), ({'choice': 2}, 'energy_exceeded'),
])
def test_protocol_checks(arguments, expected):
    obs = observation()
    obs['current_state']['status']['energy'] = 1
    state = new_state('s')
    remember_observation(state, obs, exposed=True)
    assert decide(state, obs, {'session_id': 's', **arguments})[0] == expected


def test_severe_risk_survives_empty_feedback_and_d_review_is_not_health_formula():
    obs = observation()
    obs['events'] = 'Half-year performance bonus (D): -0.6\n你自求多福吧'
    state = new_state('s')
    remember_observation(state, obs, exposed=True)
    obs['events'] = ''
    remember_observation(state, obs, exposed=True)
    assert decide(state, obs, {'session_id': 's', 'choice': 2})[0] == 'severe_risk_intensity'
    assert decide(state, obs, {'session_id': 's', 'choice': 4}) is None  # No invented universal recovery ban.


@pytest.mark.asyncio
@pytest.mark.parametrize('guarded,current_revision', [(True,True), (False,True), (True,False)])
async def test_backend_preflight_only_lists_tools_never_sends_chat(monkeypatch, guarded, current_revision):
    import json
    from career_sim_runner import ws_client
    from career_sim_runner import guard_config
    monkeypatch.setattr(guard_config, 'profile', lambda: {'implementation_sha256':'expected-revision'})
    class Socket:
        def __init__(self):
            self.request = None
        async def send(self, value):
            self.request = json.loads(value)
            assert self.request['method'] == 'command.mcp'
        async def recv(self):
            name = 'mcp_career-emulator-engine_execution_guard_status' if guarded else 'observe'
            return json.dumps({'request_id': self.request['request_id'], 'body': {'tools': [{
                'name': name, 'description': 'expected-revision' if current_revision else 'old-revision'}]}})
        async def __aenter__(self):
            return self
        async def __aexit__(self, *args):
            pass
    monkeypatch.setattr(ws_client.websockets, 'connect', lambda *a, **k: Socket())
    assert await ws_client.check_guard_backend('ws://fake') is (guarded and current_revision)


@pytest.mark.asyncio
@pytest.mark.parametrize('signal', ['terminal', 'wrong_names', 'wrong_names_resume'])
async def test_terminal_guard_signal_interrupts_runner_without_fabricated_ending(tmp_path, monkeypatch, signal):
    import json
    from career_sim_runner import ws_client
    sockets = []
    class Socket:
        def __init__(self, is_interrupt):
            self.is_interrupt = is_interrupt
            self.sent = []
            self.frames = [
                {'body': {'event_type': 'chat.tool_result', 'tool_name': 'mcp_career-emulator-engine_observe',
                          'tool_call_id': 'one', 'raw_output': {'result': json.dumps(observation())}}},
                {'body': {'event_type': 'chat.tool_result', 'tool_name': 'mcp_career-emulator-engine_take_action',
                          'tool_call_id': 'two', 'raw_output': {'result': json.dumps({'success': False,
                          'execution_guard': {'version': 'execution-guard-1', 'blocked': True,
                          'terminal': True, 'code': 'fixture_halt'}})}}},
            ]
            if signal != 'terminal':
                self.frames = self.frames[:1] + [{'body': {'event_type': 'chat.tool_call',
                    'tool_call': {'name': 'mcp-career-emulator-engine_take_action',
                                  'tool_call_id': 'bad'+str(i), 'arguments': '{}'}}}
                    for i in range(1 if signal.endswith('resume') else 3)]
        async def send(self, value):
            self.sent.append(json.loads(value))
        async def recv(self):
            if self.is_interrupt:
                return json.dumps({'request_id': self.sent[0]['request_id'],
                                   'body': {'event_type': 'chat.interrupt_result', 'success': True}})
            return json.dumps(self.frames.pop(0))
        async def __aenter__(self):
            return self
        async def __aexit__(self, *args):
            pass
    def connect(*args, **kwargs):
        sock = Socket(bool(sockets))
        sockets.append(sock)
        return sock
    monkeypatch.setattr(ws_client.websockets, 'connect', connect)
    checkpoint = {'wrong_tool_names': 2} if signal.endswith('resume') else None
    result = await ws_client.drive('ws://fake', 'fixture', 'drive', 'agent', 10, tmp_path, checkpoint=checkpoint)
    expected = 'execution_guard:fixture_halt' if signal == 'terminal' else 'execution_guard_tool_name_limit'
    assert result.termination_reason == expected
    saved = json.loads((tmp_path/'checkpoint.json').read_text(encoding='utf-8'))
    assert saved['ending_score'] is None and saved['stop_status'] == 'acknowledged'
    assert sockets[1].sent[0]['method'] == 'chat.interrupt'
    if signal != 'terminal':
        assert saved['wrong_tool_names'] == 3


@pytest.mark.asyncio
async def test_reload_sends_saved_config_to_avoid_backend_cache(tmp_path, monkeypatch):
    import json
    from career_sim_runner import guard_config, paths, ws_client
    config = tmp_path/'config.yaml'
    config.write_text('mcp:\n  servers:\n    - name: career-emulator-engine\n      command: current-command\n', encoding='utf-8')
    prior = tmp_path/'last_drive_session.txt'
    prior.write_text('career-sim-runner-previous', encoding='utf-8')
    monkeypatch.setattr(guard_config, 'profile', lambda: {'enabled':True})
    monkeypatch.setattr(paths, 'jiuwenswarm_config_path', lambda:config)
    monkeypatch.setattr(paths, 'last_drive_session_path', lambda:prior)
    class Socket:
        request = None
        async def send(self, value):
            self.request = json.loads(value)
            assert self.request['method'] == 'agent.reload_config'
            assert self.request['params']['config']['mcp']['servers'][0]['command'] == 'current-command'
            assert self.request['params']['target_session_id'] == 'career-sim-runner-previous'
        async def recv(self):
            return json.dumps({'request_id':self.request['request_id'], 'body':{'reloaded':True}}) if self.request else '{}'
        async def __aenter__(self):
            return self
        async def __aexit__(self,*args):
            pass
    monkeypatch.setattr(ws_client.websockets, 'connect', lambda *a,**k:Socket())
    assert await ws_client.reload_agent_config('ws://fake')


@pytest.mark.asyncio
async def test_unregistered_guard_prevents_model_drive(tmp_path, monkeypatch):
    from types import SimpleNamespace
    from career_sim_runner import guard_config, headless_play
    from career_sim_runner.models import ValidationReport
    monkeypatch.setattr(guard_config, 'profile', lambda:{'enabled':True})
    monkeypatch.setattr(headless_play, 'ensure_runtime_dirs', lambda:None)
    monkeypatch.setattr(headless_play, 'resolve_drive_session_id', lambda **kw:'drive')
    monkeypatch.setattr(headless_play, 'store_last_drive_session_id', lambda value:None)
    monkeypatch.setattr(headless_play, 'load_active_install', lambda:SimpleNamespace(manifest={}))
    async def environment(**kwargs):
        return ValidationReport()
    async def unregistered(*args,**kwargs):
        return False
    async def forbidden_drive(*args,**kwargs):
        raise AssertionError('Model must not be started')
    monkeypatch.setattr(headless_play, 'validate_environment', environment)
    monkeypatch.setattr(headless_play, 'check_guard_backend', unregistered)
    monkeypatch.setattr(headless_play, 'drive', forbidden_drive)
    with pytest.raises(RuntimeError,match='stopped before any model prompt'):
        await headless_play._play_headless(None,ws_url='ws://fake',db_path=tmp_path/'db',continue_run=True)
