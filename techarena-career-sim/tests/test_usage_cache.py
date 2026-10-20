from career_sim_runner.transcript import StreamCollector
from career_sim_runner.cli import _load_token_usage_from_report
import json


def test_cache_tokens_preserved_without_counting_twice(tmp_path):
    c = StreamCollector(tmp_path)
    c.feed_frame({"event_type": "chat.usage_summary", "model": "demo", "usage": {
        "input_tokens": 1000, "output_tokens": 20, "total_tokens": 1020, "cache_tokens": 900}})
    assert c.totals.input_tokens == 1000
    assert c.totals.total_tokens == 1020
    assert c.totals.cache_tokens == 900
    assert c.totals.by_model['demo']['cache_tokens'] == 900
    (tmp_path / 'score_report.json').write_text(json.dumps({'token_usage': c.totals.to_dict()}), encoding='utf-8')
    restored = _load_token_usage_from_report(tmp_path)
    assert restored.cache_tokens == 900
    assert restored.total_tokens == 1020
