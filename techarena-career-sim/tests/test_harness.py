"""Behavioral regression tests; no real model or external service calls."""
from dataclasses import asdict
import json
from types import SimpleNamespace

import pytest

from career_sim_runner.harness import (
    RunLimits, RunTracker, analyze_events, atomic_json, create_manifest, validate_resume,
)
from career_sim_runner.transcript import StreamCollector
from career_sim_runner import headless_play, score, ws_client


def tool_result(name, payload, cid='c1'):
    return {'event_type': 'chat.tool_result', 'tool_name': 'mcp_career-emulator-engine_'+name,
            'tool_call_id': cid, 'raw_output': {'result': json.dumps(payload)}}


def test_nested_tools_deduplicated_but_distinct_calls_preserved(tmp_path):
    c = StreamCollector(tmp_path)
    event = tool_result('take_action', {'success': True})
    c.feed_frame({'body': {'event_type': 'chat.tool_result', 'delta': event}})
    c.feed_frame({'body': event})
    other = tool_result('take_action', {'success': True}, 'c2')
    c.feed_frame({'body': other})
    rows = [json.loads(x) for x in c.events_path.read_text().splitlines()]
    assert len(rows) == 2
    assert {r['payload']['tool_call_id'] for r in rows} == {'c1', 'c2'}


def test_nested_usage_counted_once(tmp_path):
    c = StreamCollector(tmp_path)
    usage = {'event_type': 'chat.usage_summary', 'model': 'm', 'usage': {'total_tokens': 7}}
    c.feed_frame({**usage, 'body': usage})
    assert c.totals.total_tokens == 7


def test_session_switch_rejected_and_limit_reasons(tmp_path):
    t = RunTracker(tmp_path, 'drive')
    t.bind_session('one')
    with pytest.raises(ValueError, match='session changed'):
        t.bind_session('two')
    t.data['action_calls'] = 3
    assert t.reason(RunLimits(max_actions=3), idle_seconds=0, no_progress_seconds=0) == 'action_limit'
    t.data['action_calls'] = 0
    assert t.reason(RunLimits(idle_timeout_s=1), idle_seconds=2, no_progress_seconds=0) == 'idle_timeout'
    assert t.reason(RunLimits(no_progress_timeout_s=1), idle_seconds=0, no_progress_seconds=2) == 'no_progress_timeout'
    (tmp_path/'stop.request').write_text('stop')
    assert t.reason(RunLimits(), idle_seconds=0, no_progress_seconds=0) == 'user_stop'


def test_resume_requires_exact_strategy_environment_and_acknowledgement(tmp_path, monkeypatch):
    from career_sim_runner import harness
    monkeypatch.setattr(harness, 'environment_versions', lambda: {'engine': 'v'})
    source = tmp_path/'solution'
    (source/'skills/s').mkdir(parents=True)
    (source/'skills/s/SKILL.md').write_text('strategy-v1')
    (source/'manifest.json').write_text('{}')
    out=tmp_path/'out'
    create_manifest(out, source, 'drive', tmp_path/'db')
    checkpoint={'drive_session_id':'drive','session_id':'game','stop_status':'acknowledged'}
    atomic_json(out/'checkpoint.json',checkpoint)
    assert validate_resume(out,source,'drive',tmp_path/'db')['session_id']=='game'
    checkpoint['stop_status']='unconfirmed'
    atomic_json(out/'checkpoint.json',checkpoint)
    with pytest.raises(ValueError,match='acknowledged stopped'):
        validate_resume(out,source,'drive',tmp_path/'db')
    checkpoint['stop_status']='acknowledged'
    atomic_json(out/'checkpoint.json',checkpoint)
    (source/'skills/s/SKILL.md').write_text('strategy-v2')
    with pytest.raises(ValueError,match='binding mismatch'):
        validate_resume(out,source,'drive',tmp_path/'db')


@pytest.mark.asyncio
async def test_score_never_uses_latest_session_or_narrative(tmp_path,monkeypatch):
    from career_sim_runner import db
    async def forbidden(*args):
        raise AssertionError('A score report must never read a simulator database')
    monkeypatch.setattr(db, 'read_ending_score', forbidden)
    narrative=tmp_path/'fake.log'
    narrative.write_text('```json\n{"outcome":"completed","competition_partial_score":100}\n```')
    record=SimpleNamespace(submission_name='x',submission_dir='x',skill_name='s')
    from career_sim_runner.models import TokenUsage
    report=await score.build_score_report(record,tmp_path/'db',tmp_path,TokenUsage(),0,None,narrative,None)
    assert report.ending_score=={}
    assert report.play_exit_code==1


