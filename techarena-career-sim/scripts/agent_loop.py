"""Injectable public-MCP loop; no model calls or private simulator access."""
from collections.abc import Awaitable, Callable
from typing import Any

Tool = Callable[[str, dict[str, Any]], Awaitable[dict[str, Any]]]
Policy = Callable[[dict[str, Any]], tuple[int, str]]


class AgentLoop:
    def __init__(self, tool: Tool, policy: Policy):
        self.tool = tool
        self.policy = policy
        self.session_id: str | None = None
        self.steps = 0

    async def run(self, *, session_id: str | None = None, max_steps: int = 1000):
        if max_steps < 1:
            raise ValueError("max_steps must be positive")
        if session_id:
            if self.session_id and self.session_id != session_id:
                raise ValueError("Cannot replace an active session")
            self.session_id = session_id
        if not self.session_id:
            await self.tool("show_employee_handbook", {})
            created = await self.tool("new_game", {})
            if created.get("error") or not created.get("session_id"):
                raise RuntimeError("new_game did not return a session")
            self.session_id = created["session_id"]
        recoveries = 0
        for _ in range(max_steps):
            args = {"session_id": self.session_id}
            observation = await self.tool("observe", args)
            if observation.get("ending_score") is not None:
                return observation["ending_score"]
            if observation.get("error") or not observation.get("choices"):
                await self.tool("check_latest_logs", {**args, "count": 5})
                recoveries += 1
                if recoveries >= 2:
                    raise RuntimeError("No actionable observation after recovery")
                continue
            choice, notes = self.policy(observation)
            legal = {item["choice"] for item in observation["choices"]}
            if type(choice) is not int or choice not in legal:
                raise ValueError("Policy selected an unoffered integer choice")
            try:
                result = await self.tool("take_action", {**args, "choice": choice, "notes": str(notes)[:1000]})
            except (TimeoutError, ConnectionError):
                # Outcome is ambiguous: inspect logs and re-observe; never blind retry.
                result = {"success": False}
            if not result.get("success"):
                await self.tool("check_latest_logs", {**args, "count": 5})
                recoveries += 1
                if recoveries >= 2:
                    raise RuntimeError("Action recovery exhausted")
            else:
                recoveries = 0
                self.steps += 1
        raise RuntimeError("Step budget exhausted; game completion is unverified")
