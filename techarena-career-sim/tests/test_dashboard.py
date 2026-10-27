"""HTTP contracts: local access, secrets, stale actions and job preconditions."""
import importlib.util
from pathlib import Path
import pytest
from fastapi.testclient import TestClient

spec = importlib.util.spec_from_file_location('career_dashboard', Path(__file__).parents[1] / 'dashboard/server.py')
server = importlib.util.module_from_spec(spec)
spec.loader.exec_module(server)


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(server, 'ROOT', tmp_path)
    monkeypatch.setattr(server, 'DATA', tmp_path / '.career_sim_runner/dashboard')
    monkeypatch.setattr(server, 'JOBS', {})
    monkeypatch.setattr(server, 'SESSIONS', {'ours'})
    monkeypatch.setattr(server, 'DELIVERED_OBSERVATIONS', {})
    # No lifespan needed for mocked public tool calls.
    return TestClient(server.app)


def test_reject_cross_site_and_untrusted_host(client):
    assert client.post('/api/games', headers={'origin': 'https://elsewhere.example'}).status_code == 403
    assert client.get('/', headers={'host': 'evil.example'}).status_code == 403
    assert client.post('/api/games').status_code == 403


def test_secret_not_returned_and_blank_key_preserved(client, tmp_path):
    (tmp_path / '.env').write_text('API_KEY="private-value"\nOTHER=yes\n', encoding='utf-8')
    response = client.post('/api/settings', headers={'x-console-token': server.TOKEN},
                           json={'api_base': 'https://example.com/v1', 'model': 'model', 'api_key': ''})
    assert response.status_code == 200
    assert 'private-value' not in response.text
    assert server.env_values()['API_KEY'] == 'private-value'
    assert server.env_values()['OTHER'] == 'yes'


def test_reject_missing_key_before_agent_launch(client):
    response = client.post('/api/jobs', headers={'x-console-token': server.TOKEN},
                           json={'kind': 'agent', 'confirm_install': True})
    assert response.status_code == 400
    assert server.JOBS == {}


def test_stale_choice_never_calls_take_action(client, monkeypatch):
    calls = []
    async def tool(name, args):
        calls.append(name)
        return {'choices': [{'choice': 7}]}
    monkeypatch.setattr(server, 'tool', tool)
    response = client.post('/api/games/ours/actions', headers={'x-console-token': server.TOKEN},
                           json={'choice': 7, 'observation_id': 'old'})
    assert response.status_code == 409
    assert calls == ['observe']


def test_valid_action_uses_public_tools(client, monkeypatch):
    calls = []
    observation = {'choices': [{'choice': 7}]}
    async def tool(name, args):
        calls.append((name, args))
        return {'success': True} if name == 'take_action' else observation
    monkeypatch.setattr(server, 'tool', tool)
    response = client.post('/api/games/ours/actions', headers={'x-console-token': server.TOKEN},
                           json={'choice': 7, 'observation_id': server.observation_id(observation)})
    assert response.status_code == 200
    assert [name for name, _ in calls] == ['observe', 'take_action', 'observe']


def test_unknown_session_and_command(client):
    assert client.get('/api/games/other').status_code == 404
    assert client.post('/api/jobs', headers={'x-console-token': server.TOKEN}, json={'kind': 'arbitrary'}).status_code == 400


@pytest.mark.parametrize('old_status', ['running', 'stopping'])
def test_orphaned_job_exposes_uncertain_status_and_actual_checkpoint(client, old_status):
    import json
    job_id = 'a' * 32
    path = server.DATA / 'jobs' / (job_id + '.json')
    path.parent.mkdir(parents=True)
    original = json.dumps({'id': job_id, 'kind': 'agent', 'status': old_status, 'log': ''})
    path.write_text(original, encoding='utf-8')
    control = server.DATA / 'controls' / job_id
    control.mkdir(parents=True)
    (control / 'progress.json').write_text(json.dumps({'last_month': 26, 'status': 'waiting_model'}))
    item = client.get('/api/jobs').json()['jobs'][0]
    assert item['status'] == 'needs_attention'
    assert item['progress']['last_month'] == 26 and 'state_notice' in item
    assert path.read_text(encoding='utf-8') == original


def test_owned_running_job_is_not_mislabelled_as_orphan(client):
    server.JOBS['ours'] = {'id': 'ours', 'kind': 'agent', 'status': 'running', 'log': ''}
    item = client.get('/api/jobs').json()['jobs'][0]
    assert item['status'] == 'running' and 'state_notice' not in item


def test_finished_elimination_remains_official_result(client):
    import json
    path = server.DATA / 'jobs/ended.json'
    path.parent.mkdir(parents=True)
    result = {'id': 'ended', 'kind': 'agent', 'status': 'passed',
              'progress': {'ending_score': {'outcome': 'eliminated', 'quantitative_score': 22.37}}}
    path.write_text(json.dumps(result), encoding='utf-8')
    item = client.get('/api/jobs').json()['jobs'][0]
    assert item['progress']['ending_score']['outcome'] == 'eliminated'
    assert 'state_notice' not in item



def test_scoring_rules_do_not_self_award_quality_or_total(client):
    result = client.get('/api/scoring').json()
    assert result['rules']['automated_weights'] == {'live_play': .8, 'skill_quality': .1, 'token_efficiency': .1}
    assert result['skill_quality_score'] is None and result['official_version_score'] is None


def test_report_reference_preserves_original_and_counts_cached_tokens(client, tmp_path):
    import json
    path = tmp_path / '.career_sim_runner/career_emu/outputs/team/run/score_report.json'
    path.parent.mkdir(parents=True)
    payload = {'ending_score': {'quantitative_score': 70, 'competition_partial_score': 49, 'survival_months': 48},
               'token_usage': {'total_tokens': 48000000, 'cache_tokens': 47000000}}
    path.write_text(json.dumps(payload), encoding='utf-8')
    original = path.read_bytes()
    item = client.get('/api/reports').json()['reports'][0]
    assert item['scoring_reference']['quantitative_score'] == 70
    assert item['scoring_reference']['token_efficiency_score'] == 80
    assert item['scoring_reference']['automated_version_score'] is None
    assert item['ending_score'] == payload['ending_score'] and path.read_bytes() == original
