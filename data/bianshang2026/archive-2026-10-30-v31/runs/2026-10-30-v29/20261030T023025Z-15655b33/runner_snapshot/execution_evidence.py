"""Observe audit execution from public stream events; never dispatch or alter MCP."""
import ast
import hashlib
from copy import deepcopy
import json

MODES = ('transition', 'dispatch', 'batch', 'review', 'compact', 'resource')
CODE_TOOLS = ('code', 'execute_code')


def decision_fingerprint(observation):
    state = observation.get('current_state') or {}
    value = {'session_id': state.get('session_id'),
             'month': (state.get('time') or {}).get('current_month'),
             'status': state.get('status'), 'event': observation.get('current_event'),
             'choices': observation.get('choices')}
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=True,
                                    separators=(',', ':'), allow_nan=False).encode()).hexdigest()


def decision_core_fingerprint(observation):
    """Bind full status/menu and event identity, separately from event prose."""
    state = observation.get('current_state') or {}
    value = {'session_id': state.get('session_id'),
             'month': (state.get('time') or {}).get('current_month'),
             'status': state.get('status'),
             'phase': (observation.get('current_event') or {}).get('title'),
             'choices': observation.get('choices'),
             'simulation_flags': state.get('simulation_flags'),
             'available_choice_count': state.get('available_choice_count')}
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=True,
                                    separators=(',', ':'), allow_nan=False).encode()).hexdigest()


def requested_modes(arguments):
    """Inspect Python syntax as data, without evaluating code or its arguments."""
    try:
        args = json.loads(arguments) if isinstance(arguments, str) else arguments
        if not isinstance(args, dict):
            return []
        code = args.get('code', '')
        if not isinstance(code, str) or not any(script in code for script in ('decision_audit', 'review_memory')) or len(code) > 60000:
            return []
        tree = ast.parse(code)
        modes = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Dict):
                for key, value in zip(node.keys, node.values):
                    if isinstance(key, ast.Constant) and key.value == 'mode' and isinstance(value, ast.Constant) and value.value in MODES:
                        modes.add(value.value)
            elif isinstance(node, ast.keyword) and node.arg == 'mode' and isinstance(node.value, ast.Constant) and node.value.value in MODES:
                modes.add(node.value.value)
        return sorted(modes)
    except (ValueError, TypeError, SyntaxError, RecursionError):
        return []





def audit_request(name, arguments):
    try:
        args = json.loads(arguments) if isinstance(arguments, str) else arguments
        if not isinstance(args, dict):
            return None
        if name in CODE_TOOLS:
            source = args.get('code', '')
            modes = requested_modes(args)
        elif name in ('bash', 'powershell'):
            source = args.get('command', args.get('script', ''))
            modes = []
        else:
            return None
        if not isinstance(source, str) or len(source) > 60000:
            return None
        allowed = set()
        if 'decision_audit' in source:
            allowed.update(mode for mode in MODES if mode != 'review')
        if 'review_memory' in source:
            allowed.add('review')
        if not allowed:
            return None
        known = sorted(set(modes) & allowed)
        return {'modes': known or sorted(allowed), 'mode_known': bool(known)}
    except (ValueError, TypeError):
        return None


