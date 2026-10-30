"""Deterministic checks over public MCP observations; no simulator/model imports.

CLI: python public_guard.py --events public-events.jsonl
Portable CLI: python public_guard.py --request request.json
Request: observation, history [{before, after, choice, success}], proposed_choice.
Checks are policy feedback, not official rules or automatic action execution.
"""
import argparse
import copy
import json
from pathlib import Path


TARGETS = {
    'High-intensity work': ('output',),
    'Prepare report materials': ('output',),
    'Network maintenance': ('network',),
    'Apply for a key project': ('skill', 'network', 'output'),
    'Build a mentorship': ('skill', 'network'),
    'Skill learning': ('skill',),
}


# Responsibility scope comes from the public handbook; these are not promotion gates.
LEVEL_ROLES = {
    'L1': ('execution', 'Deliver assigned tasks reliably and establish working relationships.'),
    'L2': ('module_ownership', 'Own modules, close delivery loops and sustain collaboration.'),
    'L3': ('core_technical_ownership', 'Own core modules and build technical accountability with realized delivery.'),
    'L4': ('critical_system_impact', 'Develop critical-system responsibility and major-project impact; maintain collaboration and delivery.'),
    'L5': ('subsystem_or_team', 'Lead a subsystem or small team; assess technical capability, delivery and partner support together.'),
    'L6': ('large_program_direction', 'Pursue large-program responsibility or technical direction with evidenced outcomes.'),
    'L7': ('department_strategy', 'Develop department-level technical strategy and organizational collaboration.'),
    'L8': ('cross_department_planning', 'Develop cross-department technical planning and durable delivery.'),
    'L9': ('company_technical_influence', 'Seek company-wide technical influence and architecture contributions.'),
    'L10': ('company_long_horizon', 'Protect company technical decisions, long-horizon value and achievable terminal returns.'),
}


def state(obs):
    return obs.get('current_state') or {}


def month(obs):
    return (state(obs).get('time') or {}).get('current_month')


def stats(obs):
    return state(obs).get('status') or {}


def risk_from_text(text):
    for name, phrases in (
        ('critical', ('自求多福', '雷全要炸')),
        ('high', ('积攒了不少风险',)),
        ('some', ('有点风险',)),
        ('calm', ('干得还不错',)),
    ):
        if any(phrase in text for phrase in phrases):
            return name
    return None