@pytest.mark.asyncio
async def test_resume_does_not_install_or_send_unknown_session(tmp_path,monkeypatch):
    from career_sim_runner.models import ValidationReport, TokenUsage, ScoreReport
    out=tmp_path/'out'
    out.mkdir()
    (out/'run_manifest.json').write_text('{}')
    events=out/'events.jsonl'
    events.write_text('')
    monkeypatch.setattr(headless_play,'ensure_runtime_dirs',lambda:None)
    monkeypatch.setattr(headless_play,'resolve_drive_session_id',lambda **kw:'drive')
    monkeypatch.setattr(headless_play,'store_last_drive_session_id',lambda x:None)
    monkeypatch.setattr(headless_play,'store_last_output_dir',lambda x:None)
    monkeypatch.setattr(headless_play,'load_last_output_dir',lambda:out)
    record=SimpleNamespace(submission_dir=str(tmp_path/'solution'),manifest={'mode':'agent'})
    monkeypatch.setattr(headless_play,'load_active_install',lambda:record)
    monkeypatch.setattr(headless_play,'verify_installed_submission',lambda record:{'verified':True})
    def forbid_install(**kwargs):
        raise AssertionError('Resume must not install')
    monkeypatch.setattr(headless_play,'install_submission',forbid_install)
    async def env(**kw):
        return ValidationReport()
    monkeypatch.setattr(headless_play,'validate_environment',env)
    monkeypatch.setattr(headless_play,'validate_resume',lambda *args:{'session_id':'verified-game','last_month':7,'last_year':1})
    async def drive(**kw):
        assert 'verified-game' in kw['prompt'] and 'unknown' not in kw['prompt']
        return SimpleNamespace(exit_code=0,termination_reason=None,token_usage=TokenUsage(),
                               session_id='verified-game',transcript_path=out/'t',events_path=events)
    monkeypatch.setattr(headless_play,'drive',drive)
    async def build(**kw):
        return ScoreReport('x','x','s','drive','verified-game',0,None,TokenUsage(),{'completed':True},str(out),None,None,'now')
    monkeypatch.setattr(headless_play,'build_score_report',build)
    await headless_play._play_headless(tmp_path/'solution',ws_url='ws://fake',db_path=tmp_path/'db',continue_run=True)


@pytest.mark.asyncio
async def test_action_limit_interrupts_with_correlated_backend_ack(tmp_path,monkeypatch):
    monkeypatch.setenv('CAREER_RUN_LIMITS',json.dumps(asdict(RunLimits(max_actions=1))))
    connections=[]
    class Socket:
        def __init__(self,index):
            self.index=index
            self.sent=[]
            self.queue=[json.dumps({'body':tool_result('new_game',{'session_id':'game'})}),json.dumps({'body':{'event_type':'chat.tool_call','tool_call':{'name':'mcp_career-emulator-engine_take_action','arguments':'{"choice":7}','tool_call_id':'action'}}})]
        async def send(self,payload):
            self.sent.append(json.loads(payload))
        async def recv(self):
            if self.index==1:
                return json.dumps({'request_id':self.sent[0]['request_id'],'body':{'event_type':'chat.interrupt_result','success':True}})
            return self.queue.pop(0)
        async def __aenter__(self):
            return self
        async def __aexit__(self,*args):
            pass
    def connect(*args,**kwargs):
        sock=Socket(len(connections))
        connections.append(sock)
        return sock
    monkeypatch.setattr(ws_client.websockets,'connect',connect)
    result=await ws_client.drive('ws://fake','prompt','drive','agent',10,tmp_path)
    assert result.exit_code==1 and result.termination_reason=='action_limit'
    assert connections[1].sent[0]['method']=='chat.interrupt'
    saved=json.loads((tmp_path/'checkpoint.json').read_text())
    assert saved['session_id']=='game' and saved['stop_status']=='acknowledged'


@pytest.mark.asyncio
async def test_transport_failure_preserves_checkpoint_and_unconfirmed_stop(tmp_path,monkeypatch):
    class Socket:
        async def send(self,payload):
            pass
        async def recv(self):
            raise OSError('lost')
        async def __aenter__(self):
            return self
        async def __aexit__(self,*args):
            pass
    monkeypatch.setattr(ws_client.websockets,'connect',lambda *a,**k:Socket())
    result=await ws_client.drive('ws://fake','prompt','drive','agent',10,tmp_path)
    assert result.termination_reason=='exception:OSError'
    saved=json.loads((tmp_path/'checkpoint.json').read_text())
    assert saved['stop_status']=='unconfirmed' and saved['status']=='needs_attention'


def test_legacy_analysis_deduplicates_and_tracks_public_promotions(tmp_path):
    rows=[]
    for month,level,cid in [(1,'L1','a'),(6,'L2','b')]:
        event=tool_result('observe',{'current_state':{'time':{'current_month':month},'status':{'level':level}}},cid)
        rows += [{'kind':'tool_result','payload':{'delta':event}},{'kind':'tool_result','payload':event}]
    path=tmp_path/'events.jsonl'
    path.write_text('\n'.join(json.dumps(row) for row in rows))
    analysis=analyze_events(path)
    assert analysis['duplicates_ignored']==2
    assert analysis['observations']==2
    assert analysis['promotions']==[{'month':6,'from':'L1','to':'L2'}]


