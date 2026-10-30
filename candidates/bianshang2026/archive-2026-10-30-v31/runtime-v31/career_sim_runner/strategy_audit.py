"""Post-run public-event diagnostics; never drive the model or inspect hidden state."""
import json
from pathlib import Path


def audit_public_events(path: Path) -> dict:
    seen = set()
    accepted = set()
    pending = {}
    previous = None
    expected_action_tool = None
    recoveries = []
    aliases = []
    invalid_rows = 0
    for line in path.read_text(encoding='utf-8', errors='replace').splitlines():
        try:
            row = json.loads(line)
        except ValueError:
            invalid_rows += 1
            continue
        if not isinstance(row, dict):
            invalid_rows += 1
            continue
        kind = row.get('kind')
        node = row.get('payload', {})
        if not isinstance(node, dict):
            continue
        node = node.get('delta', node)
        if not isinstance(node, dict):
            continue
        call = node.get('tool_call') or {}
        cid = node.get('tool_call_id') or call.get('tool_call_id')
        if cid and kind in ('tool_call', 'tool_result'):
            if (kind, cid) in seen:
                continue
            seen.add((kind, cid))
        if kind == 'tool_call' and call.get('name', '').endswith('take_action') and previous:
            name = call['name']
            args = call.get('arguments') or {}
            try:
                args = json.loads(args) if isinstance(args, str) else args
            except ValueError:
                invalid_rows += 1
                continue
            if not isinstance(args, dict):
                continue
            state = previous.get('current_state') or {}
            month = (state.get('time') or {}).get('current_month')
            if expected_action_tool and name != expected_action_tool:
                aliases.append({'month': month, 'actual': name, 'expected': expected_action_tool, 'call_id': cid})
            selected = next((c for c in previous.get('choices', []) if c.get('choice') == args.get('choice')), {})
            action = selected.get('action')
            stats = state.get('status') or {}
            key = 'health' if action == 'Health recovery' else ('dignity' if action == 'Mental recovery' else None)
            if key and type(month) is int and month < 45 and type(stats.get(key)) in (int, float) and stats[key] >= 7:
                pending[cid] = {'month': month, 'action': action, 'before': stats[key],
                                'level': stats.get('level'), 'note': str(args.get('notes', ''))[:300],
                                'call_id': cid}
        if kind != 'tool_result':
            continue
        name = node.get('tool_name', '')
        raw = (node.get('raw_output') or {}).get('result')
        try:
            raw = json.loads(raw) if isinstance(raw, str) else raw
        except ValueError:
            continue
        if not isinstance(raw, dict):
            continue
        if name.endswith('take_action') and raw.get('success') is True and cid:
            accepted.add(cid)
        if name.endswith('_observe') and isinstance(raw.get('current_state'), dict):
            expected_action_tool = name[:-len('_observe')] + '_take_action'
            for action_id, candidate in list(pending.items()):
                if action_id in accepted:
                    recoveries.append(candidate)
                    del pending[action_id]
            previous = raw
    recoveries.extend(candidate for cid, candidate in pending.items() if cid in accepted)
    return {'schema_version': 1, 'source': 'public_tool_events', 'model_calls': 0,
            'accepted_action_results': len(accepted), 'unparseable_rows': invalid_rows,
            'high_buffer_recovery_candidates': recoveries, 'tool_name_mismatches': aliases,
            'notice': 'Candidates require contextual review; this audit neither proves waste nor invents a safe health threshold.'}