class PublicGuard:
    def __init__(self):
        self.previous = None
        self.session_id = None
        self.seen = set()
        self.pending = {}
        self.accepted = set()
        self.zeros = {}
        self.warnings = []
        self.reviews = set()
        self.risk = 'unknown'
        self.expected_tool = None
        self.revision = 0
        self.read_requests = 0
        self.unparseable_rows = 0
        self.incidents = []
        self.incident_texts = set()
        self.mitigated_incidents = 0
        self.mitigations = set()
        self.level_anchor = None
        self.last_level_change = None

    def warn(self, code, **evidence):
        self.warnings.append({'id': len(self.warnings) + 1, 'code': code, **evidence})

    def transition(self, before, after, choice, success):
        if success is not True:
            return
        sa, sb = state(before).get('session_id'), state(after).get('session_id')
        if not sa or sa != sb:
            raise ValueError('Action evidence must belong to one public session')
        selected = next((c for c in before.get('choices', [])
                         if type(choice) is int and c.get('choice') == choice), None)
        if selected is None:
            raise ValueError('Action evidence has an unoffered choice')
        a, b = stats(before), stats(after)
        action = selected.get('action')
        if month(before) != month(after) or a.get('level') != b.get('level'):
            return  # Settlement/promotion confounds attribution.
        if (before.get('current_event') or {}).get('title') != (after.get('current_event') or {}).get('title'):
            return  # A phase/event change may contain unrelated consequences.
        for target in TARGETS.get(action, ()):
            va, vb = a.get(target), b.get(target)
            if type(va) not in (int, float) or type(vb) not in (int, float):
                continue
            key = (a.get('level'), action, target)
            old = self.zeros.get(key)
            if va == vb:
                count = old['count'] + 1 if old and old['value'] == va else 1
                self.zeros[key] = {'count': count, 'value': va}
                if count >= 2:
                    self.warn('repeated_zero_target', month=month(before), level=a.get('level'),
                              action=action, target=target, value=va, count=count,
                              other_gains={k: b[k] - a[k] for k in ('skill', 'network', 'output')
                                           if type(a.get(k)) in (int, float)
                                           and type(b.get(k)) in (int, float) and b[k] > a[k]})
            else:
                self.zeros.pop(key, None)

    def observe(self, obs):
        sid = state(obs).get('session_id')
        if not sid:
            raise ValueError('Public observation needs session_id')
        if self.session_id not in (None, sid):
            raise ValueError('Guard cannot mix public sessions')
        self.session_id = sid
        completed = [cid for cid in self.pending if cid in self.accepted]
        for cid in completed:
            before, choice = self.pending.pop(cid)
            if len(completed) == 1:
                self.transition(before, obs, choice, True)
            # Several accepted actions without observation cannot be isolated.
        current = stats(obs)
        for key in list(self.zeros):
            level, _, _ = key
            if level != current.get('level'):
                del self.zeros[key]  # A new level invalidates old action comparisons.
        m = month(obs)
        level = current.get('level')
        if level in LEVEL_ROLES and (self.level_anchor is None or self.level_anchor['level'] != level):
            if self.level_anchor is not None:
                self.last_level_change = {'month': m, 'from': self.level_anchor['level'], 'to': level}
                self.warn('level_changed_replan', **self.last_level_change,
                          reason='Old-level bottleneck hypotheses need fresh public evidence; survival constraints remain.')
            self.level_anchor = {'level': level, 'month': m,
                                 'pillars': {k: current.get(k) for k in ('skill', 'network', 'output')}}
        text = str(obs.get('events') or '')
        if 'Old landmines detonate together' in text and text not in self.incident_texts:
            self.incident_texts.add(text)
            self.incidents.append({'month': m, 'evidence': 'Old landmines detonate together'})
            self.warn('major_blowup_observed', month=m)
        risk = risk_from_text(text)
        if risk:
            self.risk = risk
        elif 'HR' in text:
            self.risk = 'unknown'  # Unrecognized/garbled HR text is not calm.
        if type(m) is int and m % 6 == 0 and '[Half-year talk]' in text and m not in self.reviews:
            self.reviews.add(m)
            if 'Promotion notice:' not in text:
                self.warn('review_without_promotion', month=m, level=stats(obs).get('level'),
                          pillars={k: stats(obs).get(k) for k in ('skill', 'network', 'output')})
        self.previous = copy.deepcopy(obs)
        self.revision += 1

    def check_choice(self, obs, choice):
        if type(choice) is not int:
            return [{'code': 'unoffered_choice', 'choice': choice}]
        option = next((c for c in obs.get('choices', []) if c.get('choice') == choice), None)
        if option is None:
            return [{'code': 'unoffered_choice', 'choice': choice}]
        s = stats(obs)
        action = option.get('action')
        checks = []
        if action == 'High-intensity work':
            if self.incidents:
                checks.append({'code': 'high_intensity_prior_blowup', 'incidents': len(self.incidents)})
            if self.risk != 'calm':
                checks.append({'code': 'high_intensity_risk_not_calm', 'risk': self.risk})
            for k in ('health', 'dignity'):
                if type(s.get(k)) not in (int, float) or s[k] < 7:
                    checks.append({'code': 'high_intensity_low_or_unknown_buffer', 'stat': k, 'value': s.get(k)})
        needs_mitigation = self.risk in ('high', 'critical') or len(self.incidents) > self.mitigated_incidents
        if needs_mitigation:
            offered = {c.get('action') for c in obs.get('choices', [])}
            done = {a for m, a in self.mitigations if m == month(obs)}
            urgent_recovery = action in ('Health recovery', 'Mental recovery') and any(
                type(s.get(k)) in (int, float) and s[k] <= 3 for k in ('health', 'dignity'))
            preferred = None
            if 'Defuse legacy risk' in offered and 'Defuse legacy risk' not in done:
                cost = next((c.get('energy_cost', 2) for c in obs['choices'] if c.get('action') == 'Defuse legacy risk'), 2)
                if type(s.get('energy')) in (int, float) and type(cost) in (int, float) and s['energy'] >= cost:
                    preferred = 'Defuse legacy risk'
            if preferred is None and 'Lay low and reduce risk' in offered and 'Lay low and reduce risk' not in done:
                preferred = 'Lay low and reduce risk'
            if preferred and action != preferred and not urgent_recovery:
                checks.append({'code': 'severe_risk_mitigation_pending', 'risk': self.risk,
                               'preferred_offered_action': preferred,
                               'prior_blowup_needs_response': len(self.incidents) > self.mitigated_incidents})
        for target in TARGETS.get(action, ()):
            old = self.zeros.get((s.get('level'), action, target))
            if old and old['count'] >= 2 and old['value'] == s.get(target):
                checks.append({'code': 'repeat_stalled_target', 'target': target, **old,
                               'meaning': 'Reconsider this target; other benefits/maintenance may still justify action.'})
        return checks

    def feed(self, row):
        if not isinstance(row, dict):
            self.unparseable_rows += 1
            return
        kind = row.get('kind')
        node = row.get('payload') or {}
        if not isinstance(node, dict):
            self.unparseable_rows += 1
            return
        node = node.get('delta', node)
        if not isinstance(node, dict):
            return
        call = node.get('tool_call') or {}
        cid = node.get('tool_call_id') or call.get('tool_call_id')
        if kind not in ('tool_call', 'tool_result') or not cid:
            return
        if (kind, cid) in self.seen:
            return
        self.seen.add((kind, cid))
        if kind == 'tool_call':
            name = str(call.get('name') or '')
            args = call.get('arguments') or {}
            try:
                args = json.loads(args) if isinstance(args, str) else args
            except ValueError:
                self.unparseable_rows += 1
                return
            if not isinstance(args, dict):
                return
            if 'guard_feedback.json' in json.dumps(args):
                self.read_requests += 1  # Request only; not proof of reading/compliance.
            if name.endswith('take_action') and self.previous:
                choice = args.get('choice')
                if args.get('session_id') != self.session_id:
                    self.warn('action_session_mismatch', call_id=cid)
                    return
                if self.expected_tool and name != self.expected_tool:
                    self.warn('tool_name_mismatch', actual=name, expected=self.expected_tool, call_id=cid)
                for check in self.check_choice(self.previous, choice):
                    self.warn(check.pop('code'), month=month(self.previous), choice=choice, call_id=cid, **check)
                self.pending[cid] = (copy.deepcopy(self.previous), choice)
            return
        name = str(node.get('tool_name') or '')
        if not (name.endswith('_observe') or name.endswith('take_action')):
            return  # File/code/handbook results need not be JSON simulator payloads.
        raw = (node.get('raw_output') or {}).get('result')
        try:
            raw = json.loads(raw) if isinstance(raw, str) else raw
        except ValueError:
            self.pending.pop(cid, None)
            self.unparseable_rows += 1
            return
        if not isinstance(raw, dict):
            self.pending.pop(cid, None)
            self.unparseable_rows += 1
            return
        if name.endswith('take_action'):
            if raw.get('success') is True:
                self.accepted.add(cid)
                if cid in self.pending:
                    before, choice = self.pending[cid]
                    action = next((c.get('action') for c in before.get('choices', []) if c.get('choice') == choice), None)
                    if action in ('Defuse legacy risk', 'Lay low and reduce risk'):
                        self.mitigations.add((month(before), action))
                        done = {a for m, a in self.mitigations if m == month(before)}
                        if {'Defuse legacy risk', 'Lay low and reduce risk'} <= done:
                            self.mitigated_incidents = len(self.incidents)
            else:
                self.pending.pop(cid, None)
        if name.endswith('_observe') and isinstance(raw.get('current_state'), dict):
            self.expected_tool = name[:-len('_observe')] + '_take_action'
            self.observe(raw)

    def development_context(self, next_review):
        obs = self.previous or {}
        current = stats(obs)
        level = current.get('level')
        role = LEVEL_ROLES.get(level)
        anchor = self.level_anchor if self.level_anchor and self.level_anchor['level'] == level else None
        deltas = {}
        if anchor:
            for k, value in anchor['pillars'].items():
                now = current.get(k)
                if type(value) in (int, float) and type(now) in (int, float):
                    deltas[k] = now - value
        failures = [w['month'] for w in self.warnings if w['code'] == 'review_without_promotion'
                    and w.get('level') == level and anchor and w['month'] >= anchor['month']]
        return {'level': level, 'scope_known': role is not None,
                'responsibility_scope': role[0] if role else 'unknown',
                'planning_direction': role[1] if role else 'Inspect the public handbook and current feedback; do not invent a level.',
                'first_observed_at_level_month': anchor['month'] if anchor else None,
                'observed_pillar_changes_at_this_level': deltas,
                'missed_reviews_observed_at_this_level': failures,
                'last_observed_level_change': self.last_level_change,
                'next_review': next_review,
                'remaining_review_windows': (48 - next_review) // 6 + 1 if next_review is not None else 0,
                'planning_horizon': 'next_review' if next_review is not None and level != 'L10' else 'survival_and_realizable_terminal_value',
                'instruction': 'On a level change, rebuild the joint Skill/Network/Output plan from current feedback, '
                               'actual offered opportunities, losses and realized gains. Do not transfer old thresholds '
                               'or rank gaps by raw magnitude. Role scope is a planning interpretation, not the hidden promotion formula.'}

    def report(self):
        obs = self.previous or {}
        m = month(obs)
        next_review = None
        if type(m) is int and 1 <= m <= 48 and obs.get('ending_score') is None:
            next_review = ((m - 1) // 6 + 1) * 6
            if next_review == m and m in self.reviews:
                next_review += 6
            if next_review > 48:
                next_review = None
        return {'schema_version': 1, 'session_id': self.session_id, 'revision': self.revision,
                'month': m, 'level': stats(obs).get('level'), 'risk_evidence': self.risk,
                'event_title': (obs.get('current_event') or {}).get('title'),
                'next_review': next_review, 'expected_action_tool': self.expected_tool,
                'development_context': self.development_context(next_review),
                'pillars': {k: stats(obs).get(k) for k in ('skill', 'network', 'output')},
                'candidate_checks': [{'choice': c['choice'], 'action': c.get('action'),
                                      'checks': self.check_choice(obs, c['choice'])}
                                     for c in obs.get('choices', []) if 'choice' in c],
                'recent_warnings': self.warnings[-12:], 'warning_count': len(self.warnings),
                'feedback_read_requests': self.read_requests,
                'unparseable_rows': self.unparseable_rows,
                'major_incidents': self.incidents,
                'incident_response_pending': len(self.incidents) > self.mitigated_incidents,
                'notice': 'Public evidence/policy checks only. No hidden promotion formula; no action interception. '
                          'Read requests and CORRECT text do not prove compliance.'}


def replay(path):
    guard = PublicGuard()
    for line in Path(path).read_text(encoding='utf-8').splitlines():
        if line.strip():
            try:
                row = json.loads(line)
            except ValueError:
                guard.unparseable_rows += 1
                continue
            guard.feed(row)
    return guard


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    inputs = parser.add_mutually_exclusive_group(required=True)
    inputs.add_argument('--events', type=Path)
    inputs.add_argument('--request', type=Path)
    args = parser.parse_args()
    if args.events:
        guard = replay(args.events)
    else:
        request = json.loads(args.request.read_text(encoding='utf-8'))
        guard = PublicGuard()
        for entry in request.get('history', []):
            guard.observe(entry['before'])
            guard.transition(entry['before'], entry['after'], entry['choice'], entry['success'])
            guard.observe(entry['after'])
        guard.observe(request['observation'])
    result = guard.report()
    if args.request and 'proposed_choice' in request:
        result['proposal_checks'] = guard.check_choice(request['observation'], request['proposed_choice'])
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
