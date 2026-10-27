"""Exercise quarterly reasoning boundaries and public-memory semantics, without an LLM."""
from copy import deepcopy
import json
import importlib.util
from pathlib import Path

import pytest

from career_sim_runner.decision_review import assess, context, reasons_for
from career_sim_runner.execution_guard import learn_transition, new_state, remember_observation
spec = importlib.util.spec_from_file_location('decision_review_fixture', Path(__file__).with_name('test_execution_guard.py'))
fixture = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fixture)
boundary, observation = fixture.boundary, fixture.observation


def note(goal='promotion', reason='probe:skill', alternative=1, why='Compare a capability test with report preparation.'):
    return json.dumps({'goal':goal,'reason':reason,'alternative':alternative,'why':why})


@pytest.mark.asyncio
async def test_required_review_rejects_narrative_before_official_mutation(tmp_path):
    async with boundary(tmp_path, require_review=True) as (client, world, calls, guard):
        seen=(await client.call_tool('observe',{'session_id':'s'})).data
        assert seen['decision_support']['contract']=='quarterly-review-1'
        denied=(await client.call_tool('take_action',{'session_id':'s','choice':5,'notes':'Skill is smallest.'})).data
        assert denied['execution_guard']['code']=='decision_review_required'
        assert not calls and world['s']['current_state']['status']['energy']==3


@pytest.mark.asyncio
async def test_valid_review_uses_same_official_action_and_records_actual_effect(tmp_path):
    async with boundary(tmp_path, require_review=True) as (client, world, calls, guard):
        await client.call_tool('observe',{'session_id':'s'})
        actual=(await client.call_tool('take_action',{'session_id':'s','choice':5,'notes':note()})).data
        assert actual=={'success':True,'official_marker':'unchanged'}
        assert calls==[('s',5)]
        seen=(await client.call_tool('observe',{'session_id':'s'})).data
        last=seen['decision_support']['last_quarterly_review']
        assert last['observed_changes']['skill']==1 and last['confounded'] is False


@pytest.mark.asyncio
@pytest.mark.parametrize('goal,reason,alternative,code',[
    ('terminal','final_window',1,'premature_terminal_goal'),
    ('promotion','repair:skill',1,'unsupported_decision_reason'),
    ('promotion','smallest_raw_number',1,'unsupported_decision_reason'),
    ('promotion','probe:skill',5,'decision_alternative_invalid'),
    ('promotion','probe:skill',True,'decision_alternative_invalid'),
    ('promotion','probe:skill',99,'decision_alternative_invalid'),
])
async def test_invalid_reason_or_comparison_never_reaches_official(tmp_path,goal,reason,alternative,code):
    async with boundary(tmp_path, require_review=True) as (client, world, calls, guard):
        await client.call_tool('observe',{'session_id':'s'})
        result=(await client.call_tool('take_action',{'session_id':'s','choice':5,
                'notes':note(goal,reason,alternative)})).data
        assert result['execution_guard']['code']==code and not calls


def test_high_buffer_recovery_needs_observed_loss_or_specific_threat():
    obs=observation()
    state=new_state('s')
    remember_observation(state,obs,exposed=True)
    assert reasons_for(state,obs,obs['choices'][3])=={}
    old=deepcopy(obs)
    old['current_state']['status']['health']=10
    learn_transition(state,old,{'action':'A difficult story'},obs)
    assert 'repair:health' in reasons_for(state,obs,obs['choices'][3])
    state['development_results']=[]
    obs['current_event']['description']='A medical warning suggests a risk of collapse.'
    assert 'current_threat:health' in reasons_for(state,obs,obs['choices'][3])


def test_review_history_deduplicates_misses_and_role_change_invalidates_old_results():
    state=new_state('s')
    obs=observation()
    remember_observation(state,obs)
    learn_transition(state,obs,obs['choices'][0],obs)
    for month in (18,24):
        obs['current_state']['time']['current_month']=month
        obs['events']='Half-year performance bonus (B): +0.25'
        remember_observation(state,obs)
        remember_observation(state,obs)
    info=context(state,obs)
    assert info['missed_reviews_at_current_level']==[18,24] and info['next_review']==30
    obs['current_state']['status']['level']='L2'
    obs['current_state']['time']['current_month']=30
    obs['events']='Half-year performance bonus (A): +1'
    remember_observation(state,obs)
    assert state['development_results']==[]
    assert context(state,obs)['missed_reviews_at_current_level']==[]
    assert state['review_history'][-1]['promoted'] is True


def test_cross_month_net_changes_are_not_measured_single_action_gains():
    before=observation(output=3)
    after=deepcopy(before)
    after['current_state']['time']['current_month']=16
    after['current_state']['status'].update(skill=10,output=2)
    state=new_state('s')
    remember_observation(state,before)
    learn_transition(state,before,before['choices'][4],after)
    remember_observation(state,after)
    assert 'measured:skill' not in reasons_for(state,after,after['choices'][4])
    assert context(state,after)['unrepaired_recent_losses'][0]['confounded'] is True


def test_terminal_objective_requires_observed_final_review_and_no_next_window():
    state=new_state('s')
    obs=observation()
    obs['current_state']['time']['current_month']=48
    remember_observation(state,obs,exposed=True)
    args={'choice':4,'notes':note('terminal','final_window',1)}
    assert assess(state,obs,args)[0]=='premature_terminal_goal'
    obs['events']='Half-year performance bonus (A): +1.05'
    remember_observation(state,obs,exposed=True)
    assert assess(state,obs,args) is None
    assert context(state,obs)['next_review'] is None


def test_comparison_excludes_unaffordable_options_and_accepts_singleton():
    obs=observation()
    obs['current_state']['status']['energy']=1
    state=new_state('s')
    remember_observation(state,obs,exposed=True)
    assert assess(state,obs,{'choice':1,'notes':note('promotion','probe:output',2)})[0]=='decision_alternative_invalid'
    obs['choices']=obs['choices'][:1]
    assert assess(state,obs,{'choice':1,'notes':note('promotion','probe:output',None)}) is None
