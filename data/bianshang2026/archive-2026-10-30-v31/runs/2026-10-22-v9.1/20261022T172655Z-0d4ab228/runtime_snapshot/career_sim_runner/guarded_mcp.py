"""Local MCP boundary: validate before forwarding to the unmodified official server."""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import os
from pathlib import Path

import portalocker
from fastmcp import Client, FastMCP
from fastmcp.client.transports import StdioTransport
from fastmcp.server.middleware import Middleware
from fastmcp.tools.tool import ToolResult

from career_sim_runner.execution_guard import (
    VERSION, copy_observation, decide, fingerprint, learn_transition, new_state,
    reject, remember_observation,
)
from career_sim_runner.harness import atomic_json, utc_now


def payload(result):
    value = getattr(result, 'data', None) or getattr(result, 'structured_content', None)
    if isinstance(value, dict):
        return value
    for block in getattr(result, 'content', []):
        if getattr(block, 'type', '') == 'text':
            try:
                value = json.loads(block.text)
            except (ValueError, TypeError):
                continue
            if isinstance(value, dict):
                return value
    raise ValueError('Expected a public JSON object')


def reply(value):
    return ToolResult(content=json.dumps(value, ensure_ascii=False), structured_content=value)


class GuardMiddleware(Middleware):
    def __init__(self, backend, directory, *, require_review=False):
        self.backend = backend
        self.directory = Path(directory)
        self.directory.mkdir(parents=True, exist_ok=True)
        self.mutex = asyncio.Lock()
        self.require_review = require_review

    def state_path(self, sid):
        return self.directory / (hashlib.sha256(sid.encode()).hexdigest() + '.json')

    def load(self, sid):
        path = self.state_path(sid)
        state = json.loads(path.read_text(encoding='utf-8')) if path.exists() else new_state(sid)
        if state.get('version') != VERSION or state.get('session_id') != sid:
            raise ValueError('Guard state version/session mismatch')
        return state

    def save(self, state):
        atomic_json(self.state_path(state['session_id']), state)

    def audit(self, sid, event, **data):
        with self.state_path(sid).with_suffix('.jsonl').open('a', encoding='utf-8') as f:
            f.write(json.dumps({'time': utc_now(), 'session_id': sid, 'event': event, **data}, ensure_ascii=False) + '\n')

    async def fresh(self, sid):
        result = await self.backend.call_tool('observe', {'session_id': sid})
        return payload(result)

    def capture_feedback(self, state, observed):
        # Official observe drains one-shot public messages. Internal reads must
        # retain their exact text until the next model-facing observation.
        text = observed.get('events')
        if text:
            state.setdefault('pending_feedback', []).append({
                'events': text, 'time': observed['current_state'].get('time'),
                'fingerprint': fingerprint(observed)})

    def deliver_feedback(self, state, observed):
        result = copy_observation(observed, state)
        queued = state.get('pending_feedback', [])
        if queued:
            result['events'] = '\n\n'.join(item['events'] for item in queued)
            result['execution_guard']['public_feedback_sources'] = [
                {'time': item['time'], 'fingerprint': item['fingerprint']} for item in queued]
            state['pending_feedback'] = []
        return result

    async def on_call_tool(self, context, call_next):
        name = context.message.name
        if name not in ('take_action', 'observe'):
            return await call_next(context)
        args = context.message.arguments or {}
        sid = args.get('session_id')
        if not isinstance(sid, str) or not sid:
            return reply({'success': False, 'error': 'EXECUTION_GUARD: missing session_id',
                          'execution_guard': {'version': VERSION, 'blocked': True, 'terminal': True,
                                              'code': 'missing_session', 'official_action_executed': False}})
        async with self.mutex:
            try:
                with portalocker.Lock(self.state_path(sid).with_suffix('.lock'), timeout=0):
                    state = self.load(sid)
                    state['decision_review_required'] = self.require_review
                    if name == 'observe':
                        observed = payload(await call_next(context))
                        self.capture_feedback(state, observed)
                        # On resume, only a changed public phase can resolve an uncertain dispatch.
                        if state.get('inflight'):
                            if fingerprint(observed) == state['inflight']:
                                denied = reject(state, 'ambiguous_action', '上一个动作是否执行仍不明确，停止以免重复。', terminal=True)
                                self.save(state)
                                return reply(denied)
                            state['inflight'] = None
                        remember_observation(state, observed, exposed=True)
                        delivered = self.deliver_feedback(state, observed)
                        self.audit(sid, 'observation_delivered', public_observation=delivered)
                        self.save(state)
                        return reply(delivered)
                    before = await self.fresh(sid)
                    self.capture_feedback(state, before)
                    remember_observation(state, before)
                    decision = decide(state, before, args)
                    if decision is None and state.get('pending_feedback'):
                        decision = ('observation_required', '有尚未读到的官方公开反馈，请先observe再决定。', False)
                    if decision is None and self.require_review:
                        from career_sim_runner.decision_review import assess
                        decision = assess(state, before, args)
                    if decision:
                        denied = reject(state, decision[0], decision[1], terminal=decision[2])
                        self.audit(sid, 'blocked', guard=denied['execution_guard'],
                                   choice=args.get('choice'), fingerprint=fingerprint(before), public_observation=before)
                        self.save(state)
                        return reply(denied)
                    choice = next(c for c in before['choices'] if c['choice'] == args['choice'])
                    state['inflight'] = fingerprint(before)
                    self.save(state)  # Durable marker and audit must succeed BEFORE simulator mutation.
                    self.audit(sid, 'dispatch', choice=choice['choice'], action=choice.get('action'),
                               month=before['current_state']['time'].get('current_month'),
                               status=before['current_state']['status'], public_observation=before)
                    try:
                        result = await call_next(context)
                    except Exception:
                        self.audit(sid, 'ambiguous_dispatch')
                        denied = reject(state, 'ambiguous_action', '官方动作结果不明确，已停止以免重复。', terminal=True)
                        denied['execution_guard']['official_action_executed'] = 'unknown'
                        self.save(state)
                        return reply(denied)
                    actual = payload(result)
                    state['last_exposed'] = None
                    after = None
                    if actual.get('success') is True:
                        after = await self.fresh(sid)
                        self.capture_feedback(state, after)
                        learn_transition(state, before, choice, after)
                        remember_observation(state, after)
                        if self.require_review:
                            from career_sim_runner.decision_review import accepted_review
                            accepted_review(state, before, args, after)
                        state['actions_accepted'] += 1
                        state['rejections'] = 0
                    state['inflight'] = None
                    self.audit(sid, 'result', success=actual.get('success'), actions_accepted=state['actions_accepted'],
                               official_result=actual, public_observation=after)
                    self.save(state)
                    return result  # Preserve the original official action result.
            except Exception as exc:
                # Never forward after missing/corrupt state, lock conflict, or failed evidence writes.
                return reply({'success': False, 'error': 'EXECUTION_GUARD: 校验状态不可用，停止：' + type(exc).__name__,
                              'execution_guard': {'version': VERSION, 'blocked': True, 'terminal': True,
                                                  'code': 'guard_unavailable', 'session_id': sid,
                                                  'official_action_executed': 'unknown'}})


async def serve(engine_command, directory, runtime_revision=None):
    client = Client(StdioTransport(command=engine_command, args=['--update', 'skip'], env=dict(os.environ), keep_alive=False))
    async with client:
        server = FastMCP.as_proxy(client, name='career-emulator-engine')
        server.add_middleware(GuardMiddleware(client, directory, require_review=True))

        @server.tool(description='Read local execution guard status. Runtime revision: ' + str(runtime_revision))
        def execution_guard_status() -> dict:
            """Read local execution guard status without starting a game or calling a model."""
            return {'version': VERSION, 'enabled': True, 'local_only': True,
                    'engine_unmodified': True, 'state_directory': str(directory),
                    'decision_contract': 'quarterly-review-1',
                    'implementation_sha256': runtime_revision}

        await server.run_async(transport='stdio', show_banner=False)


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--engine-command', required=True)
    p.add_argument('--guard-directory', required=True)
    p.add_argument('--runtime-revision')
    args = p.parse_args()
    asyncio.run(serve(args.engine_command, Path(args.guard_directory), args.runtime_revision))


if __name__ == '__main__':
    main()
