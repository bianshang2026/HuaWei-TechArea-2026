"""Start the real guarded stdio MCP against a temporary DB; no model requests."""
import asyncio
import json
import os
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fastmcp import Client
from fastmcp.client.transports import StdioTransport
from career_sim_runner.execution_guard import fingerprint


async def main():
    root = Path(__file__).resolve().parents[1]
    engine = Path(sys.executable).parent / ('career-emulator-engine-mcp.exe' if os.name == 'nt' else 'career-emulator-engine-mcp')
    with tempfile.TemporaryDirectory(prefix='career-execution-guard-') as directory:
        temp = Path(directory)
        env = {**os.environ, 'PYTHONUTF8': '1', 'CAREER_EMULATOR_DB': str(temp/'game.sqlite3'),
               'CAREER_EMULATOR_LOG_DIR': str(temp/'logs')}
        transport = StdioTransport(command=sys.executable,
                    args=['-X','utf8','-m','career_sim_runner.guarded_mcp','--engine-command',str(engine),
                          '--guard-directory',str(temp/'guard')], env=env, cwd=str(root), keep_alive=False)
        async with Client(transport) as client:
            tools = await client.list_tools()
            names = {t.name for t in tools}
            assert all(isinstance(t.description,str) and t.description for t in tools), 'JiuwenSwarm requires string tool descriptions'
            assert {'new_game','observe','take_action','show_employee_handbook','check_latest_logs','execution_guard_status'} <= names
            health = (await client.call_tool('execution_guard_status', {})).data
            assert health['enabled'] and health['engine_unmodified']
            created = (await client.call_tool('new_game', {})).data
            sid = created['session_id']
            before = (await client.call_tool('observe', {'session_id':sid})).data
            rejected = (await client.call_tool('take_action', {'session_id':sid,'choice':-987,'notes':'Offline invalid-choice test'})).data
            assert rejected['execution_guard']['blocked'] and rejected['execution_guard']['official_action_executed'] is False
            after = (await client.call_tool('observe', {'session_id':sid})).data
            assert fingerprint(after)==fingerprint(before)
            chosen = after['choices'][0]['choice']
            accepted = (await client.call_tool('take_action', {'session_id':sid,'choice':chosen,'notes':'Offline legal protocol action'})).data
            assert accepted['success'] is True
            updated = (await client.call_tool('observe', {'session_id':sid})).data
            assert updated['execution_guard']['version']=='execution-guard-1'
            feedback_delivered = bool(updated.get('events'))
            for _ in range(25):
                if feedback_delivered:
                    break
                assert updated['choices'], 'Game ended before testing public feedback delivery'
                choice = updated['choices'][0]['choice']
                result = (await client.call_tool('take_action', {'session_id':sid,'choice':choice,
                                                               'notes':'Offline public feedback delivery test'})).data
                assert result['success'] is True, result
                updated = (await client.call_tool('observe', {'session_id':sid})).data
                feedback_delivered = bool(updated.get('events'))
            assert feedback_delivered, 'Internal guard reads swallowed all official feedback'
            assert (await client.call_tool('observe', {'session_id':sid})).data['events'] == '', 'Feedback duplicated after delivery'
            # Public story paths can end before month3. Separate temporary test
            # sessions cover distinct legal paths, never production restarts or score search.
            quarterly_ready = False
            protocol_sessions = 1
            for pattern in range(6):
                if pattern:
                    sid = (await client.call_tool('new_game', {})).data['session_id']
                    protocol_sessions += 1
                    updated = (await client.call_tool('observe', {'session_id':sid})).data
                for step in range(40):
                    if 'Quarterly' in str(updated.get('current_event')):
                        quarterly_ready = True
                        break
                    offers = updated.get('choices') or []
                    if not offers:
                        break
                    chosen = offers[(pattern+step)%len(offers)] if pattern else offers[0]
                    result = (await client.call_tool('take_action', {'session_id':sid,'choice':chosen['choice'],
                                                                   'notes':'Offline protocol path, no score claim'})).data
                    assert result['success'] is True, result
                    updated = (await client.call_tool('observe', {'session_id':sid})).data
                if quarterly_ready:
                    break
            assert quarterly_ready, 'No public test path reached quarterly contract check'
            assert updated['decision_support']['contract']=='quarterly-review-1'
            chosen = next((c for c in updated['choices'] if c.get('action')=='Network maintenance'), updated['choices'][0])
            before_fingerprint = fingerprint(updated)
            rejected = (await client.call_tool('take_action', {'session_id':sid,'choice':chosen['choice'],
                                                              'notes':'Output is the smallest stat.'})).data
            assert rejected['execution_guard']['code']=='decision_review_required'
            updated = (await client.call_tool('observe', {'session_id':sid})).data
            assert fingerprint(updated)==before_fingerprint
            reasons = updated['decision_support']['action_reasons'][str(chosen['choice'])]
            reason = next(iter(reasons))
            alternate = next((c['choice'] for c in updated['choices'] if c['choice']!=chosen['choice']
                              and c.get('energy_cost',0)<=updated['current_state']['status']['energy']),None)
            notes = json.dumps({'goal':reasons[reason][0],'reason':reason,'alternative':alternate,
                                'why':'Offline contract test; compare an offered alternative without claiming optimality.'})
            accepted = (await client.call_tool('take_action', {'session_id':sid,'choice':chosen['choice'],'notes':notes})).data
            assert accepted['success'] is True
            updated = (await client.call_tool('observe', {'session_id':sid})).data
            if updated['current_event']['title']!='Quarterly main action':
                reserve = next(c for c in updated['choices'] if c.get('action')=='Reserve energy (no action)')
                alternate = next((c['choice'] for c in updated['choices'] if c['choice']!=reserve['choice']
                                  and c.get('energy_cost',0)<=updated['current_state']['status']['energy']),None)
                notes = json.dumps({'goal':'promotion','reason':'opportunity_cost','alternative':alternate,
                                    'why':'Finish this temporary protocol quarter; unused energy is not a gain.'})
                assert (await client.call_tool('take_action', {'session_id':sid,'choice':reserve['choice'],'notes':notes})).data['success']
                updated = (await client.call_tool('observe', {'session_id':sid})).data
            assert updated['current_event']['title']=='Quarterly main action'
            chosen = updated['choices'][0]
            reasons = updated['decision_support']['action_reasons'][str(chosen['choice'])]
            reason = next(iter(reasons))
            alternate = next((c['choice'] for c in updated['choices'] if c['choice']!=chosen['choice']),None)
            notes = json.dumps({'goal':reasons[reason][0],'reason':reason,'alternative':alternate,
                                'why':'Verify the main-action contract and original official response.'})
            assert (await client.call_tool('take_action', {'session_id':sid,'choice':chosen['choice'],'notes':notes})).data['success']
            print(json.dumps({'real_official_mcp':True,'transport':'stdio','tools':sorted(names),
                  'invalid_action_blocked':True,'state_unchanged_after_block':True,'legal_action_accepted':True,
                  'one_shot_public_feedback_delivered':True, 'feedback_not_duplicated':True,
                  'quarterly_narrative_blocked_before_execution':True,'structured_quarterly_action_accepted':True,
                  'structured_quarterly_main_action_accepted':True,
                  'temporary_protocol_sessions':protocol_sessions,
                  'temporary_database':True,'model_calls':0},ensure_ascii=False))


if __name__=='__main__':
    asyncio.run(main())