def audit_outputs(value):
    """Extract only recognised audit JSON, never treating it as official game state."""
    found = []
    seen = set()

    def walk(item, depth=0):
        if depth > 6:
            return
        if isinstance(item, dict):
            mode = item.get('audit_kind')
            if not mode:
                if 'goal_checks' in item and 'net_changes' in item:
                    mode = 'transition'
                elif 'exact_registered_name' in item and 'character_comparison' in item:
                    mode = 'dispatch'
            if mode in MODES and item.get('official_action_executed') is False and not item.get('error'):
                if mode == 'batch' and not isinstance(item.get('checkpoint'), dict):
                    return
                # Whitelist diagnostics; do not persist arbitrary builtin file/secret output.
                safe = {'audit_kind': mode, 'official_action_executed': False}
                keys = ('checkpoint', 'repeat_requires_new_rationale', 'repeated_shortfall_goals',
                        'exact_registered_name', 'character_comparison', 'duplicate', 'review_status', 'latest_review', 'inference_limits', 'goals', 'proposed_choice', 'proposed_goal_shortfalls', 'unique_evidence_used', 'observation_fingerprint', 'decision_core_fingerprint', 'window_progress')
                safe.update({key: deepcopy(item[key]) for key in keys if key in item})
                signature = json.dumps(safe, sort_keys=True, ensure_ascii=True)
                if signature not in seen:
                    seen.add(signature)
                    found.append(safe)
                return
            for key in ('result', 'raw_output', 'stdout', 'output', 'content', 'text', 'data', 'audit_outputs'):
                if key in item:
                    walk(item[key], depth + 1)
        elif isinstance(item, list):
            for child in item[:40]:
                walk(child, depth + 1)
        elif isinstance(item, str) and len(item) <= 60000:
            decoder = json.JSONDecoder()
            offset = 0
            for _ in range(32):
                start = item.find('{', offset)
                if start < 0:
                    break
                try:
                    parsed, end = decoder.raw_decode(item[start:])
                    walk(parsed, depth + 1)
                    offset = start + end
                except ValueError:
                    offset = start + 1
    walk(value)
    return found


