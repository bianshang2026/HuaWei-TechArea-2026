"""No-model protocol check through the unmodified official executable and five MCP tools."""
import asyncio
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile


def identity(observation):
    data = {key: observation.get(key) for key in ('current_state', 'current_event', 'choices')}
    return hashlib.sha256(json.dumps(data, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


async def main():
    from fastmcp import Client
    from fastmcp.client.transports import StdioTransport
    root = Path(__file__).resolve().parents[1]
    engine = Path(sys.executable).parent / ('career-emulator-engine-mcp.exe' if os.name == 'nt' else 'career-emulator-engine-mcp')
    with tempfile.TemporaryDirectory(prefix='career-official-mcp-') as directory:
        temp = Path(directory)
        environment = {**os.environ, 'PYTHONUTF8': '1', 'CAREER_EMULATOR_DB': str(temp / 'game.sqlite3'),
                       'CAREER_EMULATOR_LOG_DIR': str(temp / 'logs')}
        transport = StdioTransport(command=str(engine), args=['--update', 'skip'], env=environment,
                                   cwd=str(root), keep_alive=False)
        async with Client(transport) as client:
            tools = {tool.name for tool in await client.list_tools()}
            required = {'new_game', 'observe', 'take_action', 'check_latest_logs', 'show_employee_handbook'}
            if tools != required:
                raise RuntimeError('Expected exactly the five official MCP tools')

            async def call(name, arguments):
                result = await client.call_tool(name, arguments)
                if result.is_error:
                    raise RuntimeError('Official MCP failed: ' + name)
                return result.data

            handbook = await call('show_employee_handbook', {})
            created = await call('new_game', {})
            sid = created['session_id']
            before = await call('observe', {'session_id': sid})
            try:
                invalid = await call('take_action', {'session_id': sid, 'choice': -987654,
                                                     'notes': 'Offline invalid-choice protocol check.'})
                if isinstance(invalid, dict) and invalid.get('success') is True:
                    raise AssertionError('Invalid choice unexpectedly accepted')
            except Exception as error:
                if isinstance(error, AssertionError):
                    raise
            unchanged = await call('observe', {'session_id': sid})
            if identity(unchanged) != identity(before):
                raise RuntimeError('Invalid choice changed the official public state')
            offer = unchanged['choices'][0]
            actual = await call('take_action', {'session_id': sid, 'choice': offer['choice'],
                                               'notes': 'No-model official protocol check; not a strategy benchmark.'})
            after = await call('observe', {'session_id': sid})
            logs = await call('check_latest_logs', {'session_id': sid, 'count': 3})
            assert actual.get('success') is True and after['current_state']['session_id'] == sid
            assert 'execution_guard' not in after and 'decision_support' not in after
            print(json.dumps({'official_executable': str(engine), 'transport': 'stdio', 'tools': sorted(tools),
                              'temporary_database': True, 'handbook_readable': bool(handbook),
                              'invalid_choice_did_not_mutate': True, 'legal_action_accepted': True,
                              'logs_readable': bool(logs), 'no_proxy_or_extra_fields': True,
                              'model_calls': 0, 'strategy_score_claimed': False}, ensure_ascii=False))


if __name__ == '__main__':
    asyncio.run(main())
