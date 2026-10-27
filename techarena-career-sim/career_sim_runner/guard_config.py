"""Local guard configuration and reproducible runtime identity (no secret output)."""
from __future__ import annotations

import hashlib
import os
from pathlib import Path
import sys

from ruamel.yaml import YAML

from career_sim_runner.paths import jiuwenswarm_config_path, repo_root

RUNTIME_FILES = ('execution_guard.py', 'guarded_mcp.py', 'guard_config.py', 'decision_review.py',
                 'harness.py', 'headless_play.py', 'ws_client.py')

BUNDLED_RUNTIME_FILES = ('strategy_candidates/legacy-v9.1-before-score-standard-20261026/skills/decision/scripts/decision_core.py',)


def bundled_runtime_sources():
    # Source location is independent of per-run DB/config overrides.
    root = Path(__file__).resolve().parents[1]
    return {name: root / name for name in BUNDLED_RUNTIME_FILES}


def implementation_digest():
    digest = hashlib.sha256()
    for name in RUNTIME_FILES:
        digest.update(name.encode())
        digest.update((Path(__file__).parent / name).read_bytes())
    for name, path in bundled_runtime_sources().items():
        digest.update(name.encode())
        digest.update(path.read_bytes())
    return digest.hexdigest()


def wrap_entry(entry):
    if os.getenv('CAREER_EXECUTION_GUARD', '0') != '1':
        return entry
    result = {**entry, 'env': dict(entry.get('env') or {})}
    result['env'].update(PYTHONUTF8='1', PYTHONUNBUFFERED='1')
    db = str(result['env']['CAREER_EMULATOR_DB'])
    namespace = hashlib.sha256(str(Path(db).resolve()).encode()).hexdigest()[:16]
    directory = repo_root() / '.career_sim_runner/execution_guard' / namespace
    args = entry.get('args') or []
    if 'career_sim_runner.guarded_mcp' in args and '--engine-command' in args:
        engine = Path(args[args.index('--engine-command') + 1])
    else:
        engine = Path(entry['cwd']) / ('career-emulator-engine-mcp.exe' if os.name == 'nt' else 'career-emulator-engine-mcp')
    if not engine.is_file():
        raise RuntimeError('Official MCP executable is missing')
    result.update(command=sys.executable, args=['-m', 'career_sim_runner.guarded_mcp',
                  '--engine-command', str(engine), '--guard-directory', str(directory),
                  '--runtime-revision', implementation_digest()], cwd=str(repo_root()))
    return result


def profile(config_path=None):
    path = Path(config_path) if config_path is not None else jiuwenswarm_config_path()
    if not path.is_file():
        return {'enabled': False}
    with path.open(encoding='utf-8') as f:
        data = YAML(typ='safe').load(f) or {}
    entries = data.get('mcp', {}).get('servers', [])
    enabled = any(e.get('name') == 'career-emulator-engine' and e.get('enabled', True)
                  and 'career_sim_runner.guarded_mcp' in e.get('args', []) for e in entries)
    if not enabled:
        return {'enabled': False}
    return {'enabled': True, 'version': 'execution-guard-1', 'implementation_sha256': implementation_digest(),
            'scope': 'local_mcp_boundary', 'cloud_deployment_verified': False,
            'decision_contract': 'quarterly-review-1', 'skill_code': 'submitted-decision-core-1'}