@pytest.mark.asyncio
async def test_explicit_ending_finishes_without_interrupt_or_new_chat(tmp_path,monkeypatch):
    payload={'current_state':{'session_id':'one','time':{'current_month':49},'status':{'level':'L5'}},
             'ending_score':{'completed':True,'quantitative_score':70.16}}
    class Socket:
        def __init__(self):
            self.sent=[]
            self.frames=[{'body':tool_result('observe',payload)},
                         {'response_kind':'e2a.complete','is_final':True}]
        async def send(self,payload):
            self.sent.append(json.loads(payload))
        async def recv(self):
            return json.dumps(self.frames.pop(0))
        async def __aenter__(self):
            return self
        async def __aexit__(self,*args):
            pass
    socket=Socket()
    monkeypatch.setattr(ws_client.websockets,'connect',lambda *a,**k:socket)
    result=await ws_client.drive('ws://fake','prompt','drive','agent',10,tmp_path)
    assert result.exit_code==0 and result.session_id=='one'
    assert len(socket.sent)==1 and socket.sent[0]['method']=='chat.send'
    saved=json.loads((tmp_path/'checkpoint.json').read_text())
    assert saved['status']=='finished' and saved['stop_status']=='not_needed'


@pytest.mark.asyncio
async def test_cross_process_lock_rejects_second_run_before_execution(tmp_path,monkeypatch):
    import portalocker
    monkeypatch.setattr(headless_play,'ensure_runtime_dirs',lambda:None)
    monkeypatch.setattr(headless_play,'default_db_path',lambda:tmp_path/'db')
    async def forbidden(*args,**kwargs):
        raise AssertionError('Must reject before running')
    monkeypatch.setattr(headless_play,'_play_headless',forbidden)
    with portalocker.Lock(tmp_path/'agent-run.lock',timeout=0):
        with pytest.raises(portalocker.exceptions.LockException):
            await headless_play.play_headless(None)


def test_atomic_json_retries_windows_lock(tmp_path, monkeypatch):
    from career_sim_runner.harness import atomic_json
    from pathlib import Path
    target = tmp_path / 'progress.json'
    target.write_text('{"old": true}')
    original = Path.replace
    attempts = []
    def locked(source, destination):
        attempts.append(source)
        if len(attempts) < 3:
            raise PermissionError(13, 'locked', str(destination))
        return original(source, destination)
    monkeypatch.setattr(Path, 'replace', locked)
    monkeypatch.setattr('career_sim_runner.harness.time.sleep', lambda _: None)
    atomic_json(target, {'new': True})
    assert json.loads(target.read_text()) == {'new': True}
    assert 3 <= len(attempts) <= 12
    assert not list(tmp_path.glob('*.tmp'))


def test_atomic_json_persistent_lock_preserves_previous_file(tmp_path, monkeypatch):
    from career_sim_runner.harness import atomic_json
    from pathlib import Path
    target = tmp_path / 'progress.json'
    target.write_text('{"old": true}')
    def locked(*args):
        raise PermissionError(13, 'locked')
    monkeypatch.setattr(Path, 'replace', locked)
    monkeypatch.setattr('career_sim_runner.harness.time.sleep', lambda _: None)
    with pytest.raises(PermissionError):
        atomic_json(target, {'new': True})
    assert json.loads(target.read_text()) == {'old': True}
    assert not list(tmp_path.glob('*.tmp'))


@pytest.mark.asyncio
async def test_unwritable_checkpoint_still_requests_interrupt(tmp_path, monkeypatch, capsys):
    from career_sim_runner.harness import RunTracker
    original = RunTracker.flush
    calls = []
    def flush(tracker):
        calls.append(1)
        if len(calls) > 1:
            raise PermissionError(13, 'locked')
        original(tracker)
    class Socket:
        async def send(self, payload):
            pass
        async def recv(self):
            return json.dumps({'response_kind': 'delta'})
        async def __aenter__(self):
            return self
        async def __aexit__(self, *args):
            pass
    interrupts = []
    async def interrupt(*args):
        interrupts.append(args)
        return True
    monkeypatch.setattr(RunTracker, 'flush', flush)
    monkeypatch.setattr(ws_client.websockets, 'connect', lambda *a, **k: Socket())
    monkeypatch.setattr(ws_client, 'request_interrupt', interrupt)
    result = await ws_client.drive('ws://fake', 'prompt', 'drive', 'agent', 10, tmp_path)
    assert result.termination_reason == 'exception:PermissionError'
    assert len(interrupts) == 1
    assert 'stop_status=acknowledged' in capsys.readouterr().out