class ExecutionEvidence:
    """Local coverage bookkeeping; a model's claim is not an execution receipt."""
    def __init__(self, saved=None):
        self.state = deepcopy(saved or {'requests': {mode: 0 for mode in MODES},
                                       'returns': {mode: 0 for mode in MODES},
                                       'main_actions': 0, 'main_actions_after_batch': 0,
                                       'main_actions_without_batch': 0})
        for key in ('requests', 'returns'):
            for mode in MODES:
                self.state[key].setdefault(mode, 0)
        self.state.setdefault('main_actions_after_resource', 0)
        self.state.setdefault('main_actions_without_resource', 0)
        self.resource_verified = self.state.setdefault('resource_verified', [])
        self.core_verified = self.state.setdefault('resource_core_verified', [])
        self.state.setdefault('main_actions_after_core_resource', 0)
        self.state.setdefault('main_actions_without_core_resource', 0)
        self.state.setdefault('resource_returns_with_window_history', 0)
        self.state.setdefault('unclassified_helper_requests', 0)
        self.pending = self.state.setdefault('pending', {})
        self.verified = self.state.setdefault('verified_months', [])
        self.context = self.state.setdefault('context', {})
        from career_sim_runner.plan_evidence import PlanEvidence
        self.plans = PlanEvidence(self.state.setdefault('role_plan_requests', {}))
        self.processed = {tuple(item) for item in self.state.get('processed', [])}

    def feed(self, record):
        node = record.get('payload') or {}
        node = node.get('delta', node)
        call = node.get('tool_call') or {}
        cid = node.get('tool_call_id') or call.get('tool_call_id')
        kind = record.get('kind')
        if not cid or (kind, cid) in self.processed:
            return
        self.processed.add((kind, cid))
        self.plans.feed(record)
        if kind == 'tool_call':
            name = call.get('name')
            request = audit_request(name, call.get('arguments'))
            if request:
                self.pending[cid] = {**request, 'context': deepcopy(self.context)}
                if request['mode_known']:
                    for mode in request['modes']:
                        self.state['requests'][mode] += 1
                else:
                    self.state['unclassified_helper_requests'] += 1
            elif name == 'mcp_career-emulator-engine_take_action' and self.context.get('phase') == 'Quarterly main action':
                key = [self.context.get('session_id'), self.context.get('month'), self.context.get('role')]
                self.state['main_actions'] += 1
                resource_key = [*key, self.context.get('decision_fingerprint')]
                field = 'main_actions_after_resource' if resource_key in self.resource_verified else 'main_actions_without_resource'
                self.state[field] += 1
                core_key = [*key, self.context.get('decision_core_fingerprint')]
                field = 'main_actions_after_core_resource' if core_key in self.core_verified else 'main_actions_without_core_resource'
                self.state[field] += 1
                if key in self.verified:
                    self.state['main_actions_after_batch'] += 1
                else:
                    self.state['main_actions_without_batch'] += 1
        elif kind in ('tool_result', 'auxiliary_tool_result'):
            if cid in self.pending:
                request = self.pending.pop(cid)
                failure = node.get('is_error') is True or node.get('status') == 'error' or node.get('success') is False
                if not failure:
                    for output in audit_outputs(node):
                        mode = output['audit_kind']
                        if mode not in request['modes']:
                            continue
                        self.state['returns'][mode] += 1
                        if mode == 'resource':
                            expected = request['context']
                            checkpoint = output.get('checkpoint') or {}
                            digest = output.get('observation_fingerprint')
                            core_digest = output.get('decision_core_fingerprint')
                            if (expected.get('phase') == 'Quarterly main action' and
                                    all(checkpoint.get(k) == expected.get(k) for k in ('session_id', 'month', 'role')) and
                                    isinstance(core_digest, str) and core_digest == expected.get('decision_core_fingerprint')):
                                proof = [checkpoint.get(k) for k in ('session_id', 'month', 'role')] + [core_digest]
                                if proof not in self.core_verified:
                                    self.core_verified.append(proof)
                                    del self.core_verified[:-64]
                            progress = output.get('window_progress') or {}
                            if progress.get('status') in ('same_role_interval', 'same_month', 'role_changed'):
                                self.state['resource_returns_with_window_history'] += 1
                                self.state['last_window_progress'] = deepcopy(progress)
                            keys = ('session_id', 'month', 'role')
                            key = [checkpoint.get(name) for name in keys]
                            if (expected.get('phase') == 'Quarterly main action' and
                                    all(checkpoint.get(name) == expected.get(name) for name in keys) and
                                    isinstance(digest, str) and digest == expected.get('decision_fingerprint')):
                                proof = [*key, digest]
                                if proof not in self.resource_verified:
                                    self.resource_verified.append(proof)
                                    del self.resource_verified[:-64]
                        if mode == 'batch':
                            expected = request['context']
                            checkpoint = output['checkpoint']
                            keys = ('session_id', 'month', 'role')
                            key = [checkpoint.get(name) for name in keys]
                            if all(checkpoint.get(name) == expected.get(name) for name in keys) and all(value is not None for value in key):
                                if key not in self.verified:
                                    self.verified.append(key)
            if kind != 'tool_result' or not node.get('tool_name', '').startswith('mcp_career-emulator-engine_'):
                return
            raw = (node.get('raw_output') or {}).get('result')
            try:
                data = json.loads(raw) if isinstance(raw, str) else raw
            except ValueError:
                return
            if isinstance(data, dict) and isinstance(data.get('current_state'), dict):
                state = data['current_state']
                self.context.update(session_id=state.get('session_id'), month=state.get('time', {}).get('current_month'),
                                    role=state.get('status', {}).get('level'), phase=(data.get('current_event') or {}).get('title'),
                                    decision_fingerprint=decision_fingerprint(data),
                                    decision_core_fingerprint=decision_core_fingerprint(data))

    def snapshot(self):
        state = deepcopy(self.state)
        state['processed'] = [list(item) for item in sorted(self.processed)[-1600:]]
        state['local_observer_only'] = True
        state['notice'] = 'Observed requests and structured outputs; not proof of all inputs, adherence or an official runtime interceptor'
        return state


def from_events(path):
    observer = ExecutionEvidence()
    with path.open(encoding='utf-8') as handle:
        for line in handle:
            try:
                record = json.loads(line)
            except ValueError:
                continue
            if isinstance(record, dict):
                observer.feed(record)
    return observer.snapshot()
