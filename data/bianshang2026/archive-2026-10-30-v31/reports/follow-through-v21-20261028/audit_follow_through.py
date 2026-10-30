"""Audit recorded review traces only; never infer policy adherence from labels."""
import json
from pathlib import Path
import re
import sys

LABEL = re.compile(r'^\s*F<drive>\b', re.I)


def audit(folder):
    calls, outcomes, reads = {}, {}, set()
    for path in sorted(Path(folder).glob('events-*.jsonl')):
        for number, line in enumerate(path.read_text(encoding='utf-8-sig').splitlines(), 1):
            row = json.loads(line)
            node = row.get('payload') or {}
            node = node.get('delta', node)
            call = node.get('tool_call') or {}
            cid = node.get('tool_call_id') or call.get('tool_call_id')
            if not cid:
                continue
            if row.get('kind') == 'tool_call':
                name = call.get('name', '')
                args = call.get('arguments') or {}
                try:
                    args = json.loads(args) if isinstance(args, str) else args
                except ValueError:
                    continue
                if not isinstance(args, dict):
                    continue
                if name == 'skill_tool' and args.get('skill_name') == 'follow-through':
                    reads.add(cid)  # Request, not proof of successful reading.
                if name.endswith('_take_action') and 'career-emulator-engine' in name:
                    match = LABEL.match(args.get('notes', '')) if isinstance(args.get('notes'), str) else None
                    calls[cid] = {'source': path.name, 'line': number,
                                  'label': match[1].lower() if match else None}
            elif row.get('kind') == 'tool_result' and str(node.get('tool_name', '')).endswith('_take_action'):
                raw = (node.get('raw_output') or {}).get('result')
                try:
                    value = json.loads(raw) if isinstance(raw, str) else raw
                except ValueError:
                    continue
                if isinstance(value, dict) and type(value.get('success')) is bool:
                    outcomes[cid] = value['success']
    accepted = [a for cid, a in calls.items() if outcomes.get(cid) is True]
    counts = {label: sum(a['label'] == label for a in accepted)
              for label in ('checked', 'revised', 'uncertain')}
    marked = sum(counts.values())
    return {'action_requests': len(calls), 'accepted_actions': len(accepted),
            'follow_through_read_requests': len(reads), 'accepted_labels': counts,
            'missing_labels': [a for a in accepted if not a['label']],
            'trace_coverage': marked / len(accepted) if accepted else None,
            'policy_adherence_measured': False, 'model_calls': 0,
            'limitation': 'Trace coverage and read requests do not prove review, correctness, or adherence.'}


if __name__ == '__main__':
    print(json.dumps(audit(sys.argv[1]), ensure_ascii=False, indent=2))
