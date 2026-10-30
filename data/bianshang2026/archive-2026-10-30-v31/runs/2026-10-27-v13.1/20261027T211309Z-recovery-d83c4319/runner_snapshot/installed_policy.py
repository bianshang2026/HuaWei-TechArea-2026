"""Verify participant-owned installed files and identity before model execution."""
import hashlib
from pathlib import Path

from career_sim_runner.harness import strategy_digest
from career_sim_runner.paths import jiuwenswarm_data_dir
from career_sim_runner.skill_contract import list_bundle_skill_ids, load_manifest, validate_manifest
from career_sim_runner.utils import normalize_text


def identity_content(participant_skill_names, manifest):
    template = (Path(__file__).parent / 'prompts/identity.md').read_text(encoding='utf-8')
    skills_text = '- ' + '\n- '.join(normalize_text(str(name)) for name in participant_skill_names)
    instruction = str(manifest.get('instruction') or '').strip()
    return template.format(participant_skills=skills_text,
                           instruction=normalize_text(instruction) if instruction else '(no extra strategy instructions provided)')


def _files(root):
    return {path.relative_to(root).as_posix(): path for path in root.rglob('*')
            if path.is_file() and '__pycache__' not in path.parts and path.suffix != '.pyc'
            and not (path.parent == root and path.name == 'skills_state.json')}


def verify_installed_submission(record):
    source = Path(record.submission_dir).resolve()
    installed = Path(record.skill_dir).resolve()
    current = load_manifest(source)
    errors = validate_manifest(current)
    if errors:
        raise ValueError('; '.join(errors))
    if any(record.manifest.get(key) != value for key, value in current.items()):
        raise ValueError('Installed manifest differs from current source; load the current submission first')
    expected, actual = _files(source / 'skills'), _files(installed)
    if not expected or set(expected) != set(actual):
        raise ValueError('Installed Skill file set differs from current source')
    for name, path in expected.items():
        if hashlib.sha256(path.read_bytes()).digest() != hashlib.sha256(actual[name].read_bytes()).digest():
            raise ValueError('Installed Skill content differs from source: ' + name)
    identity = jiuwenswarm_data_dir() / 'agent/workspace/IDENTITY.md'
    expected_identity = identity_content(list_bundle_skill_ids(source), current)
    if not identity.is_file() or identity.read_text(encoding='utf-8') != expected_identity:
        raise ValueError('Installed IDENTITY.md differs from the current manifest')
    return {'verified': True, 'design_name': current.get('name') or current.get('team'),
            'strategy_digest': strategy_digest(source), 'files_verified': len(expected),
            'identity_verified': True, 'model_calls': 0}
