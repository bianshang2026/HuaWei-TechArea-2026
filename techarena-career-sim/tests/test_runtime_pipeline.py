"""Official preparation must fail closed before any paid play command."""
import importlib.util
from pathlib import Path
import subprocess
import pytest

ROOT = Path(__file__).parents[1]


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_preparation_stops_on_first_failure(monkeypatch):
    prep = load('prepare_official_test', ROOT / 'scripts/prepare_official.py')
    monkeypatch.setattr(prep, 'assert_update_safe', lambda: None)
    calls = []
    def run(command, **kwargs):
        calls.append(command)
        raise subprocess.CalledProcessError(1, command)
    monkeypatch.setattr(prep.subprocess, 'run', run)
    with pytest.raises(subprocess.CalledProcessError):
        prep.main()
    assert len(calls) == 1
    assert 'pip' in calls[0] and '-U' not in calls[0]
    assert 'career-emulator-engine[mcp]==1.0.6' in calls[0]
    assert 'career-emulator-techarena==1.0.8' in calls[0]
    assert 'jiuwenswarm==0.2.4.beta3' in calls[0]


@pytest.mark.asyncio
async def test_failed_preparation_never_starts_paid_play(tmp_path, monkeypatch):
    server = load('dashboard_runtime_test', ROOT / 'dashboard/server.py')
    monkeypatch.setattr(server, 'DATA', tmp_path)
    monkeypatch.setattr(server, 'ROOT', tmp_path)
    monkeypatch.setattr(server.Path, 'home', lambda: tmp_path)
    calls = []
    class Output:
        async def read(self, size):
            return b''
    class Process:
        stdout = Output()
        async def wait(self):
            return 1
    async def start(*args, **kwargs):
        calls.append(args)
        return Process()
    monkeypatch.setattr(server.asyncio, 'create_subprocess_exec', start)
    job = {'id': 'dry-test', 'kind': 'agent', 'log': '', 'status': 'running', 'options': {'update_before_run': True}}
    await server.execute_job(job)
    assert len(calls) == 1
    assert calls[0][-1] == 'scripts/prepare_official.py'
    assert job['status'] == 'failed'


def test_backend_guard_prevents_any_package_mutation(monkeypatch):
    prep = load('prepare_official_guard_test', ROOT / 'scripts/prepare_official.py')
    class Connection:
        def __enter__(self):
            return self
        def __exit__(self, *args):
            pass
    monkeypatch.setattr(prep.socket, 'create_connection', lambda *a, **k: Connection())
    def forbidden(*args, **kwargs):
        raise AssertionError('pip must not start while backend is running')
    monkeypatch.setattr(prep.subprocess, 'run', forbidden)
    with pytest.raises(RuntimeError, match='JiuwenSwarm'):
        prep.main()


def test_live_play_does_not_default_to_mutating_running_environment():
    server = load('dashboard_safe_defaults', ROOT / 'dashboard/server.py')
    assert server.StartJob(kind='agent').update_before_run is False


@pytest.mark.asyncio
@pytest.mark.parametrize('kind', ['tests', 'smoke', 'validate', 'agent', 'resume'])
async def test_job_control_environment_only_reaches_live_agent(kind, tmp_path, monkeypatch):
    server = load('dashboard_environment_test', ROOT / 'dashboard/server.py')
    monkeypatch.setattr(server, 'DATA', tmp_path)
    monkeypatch.setattr(server, 'ROOT', tmp_path)
    monkeypatch.setattr(server.Path, 'home', lambda: tmp_path)
    monkeypatch.setenv('CAREER_RUN_CONTROL', 'external-control-directory')
    monkeypatch.setenv('CAREER_RUN_LIMITS', '{"max_actions":1}')
    captured = []
    class Output:
        async def read(self, size):
            return b''
    class Process:
        stdout = Output()
        async def wait(self):
            return 0
    async def start(*args, **kwargs):
        captured.append(kwargs['env'])
        return Process()
    monkeypatch.setattr(server.asyncio, 'create_subprocess_exec', start)
    job = {'id': 'isolated-env', 'kind': kind, 'log': '', 'status': 'running'}
    await server.execute_job(job)
    assert len(captured) == 1
    environment = captured[0]
    assert 'CAREER_RUN_LIMITS' not in environment
    if kind in ('agent', 'resume'):
        assert environment['CAREER_RUN_CONTROL'] == str(tmp_path / 'controls/isolated-env')
    else:
        assert 'CAREER_RUN_CONTROL' not in environment
