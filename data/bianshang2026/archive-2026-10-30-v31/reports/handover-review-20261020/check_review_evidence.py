from pathlib import Path
import json
import re
from collections import Counter

base = Path(__file__).parent
records = json.loads((base / 'raw_run_audit.json').read_text(encoding='utf-8'))
for record in records:
    if record['submission'] not in ('CareerSurvivor-MergedV2', 'CareerSurvivor-Merged', 'CareerSurvivor-RiskFirst'):
        continue
    print(record['submission'], record['run'])
    for review in record['reviews']:
        b, a = review['before'], review['after']
        print('REVIEW', review['month'], b['level'], 'SNO', [b[k] for k in ('skill','network','output')],
              '->', a['level'], re.findall(r'bonus \(([SABCD])\)', review['feedback']))
    if record['submission'] == 'CareerSurvivor-MergedV2':
        for q in record['quarterly']:
            if q['month'] >= 30:
                print('QUARTER', q['month'], q['action'], q['before']['level'],
                      'SNO', [q['before'][k] for k in ('skill','network','output')],
                      'to', [q['after'][k] for k in ('skill','network','output')])

# Tool errors are counted without dumping provider responses or code inputs.
root = Path(r'<USER_HOME>\Documents\xwechat_files\wxid_mvp05f8c22v922_7dfd\msg\file\2026-10\career-sim-outputs-2026-10-20\career-sim-outputs-2026-10-20')
for event_path in root.rglob('events-*.jsonl'):
    if event_path.parent.parent.name not in ('CareerSurvivor', 'CareerSurvivor-Merged'):
        continue
    seen = set()
    code_results = Counter()
    code_mentions = Counter()
    alias_results = []
    for line in event_path.read_text(encoding='utf-8').splitlines():
        row = json.loads(line)
        p = row.get('payload', {})
        p = p.get('delta', p)
        call = p.get('tool_call', {})
        cid = p.get('tool_call_id') or call.get('tool_call_id')
        key = (row['kind'], cid)
        if cid and key in seen:
            continue
        seen.add(key)
        if row['kind'] == 'tool_call' and call.get('name') == 'code':
            args = str(call.get('arguments'))
            for word in ('decision_support', 'terminal_gain_range', 'compare(', 'update('):
                code_mentions[word] += word in args
        if row['kind'] == 'tool_result' and p.get('tool_name') == 'code':
            text = json.dumps(p, ensure_ascii=False)
            code_results['total'] += 1
            code_results['contains_error_marker'] += any(w in text for w in ('Traceback', 'Exception', 'Error:', 'is_error": true'))
            for word in ('SyntaxError', 'FileNotFoundError', 'NameError', 'ImportError', 'ValueError'):
                code_results[word] += word in text
        if row['kind'] == 'tool_result' and p.get('tool_name', '').startswith('mcp__'):
            alias_results.append({'name': p['tool_name'], 'text': str(p.get('result', ''))[:250]})
    print('CODE_AUDIT', event_path.parent.parent.name, dict(code_mentions), dict(code_results))
    print('ALIASES', alias_results)

for path in (base / 'handover').rglob('*.py'):
    compile(path.read_text(encoding='utf-8'), str(path), 'exec')
print('Fetched Python syntax: passed')
