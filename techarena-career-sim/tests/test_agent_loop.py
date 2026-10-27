"""Behavioral checks for public-tool execution, recovery and termination."""
import importlib.util
from pathlib import Path
import pytest

path = Path(__file__).resolve().parents[1] / "strategy_candidates/legacy-v9.1-before-score-standard-20261026/skills/decision/scripts/agent_loop.py"
spec = importlib.util.spec_from_file_location("agent_loop", path)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
AgentLoop = module.AgentLoop


@pytest.mark.asyncio
async def test_terminal_stops_without_action():
    calls = []
    async def tool(name, args):
        calls.append(name)
        return {"ending_score": {"completed": False, "grade": "D"}}
    agent = AgentLoop(tool, lambda obs: (1, "unused"))
    assert await agent.run(session_id="existing") == {"completed": False, "grade": "D"}
    assert calls == ["observe"]


@pytest.mark.asyncio
async def test_reject_unoffered_choice():
    async def tool(name, args):
        assert name == "observe"
        return {"choices": [{"choice": 7}]}
    with pytest.raises(ValueError, match="unoffered"):
        await AgentLoop(tool, lambda obs: (1, "bad index")).run(session_id="existing")


@pytest.mark.asyncio
async def test_timeout_recovers_without_resending():
    calls = []
    async def tool(name, args):
        calls.append((name, args))
        if name == "new_game":
            return {"session_id": "one"}
        if name == "observe":
            if sum(n == "observe" for n, _ in calls) == 1:
                return {"choices": [{"choice": 7}]}
            return {"ending_score": {"completed": True}}
        if name == "take_action":
            assert args["choice"] == 7 and len(args["notes"]) == 1000
            raise TimeoutError("response lost after commit")
        return {}
    agent = AgentLoop(tool, lambda obs: (7, "x" * 1200))
    assert await agent.run() == {"completed": True}
    assert [n for n, _ in calls] == ["show_employee_handbook", "new_game", "observe", "take_action", "check_latest_logs", "observe"]


@pytest.mark.asyncio
async def test_empty_choices_are_not_completion():
    async def tool(name, args):
        return {"choices": []}
    with pytest.raises(RuntimeError, match="No actionable"):
        await AgentLoop(tool, lambda obs: (1, "unused")).run(session_id="one")


@pytest.mark.asyncio
async def test_step_limit_is_not_completion():
    async def tool(name, args):
        return {"choices": [{"choice": 9}]} if name == "observe" else {"success": True}
    with pytest.raises(RuntimeError, match="completion is unverified"):
        await AgentLoop(tool, lambda obs: (9, "test")).run(session_id="one", max_steps=2)
