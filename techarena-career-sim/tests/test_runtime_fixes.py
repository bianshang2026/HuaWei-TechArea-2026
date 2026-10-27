"""Regressions for official result provenance, policy loading, resumes and feedback."""
from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import shutil
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from career_sim_runner import db, headless_play, installed_policy, score, ws_client
from career_sim_runner.harness import atomic_json, create_manifest, validate_resume
from career_sim_runner.models import TokenUsage, ValidationReport
from career_sim_runner.public_results import ending_from_public_events
from career_sim_runner.skill_contract import SubmissionError, validate_manifest

END = {'outcome': 'completed', 'survival_months': 48, 'completed': True, 'quantitative_score': 70,
       'competition_partial_score': 49, 'dimensions': [{'label': 'Public fixture', 'weighted_score': 70,
                                                     'raw_value': 70, 'weight': 1, 'public': 'unchanged'}]}


def event(payload, name='observe', cid='one'):
    return {'kind': 'tool_result', 'payload': {'tool_name': 'mcp_career-emulator-engine_' + name,
            'tool_call_id': cid, 'raw_output': {'result': json.dumps(payload)}}}


def write_events(tmp_path, rows):
    path = tmp_path / 'events.jsonl'
    path.write_text('\n'.join(json.dumps(row) for row in rows), encoding='utf-8')
    return path


def test_official_bound_result_preserved_and_duplicate_does_not_change_score(tmp_path):
    row = event({'current_state': {'session_id': 'ours'}, 'ending_score': END})
    path = write_events(tmp_path, [row, {'kind': 'tool_result', 'payload': {'delta': row['payload']}}])
    assert ending_from_public_events(path, 'ours') == END


@pytest.mark.parametrize('payload,name', [({'current_state': {'session_id': 'other'}, 'ending_score': END}, 'observe'),
                                         ({'ending_score': END}, 'observe'),
                                         ({'session_id': 'ours', 'ending_score': END}, 'check_latest_logs')])
def test_wrong_session_or_unattributed_or_log_text_not_scored(tmp_path, payload, name):
    path = write_events(tmp_path, [event(payload, name), {'kind': 'text', 'payload': {'ending_score': END}}])
    assert ending_from_public_events(path, 'ours') == {}


def test_correlated_official_action_result_can_supply_session(tmp_path):
    call = {'kind': 'tool_call', 'payload': {'tool_call': {'name': 'mcp_career-emulator-engine_take_action',
             'tool_call_id': 'one', 'arguments': json.dumps({'session_id': 'ours', 'choice': 7})}}}
    path = write_events(tmp_path, [call, event({'ending_score': END}, 'take_action')])
    assert ending_from_public_events(path, 'ours') == END


@pytest.mark.parametrize('change', [{'quantitative_score': True}, {'quantitative_score': 101},
                                   {'survival_months': 0}, {'completed': 'yes'}])
def test_bad_official_ending_not_accepted(tmp_path, change):
    path = write_events(tmp_path, [event({'session_id': 'ours', 'ending_score': {**END, **change}})])
    with pytest.raises(ValueError):
        ending_from_public_events(path, 'ours')


def test_conflicting_endings_fail_instead_of_choosing_a_better_score(tmp_path):
    path = write_events(tmp_path, [event({'session_id': 'ours', 'ending_score': END}),
                                  event({'session_id': 'ours', 'ending_score': {**END, 'quantitative_score': 90}}, cid='two')])
    with pytest.raises(ValueError, match='Conflicting'):
        ending_from_public_events(path, 'ours')


@pytest.mark.asyncio
async def test_report_uses_public_events_even_when_database_argument_is_unusable(tmp_path):
    path = write_events(tmp_path, [event({'session_id': 'ours', 'ending_score': END})])
    record = SimpleNamespace(submission_name='team', submission_dir='source', skill_name='decision')
    report = await score.build_score_report(record, tmp_path / 'not-a-db', tmp_path, TokenUsage(), 0, None,
                                           None, path, session_id='ours')
    assert report.ending_score == END and report.play_exit_code == 0
    assert not (tmp_path / 'not-a-db').exists()


@pytest.mark.asyncio
async def test_legacy_database_entrypoints_are_disabled(tmp_path):
    for function, args in ((db.latest_session_id, (tmp_path / 'db',)),
                           (db.read_session_payload, (tmp_path / 'db', 'ours')),
                           (db.read_ending_score, (tmp_path / 'db', 'ours'))):
        with pytest.raises(RuntimeError, match='disabled'):
            await function(*args)
    assert not list(tmp_path.iterdir())


