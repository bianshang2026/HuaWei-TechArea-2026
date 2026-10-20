import json
from career_sim_runner.local_records import refresh_records


def test_local_records_keep_legacy_evidence_and_unknown_usage(tmp_path):
    directory = tmp_path / '.career_sim_runner/career_emu/outputs/legacy/run'
    directory.mkdir(parents=True)
    original = json.dumps({'ending_score': {'quantitative_score': 70.16, 'grade': 'A'},
                           'token_usage': {'total_tokens': 0}})
    report = directory / 'score_report.json'
    report.write_text(original, encoding='utf-8')
    assert refresh_records(tmp_path) == 1
    assert report.read_text(encoding='utf-8') == original
    notes = (directory / 'RUN_NOTES.md').read_text(encoding='utf-8')
    assert '不能倒填当前版本' in notes
    assert '未知（不能视为零消耗）' in notes
    assert '70.16' in (tmp_path / 'docs/TEST_HISTORY.md').read_text(encoding='utf-8')


def test_local_records_preserve_interrupted_checkpoint(tmp_path):
    directory = tmp_path / '.career_sim_runner/career_emu/outputs/test/run'
    directory.mkdir(parents=True)
    checkpoint = directory / 'checkpoint.json'
    checkpoint.write_text(json.dumps({'status': 'stopped', 'termination_reason': 'exception:PermissionError',
                                     'stop_status': 'acknowledged', 'last_month': 3}), encoding='utf-8')
    assert refresh_records(tmp_path) == 1
    notes = (directory / 'RUN_NOTES.md').read_text(encoding='utf-8')
    assert '未取得终局分数' in notes and 'exception:PermissionError' in notes
