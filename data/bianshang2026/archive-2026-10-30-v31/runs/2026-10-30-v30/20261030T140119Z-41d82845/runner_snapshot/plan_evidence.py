"""Passive current-run plan request coverage; never an action interceptor."""
import json
import re
from copy import deepcopy

FIELDS = ('session_id', 'role', 'month', 'delivery', 'capability', 'cooperation',
          'protection', 'feedback', 'reassess')
BONUS = re.compile(r'Half-year performance bonus\s*\(([SABCD])\)\s*:[^\r\n]*', re.I)


def plan_request(name, arguments):
    """Accept bounded, complete plan *requests*, without claiming a tool success."""
    try:
        args = json.loads(arguments) if isinstance(arguments, str) else arguments
        if not isinstance(args, dict):
            return None
        if name == 'todo_create':
            items = args.get('tasks')
        elif name == 'todo_modify' and args.get('action') in ('update', 'append'):
            items = args.get('todos')
        else:
            return None
        if not isinstance(items, list):
            return None
        candidates = [x for x in items if isinstance(x, dict) and x.get('id') == 'career_plan']
        if len(candidates) != 1:
            return None
        raw = candidates[0].get('description')
        if not isinstance(raw, str) or len(raw) > 1200:
            return None
        plan = json.loads(raw)
        if (not isinstance(plan, dict) or not set(FIELDS).issubset(plan)
                or set(plan) - set(FIELDS) - {'resource_window'}
                or ('resource_window' in plan and not isinstance(plan['resource_window'], dict))):
            return None
        if type(plan['month']) is not int or not 1 <= plan['month'] <= 49:
            return None
        if not isinstance(plan['role'], str) or not re.fullmatch(r'L(?:[1-9]|10)', plan['role']):
            return None
        if any(not isinstance(plan[k], str) or not plan[k].strip() for k in FIELDS if k != 'month'):
            return None
        return plan
    except (ValueError, TypeError, RecursionError):
        return None


class PlanEvidence:
    """Observe public events and shaped requests; no builtin results are invented."""
    def __init__(self, state):
        self.state = state
        for k in ('requests', 'matching_requests', 'mismatched_requests',
                  'main_with_current_plan_request', 'main_without_current_plan_request', 'review_revision'):
            self.state.setdefault(k, 0)
        self.state.setdefault('context', {})
        self.state.setdefault('seen_reviews', [])
        self.state['request_only'] = True

    def feed(self, record):
        node = record.get('payload') or {}
        node = node.get('delta', node)
        kind = record.get('kind')
        call = node.get('tool_call') or {}
        if kind == 'tool_call':
            name = call.get('name')
            try:
                args = call.get('arguments')
                args = json.loads(args) if isinstance(args, str) else args
                args = args if isinstance(args, dict) else {}
            except (ValueError, TypeError):
                args = {}
            targets = args.get('todos') or []
            ids = args.get('ids') or []
            if (name == 'todo_create' or (name == 'todo_modify' and
                    ((isinstance(ids, list) and 'career_plan' in ids) or
                     (isinstance(targets, list) and any(isinstance(x, dict) and x.get('id') == 'career_plan' for x in targets))))):
                self.state.pop('last_request', None)
            plan = plan_request(name, call.get('arguments'))
            context = self.state['context']
            if plan:
                self.state['requests'] += 1
                matched = all(plan[k] == context.get(k) for k in ('session_id', 'role', 'month'))
                self.state['matching_requests' if matched else 'mismatched_requests'] += 1
                # A later stale write must not silently retain an earlier valid plan.
                self.state['last_request'] = {'plan': deepcopy(plan), 'matched': matched,
                                              'review_revision': self.state['review_revision']}
            if name == 'mcp_career-emulator-engine_take_action' and context.get('phase') == 'Quarterly main action':
                last = self.state.get('last_request') or {}
                old = last.get('plan') or {}
                matched = (last.get('matched') and old.get('session_id') == context.get('session_id')
                           and old.get('role') == context.get('role')
                           and old.get('month', 50) <= context.get('month', 0)
                           and last.get('review_revision') == self.state['review_revision'])
                key = 'main_with_current_plan_request' if matched else 'main_without_current_plan_request'
                self.state[key] += 1
        elif kind == 'tool_result' and node.get('tool_name', '').startswith('mcp_career-emulator-engine_'):
            raw = (node.get('raw_output') or {}).get('result')
            try:
                data = json.loads(raw) if isinstance(raw, str) else raw
            except (ValueError, TypeError):
                return
            if not isinstance(data, dict) or not isinstance(data.get('current_state'), dict):
                return
            state = data['current_state']
            self.state['context'] = {'session_id': state.get('session_id'),
                                     'role': state.get('status', {}).get('level'),
                                     'month': state.get('time', {}).get('current_month'),
                                     'phase': (data.get('current_event') or {}).get('title')}
            events = data.get('events') or []
            for event in events if isinstance(events, list) else [events]:
                if not isinstance(event, str):
                    continue
                for match in BONUS.finditer(event):
                    key = [state.get('session_id'), state.get('time', {}).get('current_month'), match.group(0)]
                    if key not in self.state['seen_reviews']:
                        self.state['seen_reviews'].append(key)
                        del self.state['seen_reviews'][:-32]
                        self.state['review_revision'] += 1
