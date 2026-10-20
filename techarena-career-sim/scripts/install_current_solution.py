"""Back up the named instance, install the current skills and reload without chat."""
import asyncio
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ['PATH'] = str(Path(sys.executable).parent) + os.pathsep + os.environ.get('PATH', '')


def main():
    from career_sim_runner.install import install_submission
    from career_sim_runner.paths import instance_root, jiuwenswarm_skills_dir
    from career_sim_runner.ws_client import reload_agent_config
    from career_sim_runner.setup import resolve_instance_ws_url
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    backup = ROOT / '.career_sim_runner/dashboard/instance_backups' / ('load-' + stamp)
    shutil.copytree(instance_root(), backup)
    record = install_submission(ROOT / 'solution')
    checks = []
    for source in sorted((ROOT / 'solution/skills').rglob('*')):
        if source.is_file() and '__pycache__' not in source.parts and source.suffix != '.pyc':
            relative = source.relative_to(ROOT / 'solution/skills')
            target = jiuwenswarm_skills_dir() / relative
            matched = target.is_file() and hashlib.sha256(source.read_bytes()).digest() == hashlib.sha256(target.read_bytes()).digest()
            checks.append({'file': str(relative), 'matches': matched})
    reloaded = asyncio.run(reload_agent_config(resolve_instance_ws_url()))
    result = {'installed': record.manifest['participant_skill_names'], 'files': checks, 'reloaded': reloaded,
              'backup': str(backup), 'model_calls': 0}
    destination = ROOT / '.career_sim_runner/dashboard/current_install_verification.json'
    destination.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(result,ensure_ascii=False,indent=2))
    if not reloaded or not checks or not all(c['matches'] for c in checks):
        raise RuntimeError('Installation or reload verification failed')


if __name__ == '__main__':
    main()
