"""Portable public-observation adapter. Reads one JSON request; writes one JSON result.

No network, model, simulator, subprocess, database, or state-file access.
The caller persists returned state in its own workspace, outside the Skill folder.
"""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import runpy
import sys

core = runpy.run_path(str(Path(__file__).with_name('decision_core.py')))


def signature(observation):
    value = {key: observation.get(key) for key in ('current_state', 'current_event', 'choices')}
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


def validate_observation(observation):
    if not isinstance(observation, dict):
        raise ValueError('observation must be a public JSON object')
    current = observation['current_state']
    if not isinstance(current['session_id'], str) or not current['session_id']:
        raise ValueError('Public session_id is required')
    if type(current['time']['current_month']) is not int or not isinstance(current['status'], dict):
        raise ValueError('Invalid public time or status')
    if not isinstance(observation['choices'], list):
        raise ValueError('Public choices must be a list')
    identifiers = set()
    for choice in observation['choices']:
        if type(choice['choice']) is not int or choice['choice'] in identifiers:
            raise ValueError('Public choices must have unique integer identifiers')
        identifiers.add(choice['choice'])
        cost = choice.get('energy_cost', 0)
        if type(cost) not in (int, float) or cost < 0:
            raise ValueError('Invalid public energy cost')
    if type(current['status'].get('energy', 0)) not in (int, float):
        raise ValueError('Invalid public energy')


def observe(state, observation):
    validate_observation(observation)
    current = observation['current_state']
    if state['session_id'] != current['session_id']:
        raise ValueError('Cross-session state is prohibited')
    month = current['time']['current_month']
    if month < state.get('last_month', month):
        raise ValueError('Observation would rewind recorded progress')
    state['last_month'] = month
    previous_level = state.get('level')
    level = current['status'].get('level')
    if previous_level != level:
        state['development_results'] = []
    state['level'] = level
    core['remember_review'](state, observation, previous_level)
    text = str(observation.get('events') or '')
    for words, severity in ((('自求多福', '雷全要炸'), 'critical'),
                            (('积攒了不少风险',), 'high'), (('有点风险',), 'some'), (('干得还不错',), 'calm')):
        if any(word in text for word in words):
            state['risk'] = severity
            break
    state['last_observation'] = signature(observation)


def check(state, observation, arguments):
    if observation.get('ending_score') is not None:
        return 'game_ended'
    if arguments.get('session_id') != state['session_id']:
        return 'session_mismatch'
    if type(arguments.get('choice')) is not int:
        return 'choice_type'
    choice = next((c for c in observation['choices'] if c['choice'] == arguments['choice']), None)
    if choice is None:
        return 'choice_unavailable'
    if choice.get('energy_cost', 0) > observation['current_state']['status'].get('energy', 0):
        return 'energy_exceeded'
    notes = arguments.get('notes', '')
    if not isinstance(notes, str) or len(notes) > 1000:
        return 'notes_length'
    result = core['assess'](state, observation, arguments)
    return result[0] if result else None


def process(request):
    operation = request.get('operation', 'observe')
    observation = request['observation']
    validate_observation(observation)
    sid = observation['current_state']['session_id']
    raw_state = request.get('state')
    if raw_state is not None and not isinstance(raw_state, dict):
        raise ValueError('state must be a controller JSON object')
    state = deepcopy(raw_state) if raw_state is not None else {
        'schema': 'public-controller-1', 'session_id': sid, 'actions_accepted': 0, 'risk': 'unknown'}
    if state.get('schema') != 'public-controller-1' or state.get('session_id') != sid:
        raise ValueError('Incompatible or cross-session state')
    if type(state.get('actions_accepted')) is not int or state['actions_accepted'] < 0:
        raise ValueError('Invalid recorded action count')
    recorded = False
    replay = False
    if operation == 'observe':
        observe(state, observation)
    elif operation == 'transition':
        after, arguments = request['after'], request['arguments']
        if not isinstance(arguments, dict):
            raise ValueError('arguments must be an actual tool-argument object')
        validate_observation(after)
        if after['current_state']['session_id'] != sid or arguments.get('session_id') != sid:
            raise ValueError('Cross-session transition is prohibited')
        if after['current_state']['time']['current_month'] < observation['current_state']['time']['current_month']:
            raise ValueError('Transition would rewind public time')
        sequence = request['sequence']
        if type(sequence) is not int or sequence <= 0:
            raise ValueError('sequence must be a positive integer')
        result = request['official_result']
        if not isinstance(result, dict) or result.get('success') is not True:
            raise ValueError('Only an explicit successful official response may be recorded')
        receipt = hashlib.sha256(json.dumps([observation, arguments, after, result],
                                           ensure_ascii=False, sort_keys=True).encode()).hexdigest()
        previous = state.get('last_receipt') or {}
        if sequence == state['actions_accepted'] and previous.get('sha256') == receipt:
            if state.get('last_observation') != signature(after):
                raise ValueError('Duplicate transition no longer matches latest observation')
            replay = True
        else:
            if sequence != state['actions_accepted'] + 1:
                raise ValueError('Out-of-order or conflicting transition')
            if state.get('last_observation') != signature(observation):
                raise ValueError('Observe the exact public before-state first')
            if type(arguments.get('choice')) is not int:
                raise ValueError('Recorded choice must be an integer')
            choice = next((c for c in observation['choices'] if c['choice'] == arguments['choice']), None)
            if choice is None:
                raise ValueError('Recorded choice was not publicly offered')
            valid_review = core['quarterly'](observation) and check(state, observation, arguments) is None
            core['remember_transition'](state, observation, choice, after)
            if valid_review:
                core['accepted_review'](state, observation, arguments, after)
            state['actions_accepted'] = sequence
            state['last_receipt'] = {'sequence': sequence, 'sha256': receipt}
            observe(state, after)
            recorded = True
        observation = after
    else:
        raise ValueError('operation must be observe or transition')
    proposals = request.get('proposals', [])
    if not isinstance(proposals, list) or any(not isinstance(p, dict) for p in proposals):
        raise ValueError('proposals must be a list of argument objects')
    checked = []
    for proposal in proposals:
        code = check(state, observation, proposal)
        checked.append({'choice': proposal.get('choice'), 'passes_covered_checks': code is None, 'code': code})
    return {'state': state, 'decision_support': core['context'](state, observation),
            'proposals': checked, 'transition_recorded': recorded, 'duplicate_transition': replay,
            'official_action_executed': False,
            'limits': 'Public facts and covered checks only. No optimality guarantee or simulator dispatch. '
                      'Caller must persist returned state; local proxy has additional execution checks.'}


def main():
    try:
        raw = sys.stdin.read(8_000_001)
        if len(raw) > 8_000_000:
            raise ValueError('Request too large')
        request = json.loads(raw)
        if not isinstance(request, dict):
            raise ValueError('Request must be a JSON object')
        print(json.dumps(process(request), ensure_ascii=False, allow_nan=False))
    except (ValueError, TypeError, KeyError, IndexError) as error:
        print(json.dumps({'error': type(error).__name__, 'detail': str(error),
                          'official_action_executed': False}, ensure_ascii=False))
        return 2
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
