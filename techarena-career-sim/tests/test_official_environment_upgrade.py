"""Protect original-MCP defaults and current official validation boundaries."""
import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def load(name, relative):
    spec = importlib.util.spec_from_file_location(name, ROOT / relative)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_validator_reference_cannot_escape_managed_checkout(tmp_path):
    wrapper = load('official_validator_wrapper', 'scripts/validate_current_official.py')
    reference = tmp_path / '.career_sim_runner/official_reference'
    reference.mkdir(parents=True)
    (reference / 'active.json').write_text(json.dumps({'path': str(tmp_path / 'outside')}))
    with pytest.raises(ValueError, match='managed directory'):
        wrapper.official_checkout(tmp_path)


def test_dashboard_validation_uses_final_submission_only():
    server = load('official_dashboard_command', 'dashboard/server.py')
    command = server.COMMANDS['validate']
    assert command == ['scripts/validate_current_official.py', '--submission', 'solution']


def test_old_run_database_is_not_the_default():
    from career_sim_runner.paths import default_db_path
    assert default_db_path().name == 'career_emulator_20261026.sqlite3'


def test_preparation_keeps_official_dev_split_and_fixed_versions():
    prep = load('official_preparation_pins', 'scripts/prepare_official.py')
    commands = prep.commands()
    assert 'career-emulator-engine[mcp]==1.0.6' in commands[0]
    assert 'career-emulator-techarena==1.0.8' in commands[0]
    assert commands[1][-2:] == ['--split', 'dev']



def test_fresh_clone_uses_pinned_vendored_validator(tmp_path):
    import importlib.util
    from pathlib import Path
    script = Path(__file__).resolve().parents[1] / 'scripts/validate_current_official.py'
    spec = importlib.util.spec_from_file_location('portable_validator_fallback', script)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    checkout = tmp_path / 'vendor/official_runner/00b084a88732d81e595db88b26dde90d44e72d87'
    (checkout / 'career_sim_runner').mkdir(parents=True)
    (checkout / 'career_sim_runner/validate.py').write_text('')
    assert module.official_checkout(tmp_path) == checkout.resolve()
