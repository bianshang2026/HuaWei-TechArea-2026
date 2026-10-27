"""Public-rule arithmetic, provenance and missing-data checks; no simulator internals."""
from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import subprocess
import sys

import pytest

from career_sim_runner.competition_scoring import aggregate_version, run_components


@pytest.mark.parametrize('per_month,expected', [(1, 100), (500_000, 100), (1_750_000, 50),
                                              (3_000_000, 0), (4_000_000, 0)])
def test_efficiency_boundaries(per_month, expected):
    value = run_components({'quantitative_score': 70, 'survival_months': 48}, {'total_tokens': per_month * 48})
    assert value['token_efficiency_score'] == expected
    assert value['automated_version_score'] is None and not value['official_score_claimed']


@pytest.mark.parametrize('months,expected', [(24, 50), (47, 50), (48, 100)])
def test_early_exit_cap_uses_survived_months(months, expected):
    assert run_components({'survival_months': months}, {'total_tokens': months * 100})['token_efficiency_score'] == expected


@pytest.mark.parametrize('usage', [None, {}, {'total_tokens': 0}, {'total_tokens': -1},
                                    {'total_tokens': True}, {'total_tokens': float('nan')}])
def test_missing_or_invalid_usage_is_not_free(usage):
    result = run_components({'survival_months': 48}, usage)
    assert result['token_efficiency_score'] == 0 and not result['usage_available']
    assert result['tokens_per_month'] is None


def test_cached_input_is_included_in_total_without_double_counting():
    usage = {'total_tokens': 48_000_000, 'cache_tokens': 47_000_000, 'input_tokens': 47_500_000, 'output_tokens': 500_000}
    result = run_components({'survival_months': 48}, usage)
    assert result['tokens_per_month'] == 1_000_000 and result['token_efficiency_score'] == 80


def cohort():
    manifest = {'strategy_digest': 'design-a', 'submission_artifact_digest': 'artifact-a', 'model': 'official-model',
                'environment': {'python': '3.11.9', 'packages': {'career-emulator-engine': '1.0.6',
                    'career-emulator-techarena': '1.0.8', 'jiuwenswarm': '0.2.4b3', 'fastmcp': '2.14.7'}},
                'execution_guard': {'enabled': False}}
    return [{'id': str(index), 'manifest': deepcopy(manifest),
             'ending_score': {'quantitative_score': score, 'competition_partial_score': score * .7,
                              'survival_months': 48, 'completed': True},
             'token_usage': {'total_tokens': 48_000_000}} for index, score in enumerate((60, 70, 80))]


def test_full_quantitative_mean_weights_once_and_quality_unknown():
    runs = cohort()
    untouched = deepcopy(runs)
    result = aggregate_version(runs)
    assert result['live_play_mean'] == 70 and result['token_efficiency_mean'] == 80
    assert result['known_weighted_contribution'] == 64
    assert result['automated_version_estimate'] is None and result['skill_quality_score'] is None
    assert runs == untouched
    assert aggregate_version(runs, skill_quality_score=90)['automated_version_estimate'] == 73


@pytest.mark.parametrize('field', ['strategy_digest', 'submission_artifact_digest', 'model', 'environment', 'execution_guard'])
def test_unknown_or_mixed_versions_rejected(field):
    runs = cohort()
    runs[1]['manifest'].pop(field)
    with pytest.raises(ValueError, match='must match'):
        aggregate_version(runs)


def test_mixed_engine_and_duplicate_runs_rejected():
    runs = cohort()
    runs[1]['manifest']['environment']['packages']['career-emulator-engine'] = '1.0.5'
    with pytest.raises(ValueError, match='must match'):
        aggregate_version(runs)
    runs = cohort()
    runs[1]['id'] = runs[0]['id']
    with pytest.raises(ValueError, match='distinct'):
        aggregate_version(runs)


def test_interruption_and_single_game_do_not_create_version_total():
    runs = cohort()
    with pytest.raises(ValueError, match='Exactly three'):
        aggregate_version(runs[:1])
    runs[1]['ending_score'] = None
    with pytest.raises(ValueError, match='actual ending'):
        aggregate_version(runs)


def test_eliminated_run_still_counts_in_average():
    runs = cohort()
    runs[0]['ending_score'].update(survival_months=8, completed=False, outcome='eliminated')
    assert aggregate_version(runs)['token_efficiency_mean'] == pytest.approx(160 / 3)


def test_document_edit_changes_artifact_identity_not_only_policy_hash(tmp_path):
    from career_sim_runner.harness import strategy_digest, submission_artifact_digest
    (tmp_path / 'skills').mkdir()
    (tmp_path / 'manifest.json').write_text('{}')
    (tmp_path / 'design').mkdir()
    report = tmp_path / 'design/decision_report.md'
    report.write_text('First design')
    first_artifact, first_policy = submission_artifact_digest(tmp_path), strategy_digest(tmp_path)
    report.write_text('Revised design')
    assert submission_artifact_digest(tmp_path) != first_artifact
    assert strategy_digest(tmp_path) == first_policy


@pytest.mark.parametrize('months', [None, 0, True, 2.5, 49])
def test_missing_or_invalid_survival_length_is_not_efficiency_credit(months):
    result = run_components({'survival_months': months}, {'total_tokens': 100})
    assert result['tokens_per_month'] is None and result['token_efficiency_score'] == 0


HELPER = Path(__file__).resolve().parents[1] / 'solution/skills/decision/scripts/compare_public.py'
spec = importlib.util.spec_from_file_location('public_change_comparison', HELPER)
helper = importlib.util.module_from_spec(spec)
spec.loader.exec_module(helper)


def observations():
    before = {'current_state': {'session_id': 'one', 'time': {'current_month': 5},
                               'status': {'level': 'L1', 'output': 2, 'wealth': 9}}}
    after = deepcopy(before)
    after['current_state']['status']['output'] += 1
    return {'before': before, 'after': after}


def test_public_helper_compares_net_changes_without_claiming_execution():
    payload = observations()
    original = deepcopy(payload)
    result = helper.compare(payload)
    assert result['net_changes'] == {'output': 1, 'wealth': 0}
    assert not result['official_action_executed'] and not result['month_changed']
    assert payload == original
    payload['after']['current_state']['time']['current_month'] = 6
    assert helper.compare(payload)['month_changed']


@pytest.mark.parametrize('field,value', [('session_id', 'other'), ('time', {'current_month': 4})])
def test_helper_rejects_cross_session_or_reversed_time(field, value):
    payload = observations()
    payload['after']['current_state'][field] = value
    with pytest.raises(ValueError):
        helper.compare(payload)


def test_helper_runs_isolated_without_site_packages_or_files(tmp_path):
    result = subprocess.run([sys.executable, '-I', '-S', str(HELPER)], cwd=tmp_path,
                            input=json.dumps(observations()), capture_output=True, text=True, timeout=10)
    assert result.returncode == 0 and json.loads(result.stdout)['net_changes']['output'] == 1
    assert list(tmp_path.iterdir()) == []
