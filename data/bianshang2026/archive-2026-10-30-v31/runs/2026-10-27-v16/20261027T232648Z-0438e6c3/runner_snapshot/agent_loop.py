"""Active JiuwenSwarm continuation bookkeeping; never replaces the official MCP server."""
import importlib.util
import json
import math
from pathlib import Path

from career_sim_runner.models import TokenUsage

SOURCE = Path(__file__).resolve().parents[1] / 'solution/skills/decision/scripts/review_memory.py'
_spec = importlib.util.spec_from_file_location('_career_current_public_memory', SOURCE)
_module = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_module)
advance_memory = _module.advance
compact_memory = _module.compact


def restored_usage(checkpoint):
    raw = (checkpoint or {}).get('usage') or {}
    if not isinstance(raw, dict):
        raise ValueError('Stored usage must be an object')
    values = {}
    for key in ('input_tokens', 'output_tokens', 'total_tokens', 'cache_tokens', 'total_cost'):
        value = raw.get(key, 0)
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0:
            raise ValueError('Stored usage is invalid: ' + key)
        if key != 'total_cost' and int(value) != value:
            raise ValueError('Stored token count must be an integer: ' + key)
        values[key] = value
    by_model = raw.get('by_model') or {}
    if not isinstance(by_model, dict):
        raise ValueError('Stored per-model usage must be an object')
    normalised = {}
    for model, counts in by_model.items():
        if not isinstance(model, str) or not isinstance(counts, dict):
            raise ValueError('Stored per-model counters are invalid')
        normalised[model] = {}
        for key in values:
            value = counts.get(key, 0)
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0:
                raise ValueError('Stored per-model counter is invalid: ' + key)
            normalised[model][key] = value
    values['by_model'] = normalised
    return TokenUsage(**values)


class ContinuationLedger:
    """Deduplicate completed requests and bound unproductive continuation turns."""
    def __init__(self, drive_id):
        self.drive_id = drive_id
        self.sent = set()
        self.completed = set()
        self.last_anonymous = None
        self.turns = 0
        self.stalled_turns = 0
        self.progress_at_send = None
        self.ignored_frames = 0

    def register(self, envelope, progress):
        self.sent.add(envelope['request_id'])
        self.progress_at_send = progress

    def accepts(self, frame, stamp):
        if not isinstance(frame, dict):
            return False
        rid, sid = frame.get('request_id'), frame.get('session_id')
        if (rid and rid not in self.sent) or (sid and sid != self.drive_id):
            self.ignored_frames += 1
            return False
        complete = frame.get('response_kind') == 'e2a.complete' and frame.get('is_final') is True
        if complete and rid in self.completed:
            self.ignored_frames += 1
            return False
        signature = json.dumps(frame, sort_keys=True, ensure_ascii=False)
        if complete and not rid and self.last_anonymous == (signature, stamp):
            self.ignored_frames += 1
            return False
        return True

    def complete(self, frame, stamp, progress):
        rid = frame.get('request_id')
        if rid:
            self.completed.add(rid)
        else:
            self.last_anonymous = (json.dumps(frame, sort_keys=True, ensure_ascii=False), stamp)
        self.turns += 1
        self.stalled_turns = self.stalled_turns + 1 if progress == self.progress_at_send else 0

    def checkpoint(self):
        return {'turns_in_segment': self.turns, 'stalled_turns_in_segment': self.stalled_turns,
                'ignored_frames': self.ignored_frames, 'local_operational_limits_not_simulator_rules': True}


class ToolNameMonitor:
    """Local repeated-dispatch-error budget; never renames or dispatches a tool."""
    def __init__(self, checkpoint=None):
        state = checkpoint or {}
        self.total = state.get('wrong_tool_names', 0)
        self.consecutive = state.get('consecutive_wrong_tool_names', self.total)
        for count in (self.total, self.consecutive):
            if isinstance(count, bool) or not isinstance(count, int) or count < 0:
                raise ValueError('Invalid stored tool-name count')

    def call(self, name):
        operations = ('new_game', 'observe', 'take_action', 'check_latest_logs', 'show_employee_handbook')
        wrong = any(name == prefix + operation
                    for prefix in ('mcp-career-emulator-engine_', 'mcp__career-emulator-engine_')
                    for operation in operations)
        if wrong:
            self.total += 1
            self.consecutive += 1
        return wrong and self.consecutive >= 3

    def result(self, name, payload):
        from career_sim_runner.constants import EMULATOR_MCP_TOOL_PREFIX
        if (name == EMULATOR_MCP_TOOL_PREFIX + 'take_action' and isinstance(payload, dict)
                and payload.get('success') is True):
            self.consecutive = 0

    def snapshot(self):
        return {'wrong_tool_names': self.total, 'consecutive_wrong_tool_names': self.consecutive}
