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
from career_sim_runner.agent_loop import ContinuationLedger, ToolNameMonitor, compact_memory, restored_usage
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

    def bind(self, sid):
        if self.session_id and self.session_id != sid:
            raise ValueError('Simulator session changed inside the active game loop')
        self.session_id = sid

    @property
    def ended(self) -> bool:
        """Return whether the game has reached a terminal state."""
        return self.game_over or not self.alive or self.failed


def _parse_tool_result_payload(raw_output: dict[str, Any]) -> dict[str, Any] | None:
    """Parse the inner JSON result from a tool's raw_output."""
    result_str = raw_output.get("result")
    if isinstance(result_str, str):
        try:
            parsed = json.loads(result_str)
            return parsed if isinstance(parsed, dict) else None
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
                state.bind(sid)

        elif action == "observe":
            current_state = parsed.get("current_state") or {}
            sid = current_state.get("session_id") or parsed.get("session_id")
            if isinstance(sid, str) and sid:
                state.bind(sid)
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

        if isinstance(parsed.get("ending_score"), dict) and parsed["ending_score"]:
            state.game_over = True

        if state.game_over:
            ending = parsed.get('ending_score') or {}
            state.failed = ending.get('completed') is not True
            state.alive = False


def build_play_prompt() -> str:
    """Build the prompt used for one headless playthrough."""
    prompt = _load_prompt_template("play_headless.md")
    import os
    if os.environ.get('CAREER_EXECUTION_SMOKE') == '1':
        from career_sim_runner.execution_smoke import SMOKE_PROMPT
        prompt = SMOKE_PROMPT + '\n\n' + prompt
    return prompt


