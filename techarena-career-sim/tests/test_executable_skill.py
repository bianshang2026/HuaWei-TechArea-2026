"""Preserve regression coverage of the archived v9.1 controller; not current policy enforcement."""
from copy import deepcopy
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys

import pytest

from career_sim_runner import decision_review, guard_config
from career_sim_runner.harness import create_manifest

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / 'strategy_candidates/legacy-v9.1-before-score-standard-20261026/skills/decision/scripts'
spec = importlib.util.spec_from_file_location('portable_career_controller', SCRIPTS / 'controller.py')
controller = importlib.util.module_from_spec(spec)
spec.loader.exec_module(controller)
fixture_spec = importlib.util.spec_from_file_location('portable_public_fixture', Path(__file__).with_name('test_execution_guard.py'))
fixture = importlib.util.module_from_spec(fixture_spec)
fixture_spec.loader.exec_module(fixture)


def observed():
    obs = fixture.observation()
    result = controller.process({'observation': obs})
    return obs, result['state']


def transition():
    obs, state = observed()
    after = deepcopy(obs)
    after['current_state']['status']['skill'] += 1
    after['current_state']['status']['energy'] -= 2
    notes = json.dumps({'goal': 'promotion', 'reason': 'probe:skill', 'alternative': 1,
                        'why': 'Test capability growth against preparation.'})
    return {'operation': 'transition', 'state': state, 'observation': obs, 'after': after,
            'arguments': {'session_id': 's', 'choice': 5, 'notes': notes},
            'official_result': {'success': True}, 'sequence': 1}


def test_legacy_proxy_executes_exact_archived_core():
    assert Path(decision_review.assess.__code__.co_filename).resolve() == (SCRIPTS / 'decision_core.py').resolve()
    assert Path(decision_review.context.__code__.co_filename).resolve() == (SCRIPTS / 'decision_core.py').resolve()


def test_portable_cli_runs_without_repository_site_packages_or_api(tmp_path):
    isolated = tmp_path / 'moved skill'
    shutil.copytree(SCRIPTS, isolated, ignore=shutil.ignore_patterns('__pycache__'))
    obs, _ = observed()
    run = subprocess.run([sys.executable, '-I', '-S', '-X', 'utf8', str(isolated / 'controller.py')],
                         cwd=tmp_path, input=json.dumps({'observation': obs}),
                         capture_output=True, text=True, encoding='utf-8', timeout=10)
    assert run.returncode == 0, run.stderr
    result = json.loads(run.stdout)
    assert result['decision_support']['contract'] == 'quarterly-review-1'
    assert result['official_action_executed'] is False
    assert not (tmp_path / 'career_sim_runner').exists()


def test_candidate_checks_do_not_claim_execution_or_raw_number_reason():
    obs, state = observed()
    notes = json.dumps({'goal': 'promotion', 'reason': 'smallest_raw_number', 'alternative': 1, 'why': 'Wrong evidence.'})
    result = controller.process({'observation': obs, 'state': state,
                                 'proposals': [{'session_id': 's', 'choice': 5, 'notes': notes},
                                               {'session_id': 's', 'choice': True}]})
    assert [p['code'] for p in result['proposals']] == ['unsupported_decision_reason', 'choice_type']
    assert result['state']['actions_accepted'] == 0 and not result['official_action_executed']


def test_transition_replay_does_not_duplicate_actual_gain():
    request = transition()
    untouched = deepcopy(request)
    result = controller.process(request)
    assert request == untouched
    assert result['state']['development_results'][0]['changes']['skill'] == 1
    request['state'] = result['state']
    again = controller.process(request)
    assert again['duplicate_transition'] and not again['transition_recorded']
    assert again['state'] == result['state'] and result['state']['actions_accepted'] == 1


@pytest.mark.parametrize('official_result', [{}, {'success': False}, {'success': 'true'}])
def test_ambiguous_or_failed_action_cannot_be_recorded_as_success(official_result):
    request = transition()
    request['official_result'] = official_result
    original = deepcopy(request['state'])
    with pytest.raises(ValueError, match='explicit successful'):
        controller.process(request)
    assert request['state'] == original