def installation_fixture(tmp_path, monkeypatch):
    source = tmp_path / 'solution'
    (source / 'skills/decision').mkdir(parents=True)
    manifest = {'team': 'ours', 'name': 'current', 'mode': 'agent', 'instruction': 'Current public policy.'}
    (source / 'manifest.json').write_text(json.dumps(manifest))
    (source / 'skills/decision/SKILL.md').write_text('---\nname: decision\ndescription: use for decisions\n---\nCurrent policy')
    installed = tmp_path / 'instance/agent/workspace/skills'
    shutil.copytree(source / 'skills', installed)
    (installed.parent / 'IDENTITY.md').write_text(installed_policy.identity_content(['decision'], manifest), encoding='utf-8')
    monkeypatch.setattr(installed_policy, 'jiuwenswarm_data_dir', lambda: tmp_path / 'instance')
    return SimpleNamespace(submission_dir=str(source), skill_dir=str(installed), manifest=deepcopy(manifest))


def test_actual_installed_bytes_and_identity_verified(tmp_path, monkeypatch):
    record = installation_fixture(tmp_path, monkeypatch)
    assert installed_policy.verify_installed_submission(record)['verified']


@pytest.mark.parametrize('target', ['manifest', 'skill', 'identity', 'extra'])
def test_stale_or_extra_installed_material_is_rejected(tmp_path, monkeypatch, target):
    record = installation_fixture(tmp_path, monkeypatch)
    installed = Path(record.skill_dir)
    if target == 'manifest':
        record.manifest['instruction'] = 'Old instructions'
    elif target == 'skill':
        (installed / 'decision/SKILL.md').write_text('Old policy')
    elif target == 'identity':
        (installed.parent / 'IDENTITY.md').write_text('Old identity')
    else:
        (installed / 'old-helper.py').write_text('Old helper')
    with pytest.raises(ValueError):
        installed_policy.verify_installed_submission(record)


@pytest.mark.asyncio
async def test_stale_install_never_reaches_model_prompt(tmp_path, monkeypatch):
    record = installation_fixture(tmp_path, monkeypatch)
    record.manifest['instruction'] = 'stale'
    monkeypatch.setattr(headless_play, 'ensure_runtime_dirs', lambda: None)
    monkeypatch.setattr(headless_play, 'load_active_install', lambda: record)
    async def environment(**kwargs):
        return ValidationReport()
    async def forbidden(**kwargs):
        raise AssertionError('No model prompt may be sent')
    monkeypatch.setattr(headless_play, 'validate_environment', environment)
    monkeypatch.setattr(headless_play, 'drive', forbidden)
    with pytest.raises(ValueError, match='manifest differs'):
        await headless_play._play_headless(None, ws_url='ws://unused', db_path=tmp_path / 'db')


def test_team_rejected_by_contract_and_envelope():
    assert validate_manifest({'team': 'ours', 'mode': 'team'})
    with pytest.raises(SubmissionError):
        ws_client._build_envelope('prompt', 'drive', 'team')


@pytest.mark.asyncio
async def test_team_drive_rejected_before_socket_or_output(tmp_path, monkeypatch):
    def forbidden(*args, **kwargs):
        raise AssertionError('No backend connection allowed')
    monkeypatch.setattr(ws_client.websockets, 'connect', forbidden)
    with pytest.raises(SubmissionError):
        await ws_client.drive('ws://unused', 'prompt', 'drive', 'team', 1, tmp_path)
    assert not list(tmp_path.iterdir())


spec = importlib.util.spec_from_file_location('runtime_fix_dashboard', Path(__file__).parents[1] / 'dashboard/server.py')
web = importlib.util.module_from_spec(spec)
spec.loader.exec_module(web)


@pytest.fixture
def web_client(tmp_path, monkeypatch):
    monkeypatch.setattr(web, 'ROOT', tmp_path)
    monkeypatch.setattr(web, 'DATA', tmp_path / 'dashboard')
    monkeypatch.setattr(web, 'SESSIONS', {'ours'})
    monkeypatch.setattr(web, 'DELIVERED_OBSERVATIONS', {})
    return TestClient(web.app)


def observed():
    return {'current_state': {'session_id': 'ours', 'status': {'energy': 1}, 'time': {'current_month': 6}},
            'current_event': {'title': 'Offered event'}, 'choices': [{'choice': 7}], 'events': ['Delivered review feedback']}