def build_continue_prompt(game: _GameState | None = None, public_memory: dict | None = None, last_action: dict | None = None) -> str:
    """Resume with bounded prior public facts, avoiding unconditional log dumps."""
    game = game or _GameState()
    memory = compact_memory(public_memory or {})
    if isinstance(last_action, dict):
        memory['last_action'] = {key: last_action.get(key) for key in ('choice', 'pending', 'accepted')}
        notes = str(last_action.get('notes') or '')
        memory['last_action']['notes'] = notes[:180]
        memory['last_action']['notes_truncated'] = len(notes) > 180
    return _load_prompt_template('play_headless_continue.md').format(
        session_id=game.session_id or 'unknown',
        month=game.last_month if game.last_month is not None else '?',
        year=game.last_year if game.last_year is not None else '?',
        memory=json.dumps(memory, ensure_ascii=False, separators=(',', ':')),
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
    """Build one E2A-like WebSocket envelope in the competition's agent mode only."""
    if mode not in SUPPORTED_RUN_MODES:
        raise SubmissionError('Only agent mode is permitted for this competition')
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


async def check_guard_backend(ws_url: str, timeout_s: float = 30) -> bool:
    """Ask the backend for registered MCP tools; never send a model prompt."""
    from career_sim_runner.guard_config import profile
    revision = profile().get('implementation_sha256')
    rid = 'guard_preflight_' + uuid.uuid4().hex[:12]
    request = {'request_id': rid, 'session_id': '', 'channel': 'web', 'method': 'command.mcp',
               'params': {'action': 'list_tools', 'name': 'career-emulator-engine'}}
    try:
        async with websockets.connect(ws_url, max_size=4*1024*1024, open_timeout=5, close_timeout=1) as ws:
            await ws.send(json.dumps(request))
            loop = asyncio.get_running_loop()
            deadline = loop.time() + timeout_s
            while loop.time() < deadline:
                frame = json.loads(await asyncio.wait_for(ws.recv(), max(.01, deadline-loop.time())))
                if frame.get('request_id') != rid:
                    continue
                for node in _walk(frame):
                    if any(str(tool.get('name', '')).endswith('execution_guard_status')
                            and (not revision or revision in str(tool.get('description', '')))
                           for tool in node.get('tools', []) if isinstance(tool, dict)):
                        return True
                return False
    except Exception:
        return False
    return False


async def reload_agent_config(ws_url: str, timeout_s: float = 15.0) -> bool:
    """Send agent.reload_config to trigger skill hot-reload on the running instance."""
    from career_sim_runner.guard_config import profile
    from career_sim_runner.paths import jiuwenswarm_config_path, last_drive_session_path
    from ruamel.yaml import YAML
    params = {}
    if profile().get('enabled'):
        # JiuwenSwarm deduplicates reloads using its cached config. Supply the saved
        # snapshot explicitly so a changed MCP command cannot be mistaken for a no-op.
        params['config'] = YAML(typ='safe').load(jiuwenswarm_config_path().read_text(encoding='utf-8'))
        prior = last_drive_session_path()
        if prior.is_file():
            target = prior.read_text(encoding='utf-8').strip()
            if re.fullmatch(r'career-sim-runner-[A-Za-z0-9_-]+', target):
                # Root adapters defer session reloads. Eagerly refresh the last idle
                # runner adapter so registered MCP tools are updated before preflight.
                params.update(target_session_id=target, target_channel_id='web', reload_scopes=['agent_runtime'])
    envelope = {
        "request_id": f"reload_{uuid.uuid4().hex[:12]}",
        "session_id": "",
        "channel": "web",
        "method": "agent.reload_config",
        "params": params,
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
    if mode not in SUPPORTED_RUN_MODES:
        raise SubmissionError('Only agent mode is permitted for this competition')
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
    turns = ContinuationLedger(session_id)
    feedback = None
    feedback_prompt = ''
    guard_stop_reason = None
    tool_names = ToolNameMonitor(checkpoint)
    import os
    smoke = None
    if os.environ.get('CAREER_EXECUTION_SMOKE') == '1':
        if checkpoint:
            raise ValueError('Execution smoke requires a fresh experiment, never resume')
        from career_sim_runner.execution_smoke import ExecutionSmokeWatch
        smoke = ExecutionSmokeWatch(target_month=7)

    try:
        from career_sim_runner.live_guard import LiveGuard
        feedback = LiveGuard(log_dir)
        feedback_prompt = feedback.prompt
    except Exception as exc:  # Optional diagnostics never interrupt official gameplay.
        try:
            from career_sim_runner.harness import atomic_json
            atomic_json(log_dir / 'guard_status.json', {'status': 'failed', 'error_type': type(exc).__name__})
        except OSError:
            pass

    def feed(record):
        nonlocal last_progress, guard_stop_reason
        tracker.event(record)
        if smoke is not None:
            smoke.feed(record)
            tracker.data['execution_smoke'] = smoke.snapshot()
            if smoke.reason:
                guard_stop_reason = smoke.reason

        node = record.get('payload', {})
        node = node.get('delta', node)
        if record.get('kind') == 'tool_call':
            tool_name = str(node.get('tool_call', {}).get('name', ''))
            if tool_names.call(tool_name):
                guard_stop_reason = 'execution_guard_tool_name_limit'
            tracker.data.update(tool_names.snapshot())
        if record.get('kind') == 'tool_result':
            parsed = _parse_tool_result_payload(node.get('raw_output') or {})
            tool_names.result(node.get('tool_name'), parsed)
            tracker.data.update(tool_names.snapshot())
            guard = (parsed or {}).get('execution_guard')
            if isinstance(guard, dict) and guard.get('version') == 'execution-guard-1':
                previous = tracker.data.get('execution_guard', {})
                tracker.data['execution_guard'] = {
                    'version': guard['version'], 'active': True,
                    'blocked_count': previous.get('blocked_count', 0) + int(bool(guard.get('blocked'))),
                    'last_code': guard.get('code') or previous.get('last_code'),
                    'last_reason': guard.get('reason') or previous.get('last_reason'),
                    'terminal': bool(guard.get('terminal')),
                    'decision_contract': guard.get('decision_contract') or previous.get('decision_contract'),
                }
                support = (parsed or {}).get('decision_support')
                if isinstance(support, dict):
                    tracker.data['decision_context'] = {key: support.get(key) for key in
                        ('next_review', 'last_review', 'missed_reviews_at_current_level')}
                if guard.get('terminal'):
                    guard_stop_reason = 'execution_guard:' + str(guard.get('code', 'stopped'))
        if feedback is not None:
            feedback.feed(record)
        if tracker.progress_changed:
            last_progress = loop.time()
        if on_event is not None:
            on_event(record)

    collector = StreamCollector(log_dir=log_dir, on_event=feed, totals=restored_usage(checkpoint))
    if checkpoint:
        collector.seed_tool_history()

    def progress():
        return (tracker.data.get('session_id'), tracker.last_observation_key, tracker.data['successful_actions'])

    def stamp():
        return (progress(), tracker.data['tool_calls'], len(collector.transcript))
    from career_sim_runner.guard_config import profile
    if profile().get('enabled'):
        feedback_prompt += ('\nA local execution guard checks before official actions. A blocked response means no '
                            'official action was forwarded unless explicitly marked unknown. Read its reason, observe '
                            'current options and choose again. Do not retry the same rejected proposal. A terminal '
                              'guard response requires stopping for inspection, not inventing an ending_score. '
                              'For Quarterly phases, notes must be compact JSON with goal, reason, alternative, why; '
                              'copy an offered reason from decision_support.action_reasons for your chosen action. '
                              'Do not rank Skill, Network and Output by raw numbers. Terminal goals require final review48.')
    try:
        async with websockets.connect(ws_url, max_size=16 * 1024 * 1024, open_timeout=10, close_timeout=1) as ws:
            if timeout_s <= 0:
                raise ValueError('timeout_s must be positive')
            sent = True  # A failed send may still have delivered the request.
            envelope = _build_envelope(prompt + feedback_prompt, session_id, mode)
            turns.register(envelope, progress())
            await ws.send(json.dumps(envelope, ensure_ascii=False))
            while True:
                now = loop.time()
                reason = guard_stop_reason or tracker.reason(limits, idle_seconds=now-last_frame, no_progress_seconds=now-last_progress)
                if now-started >= timeout_s:
                    reason = 'wall_time_limit'
                if reason:
                    break
                try:
                    raw = await asyncio.wait_for(ws.recv(), timeout=min(1, max(.01, timeout_s-(now-started))))
                except asyncio.TimeoutError:
                    continue
                try:
                    frame = json.loads(raw)
                except (json.JSONDecodeError, TypeError):
                    continue  # Non-JSON text is not trusted session/score evidence.
                if not turns.accepts(frame, stamp()):
                    continue
                last_frame = loop.time()
                tracker.data['last_activity_at'] = datetime.now(timezone.utc).isoformat()
                collector.feed_frame(frame)
                _extract_game_signals(frame, game)
                tracker.data['usage'] = collector.totals.to_dict()
                tracker.data['usage_available'] = collector.totals.total_tokens > 0
                tracker.flush()
                kind = str(frame.get('response_kind') or '')
                if kind == 'e2a.error' or frame.get('status') == 'failed':
                    reason = 'backend_error'
                    break
                if guard_stop_reason:
                    reason = guard_stop_reason
                    break
                if frame.get('is_final') and kind == 'e2a.complete':
                    turns.complete(frame, stamp(), progress())
                    tracker.data['loop'] = turns.checkpoint()
                    tracker.flush()
                    if _has_ended(game):
                        break
                    if not tracker.data.get('session_id'):
                        reason = 'unbound_session'
                        break
                    if continuations >= MAX_CONTINUATIONS:
                        reason = 'max_continuations'
                        break
                    if limits.max_stalled_turns and turns.stalled_turns >= limits.max_stalled_turns:
                        reason = 'continuation_stalled'
                        break
                    continuations += 1
                    envelope = _build_envelope(build_continue_prompt(game, tracker.data.get('public_memory'), tracker.data.get('last_action')) + feedback_prompt,
                                               session_id, mode)
                    turns.register(envelope, progress())
                    await ws.send(json.dumps(envelope, ensure_ascii=False))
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
