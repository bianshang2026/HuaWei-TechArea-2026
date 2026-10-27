"""Track displayed public feedback separately from action-relevant state fingerprints."""
import hashlib
import json


def fingerprint(observation):
    # Feedback may be consumed by observe; state, event, choices and ending remain binding.
    stable = {key: value for key, value in observation.items() if key not in ('events', 'warning')}
    return hashlib.sha256(json.dumps(stable, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def feedback_signatures(observation):
    messages = set()
    for key in ('events', 'warning'):
        value = observation.get(key)
        if value:
            for item in value if isinstance(value, list) else [value]:
                messages.add(json.dumps(item, sort_keys=True, ensure_ascii=False))
    return messages


def delivered(sid, observation, memory):
    token = fingerprint(observation)
    previous = memory.get(sid, {})
    known = previous.get('feedback', set()) if previous.get('token') == token else set()
    memory[sid] = {'token': token, 'feedback': known | feedback_signatures(observation)}
    return {'session_id': sid, 'observation': observation, 'observation_id': token}


def new_feedback(sid, observation, memory):
    previous = memory.get(sid, {})
    known = previous.get('feedback', set()) if previous.get('token') == fingerprint(observation) else set()
    return bool(feedback_signatures(observation) - known)