def test_consumed_feedback_does_not_reject_valid_action_or_read_extra_observation(web_client, monkeypatch):
    first = observed()
    after = deepcopy(first)
    after['events'] = []
    calls = []
    async def tool(name, args):
        calls.append(name)
        return {'success': True} if name == 'take_action' else deepcopy(after)
    monkeypatch.setattr(web, 'tool', tool)
    web.delivered('ours', first, web.DELIVERED_OBSERVATIONS)
    response = web_client.post('/api/games/ours/actions', headers={'x-console-token': web.TOKEN},
                               json={'choice': 7, 'observation_id': web.observation_id(first)})
    assert response.status_code == 200 and calls == ['observe', 'take_action', 'observe']
    assert response.json()['observation_id'] == web.observation_id(after)


@pytest.mark.parametrize('change', ['new_feedback', 'choice', 'state'])
def test_new_feedback_or_state_stops_action_and_returns_actual_observation(web_client, monkeypatch, change):
    first, latest = observed(), observed()
    if change == 'new_feedback':
        latest['events'] = ['New unseen warning']
    elif change == 'choice':
        latest['choices'] = [{'choice': 9}]
    else:
        latest['current_state']['status']['energy'] = 0
    web.delivered('ours', first, web.DELIVERED_OBSERVATIONS)
    calls = []
    async def tool(name, args):
        calls.append(name)
        return deepcopy(latest)
    monkeypatch.setattr(web, 'tool', tool)
    response = web_client.post('/api/games/ours/actions', headers={'x-console-token': web.TOKEN},
                               json={'choice': 7, 'observation_id': web.observation_id(first)})
    assert response.status_code == 409 and calls == ['observe']
    assert response.json()['detail']['observation'] == latest


def test_resume_uses_current_configured_database(web_client, tmp_path, monkeypatch):
    runtime = tmp_path / '.career_sim_runner/career_emu'
    output = runtime / 'outputs/team/run'
    output.mkdir(parents=True)
    (runtime / 'last_output_dir.txt').write_text(str(output))
    (runtime / 'last_drive_session.txt').write_text('drive')
    (runtime / 'active_install.json').write_text(json.dumps({'submission_dir': str(tmp_path / 'solution')}))
    configured = tmp_path / 'new-configured.sqlite3'
    monkeypatch.setattr(web, 'default_db_path', lambda: configured)
    seen = []
    def validate(*args):
        seen.append(args)
        return {'session_id': 'ours'}
    monkeypatch.setattr('career_sim_runner.harness.validate_resume', validate)
    assert web.resume_status()['available'] is True and seen[0][-1] == configured


def test_resume_rejects_changed_design_documents(tmp_path, monkeypatch):
    from career_sim_runner import harness
    monkeypatch.setattr(harness, 'environment_versions', lambda: {'engine': 'fixed'})
    source = tmp_path / 'solution'
    (source / 'skills/s').mkdir(parents=True)
    (source / 'manifest.json').write_text('{}')
    (source / 'design').mkdir()
    report = source / 'design/decision_report.md'
    report.write_text('before')
    output = tmp_path / 'out'
    create_manifest(output, source, 'drive', tmp_path / 'db')
    atomic_json(output / 'checkpoint.json', {'drive_session_id': 'drive', 'session_id': 'ours', 'stop_status': 'acknowledged'})
    report.write_text('after')
    with pytest.raises(ValueError, match='design content changed'):
        validate_resume(output, source, 'drive', tmp_path / 'db')


def test_score_recheck_preserves_original_report_and_is_not_an_extra_run(tmp_path, monkeypatch):
    from career_sim_runner import cli
    original = tmp_path / 'score_report.json'
    original.write_text(json.dumps({'session_id': 'ours', 'drive_session_id': 'drive', 'token_usage': {},
                                   'ending_score': END}), encoding='utf-8')
    old = original.read_bytes()
    events = write_events(tmp_path, [event({'session_id': 'ours', 'ending_score': END})])
    events.rename(tmp_path / 'events-test.jsonl')
    monkeypatch.setattr(cli, 'ensure_runtime_dirs', lambda: None)
    monkeypatch.setattr(cli, 'load_active_install', lambda: SimpleNamespace(
        submission_name='team', submission_dir='source', skill_name='decision'))
    monkeypatch.setattr(cli, 'load_last_output_dir', lambda: tmp_path)
    monkeypatch.setattr(cli.sys, 'argv', ['career-sim-runner', 'score'])
    assert cli.main() == 0
    assert original.read_bytes() == old
    assert json.loads((tmp_path / 'score_recheck_public.json').read_text())['ending_score'] == END
    assert len(list(tmp_path.rglob('score_report.json'))) == 1
