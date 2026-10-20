"""Replay only saved public MCP events; never start a game or call a model."""
import argparse
import importlib.util
import json
from pathlib import Path


def audit(events: Path, helper_path: Path) -> dict:
    spec = importlib.util.spec_from_file_location('career_decision_support', helper_path)
    helper = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(helper)
    ledger = {}
    pending = None
    seen = set()
    zero_gains = []
    repeated_stalls = []
    confounded = 0
    for line in events.read_text(encoding='utf-8').splitlines():
        row = json.loads(line)
        node = row.get('payload', {})
        node = node.get('delta', node)
        kind = row.get('kind')
        call = node.get('tool_call', {})
        cid = node.get('tool_call_id') or call.get('tool_call_id')
        if cid and (kind, cid) in seen:
            continue
        if cid:
            seen.add((kind, cid))
        if kind == 'tool_call' and call.get('name', '').endswith('_take_action'):
            arguments = call.get('arguments', {})
            arguments = json.loads(arguments) if isinstance(arguments, str) else arguments
            previous = ledger.get('observation', {})
            choice = arguments.get('choice')
            option = next((c for c in previous.get('choices', []) if c['choice'] == choice), {})
            action = option.get('action')
            key = helper._key(previous, action, helper.TARGETS.get(action, []))
            if ledger.get('stalled_contexts', {}).get(key):
                repeated_stalls.append({'month': helper._state(previous).get('time', {}).get('current_month'),
                                        'action': action, 'note': arguments.get('notes'),
                                        'meaning': 'Previous visible zero gain in same context; delayed benefit not ruled out.'})
            pending = {'choice': choice, 'success': None, 'cid': cid}
        if kind != 'tool_result':
            continue
        name = node.get('tool_name', '')
        if not name.startswith('mcp_career-emulator-engine_'):
            continue
        raw = node.get('raw_output', {}).get('result', {})
        try:
            raw = json.loads(raw) if isinstance(raw, str) else raw
        except ValueError:
            continue
        if not isinstance(raw, dict):
            continue
        name = node.get('tool_name', '')
        if name.endswith('_take_action') and pending and pending['cid'] == cid:
            pending['success'] = raw.get('success')
        if name.endswith('_observe') and raw.get('current_state', {}).get('session_id'):
            had_previous = bool(ledger.get('observation'))
            ledger = helper.update(ledger, raw, pending if had_previous else None)
            if pending and had_previous:
                result = ledger.get('last_result', {})
                if result.get('zero_visible_gain'):
                    zero_gains.append(result)
                if result.get('confounded'):
                    confounded += 1
            pending = None
    return {'source': 'saved_public_mcp_events', 'model_calls': 0,
            'session_id': ledger.get('session_id'), 'reviews': ledger.get('reviews', []),
            'zero_visible_gain_actions': zero_gains, 'repeated_stall_actions': repeated_stalls,
            'confounded_transitions': confounded,
            'limits': 'Does not reproduce alternate futures, infer hidden thresholds or prove an improved score.'}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--events', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    helper = Path(__file__).resolve().parents[1] / 'solution/skills/decision/scripts/decision_support.py'
    result = audit(args.events, helper)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({'zero_visible_gain_actions': len(result['zero_visible_gain_actions']),
                      'repeated_stall_actions': len(result['repeated_stall_actions']),
                      'reviews': result['reviews'], 'model_calls': 0}, ensure_ascii=True))


if __name__ == '__main__':
    main()
