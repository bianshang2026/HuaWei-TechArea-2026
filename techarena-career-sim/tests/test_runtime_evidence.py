import hashlib
import json

import pytest

from career_sim_runner import guard_config
from career_sim_runner.harness import create_manifest, validate_resume, RunTracker


def submission(tmp_path):
    source=tmp_path/'solution'
    (source/'skills/s').mkdir(parents=True)
    (source/'manifest.json').write_text('{"team":"fixture"}')
    (source/'skills/s/SKILL.md').write_text('fixture')
    return source


def test_enabled_runtime_has_exact_source_snapshot_without_credentials(tmp_path,monkeypatch):
    source=submission(tmp_path)
    (tmp_path/'.env').write_text('MODEL_NAME=fixture\nAPI_KEY=not-a-real-key\n')
    monkeypatch.setattr(guard_config,'profile',lambda:{'enabled':True,'implementation_sha256':'fixture'})
    out=tmp_path/'output'
    data=create_manifest(out,source,'drive',tmp_path/'db')
    assert set(data['runtime_snapshot_files'])==set(guard_config.RUNTIME_FILES)
    for name,digest in data['runtime_snapshot_files'].items():
        assert hashlib.sha256((out/'runtime_snapshot/career_sim_runner'/name).read_bytes()).hexdigest()==digest
    assert all(path.suffix=='.py' for path in (out/'runtime_snapshot').rglob('*') if path.is_file())
    assert 'not-a-real-key' not in (out/'run_manifest.json').read_text()


def test_resume_refuses_model_change_before_any_execution(tmp_path,monkeypatch):
    source=submission(tmp_path)
    monkeypatch.setattr(guard_config,'profile',lambda:{'enabled':False})
    (tmp_path/'.env').write_text('MODEL_NAME=old')
    out=tmp_path/'output'
    create_manifest(out,source,'drive',tmp_path/'db')
    (out/'checkpoint.json').write_text('{}')
    (tmp_path/'.env').write_text('MODEL_NAME=new')
    with pytest.raises(ValueError,match='Model changed'):
        validate_resume(out,source,'drive',tmp_path/'db')


def test_live_progress_retains_structured_comparison_and_clears_it_for_story(tmp_path):
    tracker=RunTracker(tmp_path,'drive')
    review={'goal':'promotion','reason':'probe:skill','alternative':7,'why':'Compare against reporting'}
    tracker.event({'kind':'tool_call','payload':{'tool_call':{'name':'mcp_career-emulator-engine_take_action',
                  'arguments':{'choice':2,'notes':json.dumps(review)}}}})
    assert tracker.data['last_decision_review']==review
    tracker.event({'kind':'tool_call','payload':{'tool_call':{'name':'mcp_career-emulator-engine_take_action',
                  'arguments':{'choice':1,'notes':'A story choice'}}}})
    assert tracker.data['last_decision_review'] is None
