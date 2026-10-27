import json

import pytest

from career_sim_runner.strategy_audit import audit_public_events


def result(name, data, cid):
    return {'kind': 'tool_result', 'payload': {'tool_name': name, 'tool_call_id': cid,
            'raw_output': {'result': json.dumps(data)}}}


def observation(health=9, month=21):
    return {'current_state': {'time': {'current_month': month},
                             'status': {'health': health, 'level': 'L3'}},
            'choices': [{'choice': 5, 'action': 'Health recovery'}]}


def call(name='mcp_engine_take_action', cid='action'):
    return {'kind': 'tool_call', 'payload': {'tool_call': {'name': name, 'tool_call_id': cid,
            'arguments': json.dumps({'choice': 5, 'notes': 'maximum buffer'})}}}


def write(tmp_path, rows):
    path = tmp_path / 'events.jsonl'
    path.write_text('\n'.join(json.dumps(row) for row in rows), encoding='utf-8')
    return path


def test_accepted_high_buffer_recovery_is_candidate_not_proven_waste(tmp_path):
    rows = [result('mcp_engine_observe', observation(), 'before'), call(),
            result('mcp_engine_take_action', {'success': True}, 'action'),
            result('mcp_engine_observe', observation(10), 'after')]
    audit = audit_public_events(write(tmp_path, rows))
    assert audit['high_buffer_recovery_candidates'][0]['before'] == 9
    assert 'neither proves waste' in audit['notice']
    assert audit['model_calls'] == 0


def test_urgent_or_ending_recovery_is_not_high_buffer_candidate(tmp_path):
    for health, month in [(3, 21), (9, 48)]:
        rows = [result('mcp_engine_observe', observation(health, month), 'before'), call(),
                result('mcp_engine_take_action', {'success': True}, 'action')]
        assert not audit_public_events(write(tmp_path, rows))['high_buffer_recovery_candidates']


def test_rejected_action_and_duplicate_wrapper_do_not_inflate_audit(tmp_path):
    first = result('mcp_engine_observe', observation(), 'before')
    accepted = result('mcp_engine_take_action', {'success': True}, 'accepted')
    rows = [first, call(cid='rejected'), result('mcp_engine_take_action', {'success': False}, 'rejected'),
            call(cid='accepted'), accepted,
            {'kind': 'tool_result', 'payload': {'delta': accepted['payload']}},
            result('mcp_engine_observe', observation(10), 'after')]
    audit = audit_public_events(write(tmp_path, rows))
    assert audit['accepted_action_results'] == 1
    assert len(audit['high_buffer_recovery_candidates']) == 1
    assert audit['high_buffer_recovery_candidates'][0]['call_id'] == 'accepted'


def test_tool_name_is_compared_to_observed_registration_prefix(tmp_path):
    rows = [result('mcp_career-emulator-engine_observe', observation(), 'before'),
            call('mcp-career-emulator-engine_take_action')]
    audit = audit_public_events(write(tmp_path, rows))
    assert audit['tool_name_mismatches'][0]['expected'] == 'mcp_career-emulator-engine_take_action'
    assert not audit['high_buffer_recovery_candidates']


def test_invalid_rows_are_counted_without_aborting_diagnostics(tmp_path):
    path = write(tmp_path, [result('mcp_engine_observe', observation(), 'before')])
    with path.open('a', encoding='utf-8') as handle:
        handle.write('\ninvalid')
    assert audit_public_events(path)['unparseable_rows'] == 1


@pytest.mark.asyncio
@pytest.mark.parametrize('audit_fails', [False, True])
async def test_post_run_audit_preserves_official_score_even_on_diagnostic_failure(tmp_path, monkeypatch, audit_fails):
    from types import SimpleNamespace
    from career_sim_runner import headless_play, strategy_audit
    from career_sim_runner.models import ScoreReport, TokenUsage, ValidationReport
    out = tmp_path / '.career_sim_runner/career_emu/outputs/test/run'
    out.mkdir(parents=True)
    (out / 'run_manifest.json').write_text('{}')
    events = out / 'events-test.jsonl'
    events.write_text('')
    monkeypatch.setattr(headless_play, 'ensure_runtime_dirs', lambda: None)
    monkeypatch.setattr(headless_play, 'resolve_drive_session_id', lambda **kw: 'drive')
    monkeypatch.setattr(headless_play, 'store_last_drive_session_id', lambda *a: None)
    monkeypatch.setattr(headless_play, 'store_last_output_dir', lambda *a: None)
    monkeypatch.setattr(headless_play, 'load_last_output_dir', lambda: out)
    monkeypatch.setattr(headless_play, 'load_active_install', lambda: SimpleNamespace(
        submission_dir=str(tmp_path / 'solution'), manifest={'mode': 'agent'}))
    monkeypatch.setattr(headless_play, 'validate_resume', lambda *a: {'session_id': 'game'})
    monkeypatch.setattr(headless_play, 'verify_installed_submission', lambda record: {'verified': True})
    async def environment(**kwargs):
        return ValidationReport()
    async def drive(**kwargs):
        return SimpleNamespace(exit_code=0, termination_reason=None, token_usage=TokenUsage(),
                               session_id='game', transcript_path=out / 'transcript', events_path=events)
    score = {'completed': True, 'quantitative_score': 70.16}
    async def report(**kwargs):
        return ScoreReport('x', 'x', 's', 'drive', 'game', 0, None, TokenUsage(), score,
                           str(out), None, None, 'now')
    def audit(path):
        if audit_fails:
            raise RuntimeError('diagnostics unavailable')
        return {'model_calls': 0}
    monkeypatch.setattr(headless_play, 'validate_environment', environment)
    monkeypatch.setattr(headless_play, 'drive', drive)
    monkeypatch.setattr(headless_play, 'build_score_report', report)
    monkeypatch.setattr(strategy_audit, 'audit_public_events', audit)
    saved, report_path = await headless_play._play_headless(None, ws_url='ws://fake', db_path=tmp_path / 'db', continue_run=True)
    assert saved.ending_score == score
    assert json.loads(report_path.read_text())['ending_score'] == score
    manifest = json.loads((out / 'run_manifest.json').read_text())
    assert manifest['strategy_audit_status'] == ('failed:RuntimeError' if audit_fails else 'written')
    assert (out / 'strategy_audit.json').exists() is not audit_fails
