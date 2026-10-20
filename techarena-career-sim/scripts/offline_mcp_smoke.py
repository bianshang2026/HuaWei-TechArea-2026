"""No-model smoke test against the real in-process public MCP server."""
import asyncio
import importlib.util
import json
import logging
from contextlib import contextmanager
import os
from pathlib import Path
import tempfile


@contextmanager
def smoke_directory():
    with tempfile.TemporaryDirectory(prefix="career-mcp-") as directory:
        try:
            yield directory
        finally:
            # Windows cannot remove logs while the engine FileHandler is open.
            logging.shutdown()


async def main():
    root = Path(__file__).resolve().parents[1]
    with smoke_directory() as directory:
        os.environ["CAREER_EMULATOR_DB"] = str(Path(directory) / "smoke.sqlite3")
        os.environ["CAREER_EMULATOR_LOG_DIR"] = str(Path(directory) / "logs")
        from fastmcp import Client
        from career_emulator.server import mcp_server
        spec = importlib.util.spec_from_file_location("agent_loop", root / "solution/skills/decision/scripts/agent_loop.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        async with Client(mcp_server) as client:
            tools = {tool.name for tool in await client.list_tools()}
            required = {"new_game", "observe", "take_action", "check_latest_logs", "show_employee_handbook"}
            if not required <= tools:
                raise RuntimeError("Missing public MCP tools")
            async def call(name, arguments):
                result = await client.call_tool(name, arguments)
                if result.is_error:
                    raise RuntimeError("MCP call failed: " + name)
                if isinstance(result.data, dict):
                    return result.data
                return {"text": str(result.data)}
            # This policy checks the protocol only; it makes no strategy claim.
            agent = module.AgentLoop(call, lambda obs: (min(obs["choices"], key=lambda item: item.get("energy_cost", 0))["choice"], "Offline protocol smoke; minimum-cost legal choice."))
            ending = await agent.run(max_steps=1000)
            logs = await call("check_latest_logs", {"session_id": agent.session_id, "count": 3})
            print(json.dumps({"tools": sorted(required), "actions": agent.steps, "ending_score": ending, "logs_readable": bool(logs)}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    asyncio.run(main())
