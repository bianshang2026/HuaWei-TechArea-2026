"""Install a participant submission into JiuwenSwarm's skill workspace."""

import json
import os
import shutil
from itertools import chain
from pathlib import Path
from typing import Any

from career_sim_runner.constants import MEMORY_MD_CONTENT, SUBMISSION_MODE_SKILL_BUNDLE
from career_sim_runner.models import InstallRecord
from career_sim_runner.paths import (
    active_install_path,
    ensure_runtime_dirs,
    jiuwenswarm_data_dir,
    jiuwenswarm_skills_dir,
    jiuwenswarm_skills_state_path,
)
from career_sim_runner.setup import ensure_instance_initialized
from career_sim_runner.paths import repo_root
from career_sim_runner.skill_contract import (
    list_bundle_skill_ids,
    load_manifest,
    resolve_skills_root,
    validate_submission_contract,
)
from career_sim_runner.installed_policy import identity_content, verify_installed_submission


def install_submission(
    submission_dir: Path,
    skills_dir: Path | None = None,
) -> InstallRecord:
    """Install a participant submission into JiuwenSwarm."""
    ensure_runtime_dirs()
    ensure_instance_initialized()
    root = resolve_skills_root(submission_dir)
    details = validate_submission_contract(root)
    mode = str(details["submission_mode"])
    manifest = load_manifest(root)
    label = str(details["submission_name"])
    resolved_skills_dir = skills_dir or jiuwenswarm_skills_dir()

    # Preserve the real instance before the official installer resets its workspace.
    install_backup = None
    if resolved_skills_dir.resolve() == jiuwenswarm_skills_dir().resolve():
        from datetime import datetime, timezone
        import uuid
        agent = (jiuwenswarm_data_dir() / 'agent').resolve()
        if not resolved_skills_dir.resolve().is_relative_to(agent):
            raise RuntimeError('Skills reset path must stay inside the named agent workspace')
        if agent.is_dir():
            install_backup = (repo_root() / '.career_sim_runner/dashboard/instance_backups' /
                              ('verified-install-' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ') + '-' + uuid.uuid4().hex[:8])).resolve()
            if not install_backup.is_relative_to(repo_root().resolve() / '.career_sim_runner/dashboard/instance_backups'):
                raise RuntimeError('Instance backup path is outside the managed backup directory')
            shutil.copytree(agent, install_backup, ignore=shutil.ignore_patterns('.env', '.env.*'))

    # Clean up
    todo_dir = resolved_skills_dir.with_name("todo")
    hist_dir = resolved_skills_dir.with_name(".agent_history")
    session_dir = resolved_skills_dir.parent.with_name("sessions")
    mem_dir = resolved_skills_dir.with_name("memory")
    for file in chain(
        todo_dir.glob("*"), hist_dir.glob("*"), session_dir.glob("*"), mem_dir.glob("*.md")
    ):
        allowed_roots = (todo_dir.resolve(), hist_dir.resolve(), session_dir.resolve(), mem_dir.resolve())
        if not any(file.resolve().is_relative_to(root) for root in allowed_roots):
            raise RuntimeError('Cleanup target resolves outside the selected agent directories')
        if file.is_file():
            os.remove(file)
        elif file.is_dir():
            shutil.rmtree(file)
    (mem_dir / "MEMORY.md").write_text(MEMORY_MD_CONTENT)

    _reset_skills_workspace(resolved_skills_dir)
    if mode != SUBMISSION_MODE_SKILL_BUNDLE:
        msg = f"Unsupported submission mode: {mode}"
        raise RuntimeError(msg)
    participant_skill_names = _install_skill_bundle(root, resolved_skills_dir)

    record = InstallRecord(
        submission_dir=str(root),
        submission_name=label,
        skill_dir=str(resolved_skills_dir),
        skill_name="submission-skills",
        manifest={
            **manifest,
            "submission_mode": mode,
            "participant_skill_names": participant_skill_names,
            "local_install_backup": str(install_backup) if install_backup else None,
        },
    )
    _write_skills_state(
        skills={
            name: resolved_skills_dir / name
            for name in participant_skill_names
            if (resolved_skills_dir / name).is_dir()
        }
    )
    _write_identity_md(participant_skill_names, manifest)
    verify_installed_submission(record)
    active_install_path().write_text(json.dumps(record.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8")
    return record


def load_active_install() -> InstallRecord | None:
    """Load the last installed participant submission, if any."""
    path = active_install_path()
    if not path.is_file():
        return None
    payload = json.loads(path.read_text(encoding="utf-8"))
    return InstallRecord(**payload)


def _reset_skills_workspace(skills_dir: Path) -> None:
    """Reset the named-instance skills workspace before each run."""
    skills_dir.mkdir(parents=True, exist_ok=True)
    for child in skills_dir.iterdir():
        if child.name == "skills_state.json":
            continue
        if not child.resolve().is_relative_to(skills_dir.resolve()):
            raise RuntimeError('Skill reset target resolves outside the selected workspace')
        if child.is_dir():
            shutil.rmtree(child)
        else:
            child.unlink()


def _write_skills_state(skills: dict[str, Path]) -> None:
    """Register installed local skills in skills_state.json."""
    state_path = jiuwenswarm_skills_state_path()
    state: dict[str, Any] = {"marketplaces": [], "installed_plugins": [], "local_skills": []}
    if state_path.is_file():
        state = json.loads(state_path.read_text(encoding="utf-8"))
    state.setdefault("marketplaces", [])
    state["installed_plugins"] = []
    state["local_skills"] = [
        {
            "name": skill_name,
            "origin": str(skill_dir),
            "source": "project",
            "enabled": True,
        }
        for skill_name, skill_dir in sorted(skills.items())
    ]
    state["skill_configs"] = {skill_name: {"enabled": True} for skill_name in skills}
    state_path.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")


def _install_skill_bundle(submission_root: Path, resolved_skills_dir: Path) -> list[str]:
    """Install the real ``SKILL.md`` bundle into JiuwenSwarm."""
    participant_skill_names = list_bundle_skill_ids(submission_root)
    for skill_name in participant_skill_names:
        shutil.copytree(submission_root / "skills" / skill_name, resolved_skills_dir / skill_name)
    return participant_skill_names


def _write_identity_md(participant_skill_names: list[str], manifest: dict[str, Any]) -> None:
    """Render and write IDENTITY.md to the agent workspace.

    The content persists in the system prompt on every model call via
    ContextAssembleRail, surviving context compression.
    """
    content = identity_content(participant_skill_names, manifest)
    dest = jiuwenswarm_data_dir() / "agent" / "workspace" / "IDENTITY.md"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(content, encoding="utf-8")
