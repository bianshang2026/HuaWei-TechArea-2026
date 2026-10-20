"""Drive JiuwenSwarm AgentServer over WebSocket."""

import asyncio
import json
import re
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import websockets

from career_sim_runner.constants import EMULATOR_MCP_TOOL_PREFIX, SUPPORTED_RUN_MODES
from career_sim_runner.models import InstallRecord, TokenUsage
from career_sim_runner.skill_contract import SubmissionError
from career_sim_runner.transcript import EventCallback, StreamCollector, _walk

SESSION_ID_RE = re.compile(r"SESSION_ID=([0-9a-fA-F]{8,})")
MAX_CONTINUATIONS = 20
_CAREER_MCP_PREFIX = EMULATOR_MCP_TOOL_PREFIX
_GAME_OVER_PREFIX = "GAME OVER:"


@dataclass
class DriveResult:
    """Outcome of one WebSocket play session."""

    exit_code: int
    termination_reason: str | None
    session_id: str | None
    token_usage: TokenUsage
    transcript: str
    events_path: Path
    transcript_path: Path


@dataclass
class _GameState:
    """Accumulated game state extracted from structured MCP tool results."""

    session_id: str | None = None
    alive: bool = True
    failed: bool = False
    game_over: bool = False
    last_month: int | None = None
    last_year: int | None = None

    @property
    def ended(self) -> bool:
        """Return whether the game has reached a terminal state."""
        return self.game_over or not self.alive or self.failed


def _parse_tool_result_payload(raw_output: dict[str, Any]) -> dict[str, Any] | None:
    """Parse the inner JSON result from a tool's raw_output."""
    result_str = raw_output.get("result")
    if isinstance(result_str, str):
        try:
            return json.loads(result_str)
        except (json.JSONDecodeError, ValueError):
            return None
    if isinstance(result_str, dict):
        return result_str
    return None


def _extract_game_signals(frame: dict[str, Any], state: _GameState) -> None:
    """Walk a frame and update game state from MCP tool result payloads."""
    for node in _walk(frame):
        if node.get("event_type") != "chat.tool_result":
            continue
        tool_name = str(node.get("tool_name") or "")
        if not tool_name.startswith(_CAREER_MCP_PREFIX):
            continue
        raw_output = node.get("raw_output")
        if not isinstance(raw_output, dict):
            continue
        parsed = _parse_tool_result_payload(raw_output)
        if parsed is None:
            continue

        action = tool_name[len(_CAREER_MCP_PREFIX) :]

        if action == "new_game":
            sid = parsed.get("session_id")
            if isinstance(sid, str) and sid:
                state.session_id = sid

        elif action == "observe":
            current_state = parsed.get("current_state") or {}
            sid = current_state.get("session_id") or parsed.get("session_id")
            if isinstance(sid, str) and sid:
                state.session_id = sid
            time_info = current_state.get("time") or {}
            if isinstance(time_info.get("current_month"), int):
                state.last_month = time_info["current_month"]
            if isinstance(time_info.get("current_year"), int):
                state.last_year = time_info["current_year"]
            flags = current_state.get("simulation_flags") or {}
            if (flags.get("alive") is False) or (flags.get("failed") is True):
                state.game_over = True

        elif action == "take_action":
            if parsed.get("success") is False:
                error_msg = str(parsed.get("error") or "")
                if error_msg.startswith(_GAME_OVER_PREFIX):
                    state.game_over = True

        if parsed.get("ending_score") is not None:
            state.game_over = True

        if state.game_over:
            state.failed = True
            state.alive = False


def build_play_prompt() -> str:
    """Build the prompt used for one headless playthrough."""
    return _load_prompt_template("play_headless.md")


def build_continue_prompt(game: _GameState | None = None) -> str:
    """Build the prompt used to resume an interrupted playthrough."""
    template = _load_prompt_template("play_headless_continue.md")
    if game is None or game.session_id is None:
        return template.replace("{session_id}", "unknown")
    month_str = str(game.last_month) if game.last_month is not None else "?"
    year_str = str(game.last_year) if game.last_year is not None else "?"
    return template.format(
        session_id=game.session_id,
        month=month_str,
        year=year_str,
    )


def _load_prompt_template(name: str) -> str:
    """Load a markdown prompt template shipped with the runner."""
    prompt_path = Path(__file__).resolve().parent / "prompts" / name
    return prompt_path.read_text(encoding="utf-8").strip()


def resolve_run_mode(install_record: InstallRecord) -> str:
    """Return the JiuwenSwarm execution mode requested by the manifest."""
    mode = str(install_record.manifest.get("mode") or "NOT GIVEN").strip()
    if mode in SUPPORTED_RUN_MODES:
        return mode
    raise SubmissionError(
        f"Unsupported JiuwenSwarm agent mode: \033[41m{mode}\033[0m\nSupported modes: {SUPPORTED_RUN_MODES}"
    )