@pytest.mark.parametrize('sequence', [True, 0, 2])
def test_transition_sequence_rejects_bad_or_skipped_receipt(sequence):
    request = transition()
    request['sequence'] = sequence
    with pytest.raises(ValueError):
        controller.process(request)


@pytest.mark.parametrize('where', ['state', 'after', 'arguments'])
def test_no_cross_session_memory(where):
    request = transition()
    target = request[where]
    if where == 'after':
        target = target['current_state']
    target['session_id'] = 'other'
    with pytest.raises(ValueError, match='session'):
        controller.process(request)


def test_stale_before_observation_cannot_attribute_a_transition():
    request = transition()
    request['observation']['current_state']['status']['output'] += 1
    with pytest.raises(ValueError, match='before-state'):
        controller.process(request)


def test_cross_month_change_is_confounded_and_role_change_invalidates():
    request = transition()
    request['after']['current_state']['time']['current_month'] = 16
    result = controller.process(request)
    assert result['state']['last_decision_review']['confounded']
    assert not result['state']['development_results'][0]['same_phase_time']
    request = {'observation': deepcopy(request['after']), 'state': result['state']}
    request['observation']['current_state']['status']['level'] = 'L2'
    assert controller.process(request)['state']['development_results'] == []


def test_accepted_story_or_noncompliant_note_still_records_actual_action():
    request = transition()
    request['arguments']['notes'] = 'Actual official acceptance; unsupported quarterly format.'
    result = controller.process(request)
    assert result['transition_recorded'] and result['state']['actions_accepted'] == 1
    assert 'last_decision_review' not in result['state']


def test_memory_cannot_rewind_month():
    obs, state = observed()
    obs['current_state']['time']['current_month'] = 14
    with pytest.raises(ValueError, match='rewind'):
        controller.process({'observation': obs, 'state': state})


def test_actual_bundled_source_is_snapshotted_and_changes_runtime_digest(tmp_path, monkeypatch):
    source = tmp_path / 'solution'
    (source / 'skills/s').mkdir(parents=True)
    (source / 'manifest.json').write_text('{"team":"fixture"}')
    monkeypatch.setattr(guard_config, 'profile', lambda: {'enabled': True})
    data = create_manifest(tmp_path / 'output', source, 'fixture', tmp_path / 'db')
    name = guard_config.BUNDLED_RUNTIME_FILES[0]
    captured = tmp_path / 'output/runtime_snapshot' / name
    assert data['bundled_runtime_snapshot_files'][name] == hashlib.sha256(captured.read_bytes()).hexdigest()
    assert captured.read_bytes() == (ROOT / name).read_bytes()
    first = guard_config.implementation_digest()
    changed = tmp_path / 'different.py'
    changed.write_text('# changed core')
    monkeypatch.setattr(guard_config, 'bundled_runtime_sources', lambda: {name: changed})
    assert guard_config.implementation_digest() != first


@pytest.mark.parametrize('malformed', ['invalid-json', 'bad_state', 'bad_observation', 'bad_proposals'])
def test_invalid_cli_request_fails_explicitly_without_state(tmp_path, malformed):
    obs, _ = observed()
    payloads = {'invalid-json': 'invalid-json',
                'bad_state': json.dumps({'observation': obs, 'state': 'wrong-type'}),
                'bad_observation': json.dumps({'observation': 12}),
                'bad_proposals': json.dumps({'observation': obs, 'proposals': 'wrong-type'})}
    run = subprocess.run([sys.executable, '-I', '-S', '-X', 'utf8', str(SCRIPTS / 'controller.py')],
                         cwd=tmp_path, input=payloads[malformed], capture_output=True, text=True, encoding='utf-8', timeout=10)
    assert run.returncode == 2
    result = json.loads(run.stdout)
    assert 'error' in result and 'state' not in result and not result['official_action_executed']
