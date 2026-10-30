"""Extract bound ending scores from participant-owned official MCP event logs only."""
import json
import math
from pathlib import Path

PREFIX = 'mcp_career-emulator-engine_'


def ending_from_public_events(path: Path | None, session_id: str) -> dict:
    """Never consult simulator storage, model narrative or another game's latest result."""
    if not session_id or path is None or not path.is_file():
        return {}
    calls = {}
    ending = {}
    with path.open(encoding='utf-8') as handle:
        for line in handle:
            try:
                row = json.loads(line)
            except ValueError:
                continue
            if not isinstance(row, dict):
                continue
            node = row.get('payload', {})
            if not isinstance(node, dict):
                continue
            node = node.get('delta', node)
            if not isinstance(node, dict):
                continue
            if row.get('kind') == 'tool_call':
                call = node.get('tool_call', {})
                if not isinstance(call, dict):
                    continue
                args = call.get('arguments', {})
                if isinstance(args, str):
                    try:
                        args = json.loads(args)
                    except ValueError:
                        continue
                cid = node.get('tool_call_id') or call.get('tool_call_id')
                if cid and isinstance(args, dict):
                    calls[str(cid)] = (call.get('name'), args.get('session_id'))
                continue
            name = node.get('tool_name')
            if row.get('kind') != 'tool_result' or name not in (PREFIX + 'observe', PREFIX + 'take_action'):
                continue
            raw = node.get('raw_output')
            payload = raw.get('result') if isinstance(raw, dict) else None
            if isinstance(payload, str):
                try:
                    payload = json.loads(payload)
                except ValueError:
                    continue
            if not isinstance(payload, dict) or not payload.get('ending_score'):
                continue
            state = payload.get('current_state')
            explicit_sid = payload.get('session_id') or (state.get('session_id') if isinstance(state, dict) else None)
            called = calls.get(str(node.get('tool_call_id')), (None, None))
            called_sid = called[1] if called[0] == name else None
            if explicit_sid and called_sid and explicit_sid != called_sid:
                raise ValueError('Official response and requested session disagree')
            if (explicit_sid or called_sid) != session_id:
                continue
            candidate = payload['ending_score']
            if not isinstance(candidate, dict):
                raise ValueError('Official ending must be an object')
            quantitative, months = candidate.get('quantitative_score'), candidate.get('survival_months')
            if (isinstance(quantitative, bool) or not isinstance(quantitative, (int, float))
                    or not math.isfinite(quantitative) or not 0 <= quantitative <= 100
                    or isinstance(months, bool) or not isinstance(months, int) or not 1 <= months <= 48
                    or not isinstance(candidate.get('completed'), bool) or not candidate.get('outcome')):
                raise ValueError('Official ending has invalid outcome, score or survival evidence')
            json.dumps(candidate, allow_nan=False)
            if ending and ending != candidate:
                raise ValueError('Conflicting official ending scores for the bound session')
            ending = candidate
    return ending
