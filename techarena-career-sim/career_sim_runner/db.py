"""Disabled legacy database interface; simulation results must come from official MCP."""


async def latest_session_id(db_path):
    raise RuntimeError('Direct simulator database access is disabled; use the bound official MCP session')


async def read_session_payload(db_path, session_id):
    raise RuntimeError('Direct simulator database access is disabled; use official MCP observations')


async def read_ending_score(db_path, session_id):
    raise RuntimeError('Direct simulator database access is disabled; use public MCP event evidence')
