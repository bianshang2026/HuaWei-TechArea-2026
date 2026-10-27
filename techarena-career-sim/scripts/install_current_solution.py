"""Install and verify the current policy, then reload config without a model request."""
import asyncio
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ['PATH'] = str(Path(sys.executable).parent) + os.pathsep + os.environ.get('PATH', '')


def main():
    import portalocker
    from career_sim_runner.harness import atomic_json
    from career_sim_runner.install import install_submission
    from career_sim_runner.installed_policy import verify_installed_submission
    from career_sim_runner.paths import default_db_path
    from career_sim_runner.setup import resolve_instance_ws_url
    from career_sim_runner.ws_client import reload_agent_config
    with portalocker.Lock(default_db_path().parent / 'agent-run.lock', timeout=0):
        record = install_submission(ROOT / 'solution')
        verify_installed_submission(record)
        reloaded = asyncio.run(reload_agent_config(resolve_instance_ws_url()))
        if not reloaded:
            raise RuntimeError('Configuration reload was not acknowledged; no model request was sent')
        proof = verify_installed_submission(record)
        result = {**proof, 'reloaded': True, 'backup': record.manifest.get('local_install_backup'), 'model_calls': 0}
        atomic_json(ROOT / '.career_sim_runner/dashboard/current_install_verification.json', result)
        print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
