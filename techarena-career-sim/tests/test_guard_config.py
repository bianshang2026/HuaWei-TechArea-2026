import os

import pytest
from ruamel.yaml import YAML

from career_sim_runner import guard_config, setup
from career_sim_runner.harness import atomic_json, create_manifest, validate_resume


def test_wrapping_preserves_official_environment_and_opt_out(tmp_path, monkeypatch):
    engine=tmp_path/('career-emulator-engine-mcp.exe' if os.name=='nt' else 'career-emulator-engine-mcp')
    engine.write_text('fixture')
    monkeypatch.setattr(guard_config,'repo_root',lambda:tmp_path)
    monkeypatch.setenv('CAREER_EXECUTION_GUARD','1')
    entry={'name':'career-emulator-engine','command':'career-emulator-engine-mcp','cwd':str(tmp_path),
           'env':{'CAREER_EMULATOR_DB':str(tmp_path/'game.sqlite3'),'OTHER':'keep'}}
    wrapped=guard_config.wrap_entry(entry)
    assert 'career_sim_runner.guarded_mcp' in wrapped['args']
    assert wrapped['env']['OTHER']=='keep' and wrapped['env']['CAREER_EMULATOR_DB']==entry['env']['CAREER_EMULATOR_DB']
    assert entry['command']=='career-emulator-engine-mcp'
    assert guard_config.wrap_entry(wrapped)==wrapped
    monkeypatch.setenv('CAREER_EXECUTION_GUARD','0')
    assert guard_config.wrap_entry(entry)==entry


def test_setup_preserves_unrelated_mcp_servers(tmp_path,monkeypatch):
    engine=tmp_path/('career-emulator-engine-mcp.exe' if os.name=='nt' else 'career-emulator-engine-mcp')
    engine.write_text('fixture')
    config=tmp_path/'config.yaml'
    config.write_text('mcp:\n  servers:\n    - name: other-service\n      command: keep\n',encoding='utf-8')
    monkeypatch.setattr(setup,'ensure_instance_initialized',lambda:tmp_path)
    monkeypatch.setattr(setup,'ensure_instance_env_overlay',lambda:None)
    monkeypatch.setattr(setup,'jiuwenswarm_config_path',lambda:config)
    monkeypatch.setattr(setup,'tool_availability',lambda:{'path':str(tmp_path), 'career-emulator-engine-mcp':True})
    monkeypatch.setattr(guard_config,'repo_root',lambda:tmp_path)
    monkeypatch.delenv('CAREER_EXECUTION_GUARD', raising=False)
    setup.ensure_instance_configured()
    data=YAML(typ='safe').load(config.read_text(encoding='utf-8'))
    assert data['mcp']['servers'][0]['command']=='keep'
    assert data['mcp']['servers'][1]['command']=='career-emulator-engine-mcp'
    assert data['mcp']['servers'][1]['args']==['--update','skip']


def test_resume_refuses_changed_execution_boundary(tmp_path,monkeypatch):
    source=tmp_path/'solution'
    (source/'skills/s').mkdir(parents=True)
    (source/'manifest.json').write_text('{"team":"fixture"}')
    (source/'skills/s/SKILL.md').write_text('fixture')
    out=tmp_path/'output'
    out.mkdir()
    monkeypatch.setattr(guard_config,'profile',lambda:{'enabled':False})
    create_manifest(out,source,'drive',tmp_path/'game.sqlite3')
    atomic_json(out/'checkpoint.json',{'drive_session_id':'drive','session_id':'game','stop_status':'acknowledged'})
    monkeypatch.setattr(guard_config,'profile',lambda:{'enabled':True,'implementation_sha256':'changed'})
    with pytest.raises(ValueError,match='Execution guard changed'):
        validate_resume(out,source,'drive',tmp_path/'game.sqlite3')


def test_default_never_wraps_official_server(monkeypatch):
    monkeypatch.delenv('CAREER_EXECUTION_GUARD', raising=False)
    entry = {'name': 'career-emulator-engine', 'command': 'career-emulator-engine-mcp', 'args': ['--update', 'skip']}
    assert guard_config.wrap_entry(entry) is entry