def _build_envelope(prompt: str, session_id: str, mode: str) -> dict[str, Any]:
    """Build one E2A-like WebSocket envelope."""
    return {
        "request_id": f"ws_{uuid.uuid4().hex[:12]}",
        "session_id": session_id,
        "channel": "web",
        "method": "chat.send",
        "params": {
            "content": prompt,
            "query": prompt,
            "mode": mode,
            "work_mode": "work",  # Omitting this may activate legacy code in JiuwenSwarm in rare cases
        },
        "is_stream": True,
    }


async def check_backend(ws_url: str, timeout_s: float = 5.0) -> bool:
    """Return whether the AgentServer WebSocket is reachable."""
    try:
        async with websockets.connect(ws_url, open_timeout=timeout_s, close_timeout=1):
            return True
    except Exception:  # pylint: disable=broad-exception-caught
        return False


async def reload_agent_config(ws_url: str, timeout_s: float = 15.0) -> bool:
    """Send agent.reload_config to trigger skill hot-reload on the running instance."""
    envelope = {
        "request_id": f"reload_{uuid.uuid4().hex[:12]}",
        "session_id": "",
        "channel": "web",
        "method": "agent.reload_config",
        "params": {},
    }
    try:
        async with websockets.connect(ws_url, max_size=None, open_timeout=10) as ws:
            try:
                await asyncio.wait_for(ws.recv(), timeout=3)
            except asyncio.TimeoutError:
                pass
            await ws.send(json.dumps(envelope, ensure_ascii=False))
            deadline = asyncio.get_event_loop().time() + timeout_s
            while asyncio.get_event_loop().time() < deadline:
                try:
                    raw = await asyncio.wait_for(ws.recv(), timeout=timeout_s)
                except asyncio.TimeoutError:
                    break
                try:
                    frame = json.loads(raw)
                except json.JSONDecodeError:
                    continue
                if frame.get("request_id") == envelope["request_id"]:
                    body = frame.get("body", frame)
                    result = body.get("result", body)
                    return bool(str(result.get("reloaded")).lower() in ["true", "1", "yes", "ok"])
    except Exception as e:  # pylint: disable=broad-exception-caught
        raise ConnectionError(
            "\033[41mFailed to reload JiuwenSwarm agent config, is the service started?\033[0m"
        ) from e
    return False


def _has_ended(game: _GameState) -> bool:
    """Return whether the game has reached a terminal state.

    Only structured MCP signals (via ``_GameState``) are authoritative.
    Transcript text is agent-controlled and must not be trusted.
    """
    return game.ended


async def request_interrupt(ws_url: str, session_id: str, mode: str, timeout_s: float = 12) -> bool:
    """Request cancellation of this conversation and require a correlated acknowledgement.

    An acknowledgement is backend evidence, not a guarantee about an in-flight
    provider request or its billing. Never use chat.send for cancellation.
    """
    rid = f"stop_{uuid.uuid4().hex[:12]}"
    envelope = {"request_id": rid, "session_id": session_id, "channel": "web",
                "method": "chat.interrupt", "params": {"mode": mode, "intent": "cancel"}}
    try:
        async with websockets.connect(ws_url, max_size=4 * 1024 * 1024, open_timeout=5, close_timeout=1) as ws:
            await ws.send(json.dumps(envelope))
            deadline = asyncio.get_running_loop().time() + timeout_s
            while asyncio.get_running_loop().time() < deadline:
                frame = json.loads(await asyncio.wait_for(ws.recv(), max(.01, deadline - asyncio.get_running_loop().time())))
                nodes = _walk(frame)
                if not any(n.get('request_id') == rid for n in nodes):
                    continue
                for node in nodes:
                    if node.get('event_type') == 'chat.interrupt_result':
                        return node.get('success') is True
    except (OSError, ValueError, TimeoutError, websockets.exceptions.WebSocketException):
        pass
    return False


async def drive(
    ws_url: str,
    prompt: str,
    session_id: str,
    mode: str,
    timeout_s: float,
    log_dir: Path,
    on_event: EventCallback | None = None,
    checkpoint: dict | None = None,
) -> DriveResult:
    """Drive a bound experiment with durable progress and observable limits."""
    from career_sim_runner.harness import RunLimits, RunTracker

    limits = RunLimits.from_env()
    tracker = RunTracker(log_dir, session_id, checkpoint)
    tracker.data['mode'] = mode
    game = _GameState(session_id=tracker.data.get('session_id'),
                      last_month=tracker.data.get('last_month'), last_year=tracker.data.get('last_year'))
    loop = asyncio.get_running_loop()
    started = last_frame = last_progress = loop.time()
    reason = None
    exit_code = 0
    sent = False
    continuations = 0
    skip_next_e2a_complete = False

    def feed(record):
        nonlocal last_progress
        tracker.event(record)
        if tracker.progress_changed:
            last_progress = loop.time()
        if on_event is not None:
            on_event(record)

    collector = StreamCollector(log_dir=log_dir, on_event=feed)
    try:
        async with websockets.connect(ws_url, max_size=16 * 1024 * 1024, open_timeout=10, close_timeout=1) as ws:
            if timeout_s <= 0:
                raise ValueError('timeout_s must be positive')
            sent = True  # A failed send may still have delivered the request.
            await ws.send(json.dumps(_build_envelope(prompt, session_id, mode), ensure_ascii=False))
            while True:
                now = loop.time()
                reason = tracker.reason(limits, idle_seconds=now-last_frame, no_progress_seconds=now-last_progress)
                if now-started >= timeout_s:
                    reason = 'wall_time_limit'
                if reason:
                    break
                try:
                    raw = await asyncio.wait_for(ws.recv(), timeout=min(1, max(.01, timeout_s-(now-started))))
                except asyncio.TimeoutError:
                    continue
                last_frame = loop.time()
                tracker.data['last_activity_at'] = datetime.now(timezone.utc).isoformat()
                try:
                    frame = json.loads(raw)
                except (json.JSONDecodeError, TypeError):
                    continue  # Non-JSON text is not trusted session/score evidence.
                collector.feed_frame(frame)
                _extract_game_signals(frame, game)
                tracker.data['usage'] = collector.totals.to_dict()
                tracker.data['usage_available'] = collector.totals.total_tokens > 0
                tracker.flush()
                kind = str(frame.get('response_kind') or '')
                if kind == 'e2a.error' or frame.get('status') == 'failed':
                    reason = 'backend_error'
                    break
                if frame.get('is_final') and kind == 'e2a.complete':
                    if skip_next_e2a_complete:
                        skip_next_e2a_complete = False
                        continue
                    if _has_ended(game):
                        break
                    if not tracker.data.get('session_id'):
                        reason = 'unbound_session'
                        break
                    if continuations >= MAX_CONTINUATIONS:
                        reason = 'max_continuations'
                        break
                    continuations += 1
                    await ws.send(json.dumps(_build_envelope(build_continue_prompt(game), session_id, mode), ensure_ascii=False))
                    skip_next_e2a_complete = True
                else:
                    skip_next_e2a_complete = False
    except Exception as exc:  # Keep evidence on transport, callback and binding failures.
        reason = f'exception:{type(exc).__name__}'
        import traceback
        # Store source locations and file paths, never raw provider error text.
        tracker.data['error_detail'] = {
            'type': type(exc).__name__,
            'errno': getattr(exc, 'errno', None),
            'winerror': getattr(exc, 'winerror', None),
            'file': str(getattr(exc, 'filename', '') or ''),
            'locations': [{'file': f.filename, 'line': f.lineno, 'function': f.name}
                          for f in traceback.extract_tb(exc.__traceback__)]}
    finally:
        if reason or not _has_ended(game):
            reason = reason or 'incomplete'
            exit_code = 1
            tracker.data.update(status='stopping', termination_reason=reason)
            # Cancellation must run even if the checkpoint remains unwritable.
            acknowledged = await request_interrupt(ws_url, session_id, mode) if sent else False
            tracker.data['stop_status'] = 'acknowledged' if acknowledged else ('unconfirmed' if sent else 'not_started')
            tracker.data['status'] = 'stopped' if acknowledged else 'needs_attention'
        else:
            tracker.data.update(status='finished', stop_status='not_needed', termination_reason=None)
        try:
            collector.finalize()
        except OSError as exc:
            tracker.data['log_write_error'] = type(exc).__name__
        tracker.data['usage'] = collector.totals.to_dict()
        try:
            tracker.flush()
        except OSError as exc:
            # Stdout is independently captured by the console job log.
            print(f'Harness checkpoint write failed: {type(exc).__name__}; '
                  f'stop_status={tracker.data.get("stop_status")}', flush=True)
        if tracker.data.get('error_detail'):
            print('Harness error detail: ' + json.dumps(tracker.data['error_detail']), flush=True)
    assert collector.events_path is not None and collector.transcript_path is not None
    return DriveResult(exit_code=exit_code, termination_reason=reason,
                       session_id=tracker.data.get('session_id'), token_usage=collector.totals,
                       transcript=collector.transcript, events_path=collector.events_path,
                       transcript_path=collector.transcript_path)
