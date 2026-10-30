"""Local experiment evidence and public-tool progress; no model requests."""
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import hashlib
from importlib.metadata import version
import json
import os
import tempfile
import time
from pathlib import Path
from typing import Any


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def atomic_json(path: Path, payload: Any) -> None:
    """Replace a complete JSON file, tolerating brief Windows reader/AV locks."""
    path.parent.mkdir(parents=True, exist_ok=True)
    content = json.dumps(payload, ensure_ascii=False, indent=2)
    # A private temporary name also prevents concurrent writers sharing a .tmp.
    fd, name = tempfile.mkstemp(prefix=path.name + '.', suffix='.tmp', dir=path.parent)
    temp = Path(name)
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as handle:
            handle.write(content)
        for attempt in range(12):
            try:
                temp.replace(path)
                break
            except PermissionError:
                if attempt == 11:
                    raise
                time.sleep(min(.02 * (attempt + 1), .15))
    finally:
        try:
            temp.unlink(missing_ok=True)
        except OSError:
            pass  # Preserve the original failure if cleanup is also locked.


@dataclass
class RunLimits:
    max_actions: int = 300
    max_tool_calls: int = 1000
    max_reported_tokens: int = 0
    max_stalled_turns: int = 3
    idle_timeout_s: float = 180
    no_progress_timeout_s: float = 600

    @classmethod
    def from_env(cls):
        raw = json.loads(os.getenv('CAREER_RUN_LIMITS', '{}'))
        limits = cls(**raw)
        for key, value in asdict(limits).items():
            if not isinstance(value, (int, float)) or isinstance(value, bool) or value < 0:
                raise ValueError(f'Invalid limit: {key}')
        return limits


def strategy_digest(submission: Path) -> str:
    digest = hashlib.sha256()
    paths = [submission / 'manifest.json', *sorted((submission / 'skills').rglob('*'))]
    for path in paths:
        if path.is_file() and '__pycache__' not in path.parts and path.suffix != '.pyc':
            digest.update(path.relative_to(submission).as_posix().encode())
            digest.update(b'\x00')
            digest.update(path.read_bytes())
    return digest.hexdigest()


def submission_artifact_digest(submission: Path) -> str:
    """Fingerprint declared submission content, never credentials or simulator files."""
    digest = hashlib.sha256()
    for name in ('manifest.json', 'README.md', 'design', 'skills', 'presentation.mp4'):
        source = submission / name
        paths = sorted(source.rglob('*')) if source.is_dir() else [source]
        for path in paths:
            if (not path.is_file() or '__pycache__' in path.parts or path.suffix == '.pyc'
                    or path.name == '.env' or path.name.startswith('.env.')):
                continue
            digest.update(path.relative_to(submission).as_posix().encode())
            digest.update(b'\x00')
            with path.open('rb') as handle:
                for block in iter(lambda: handle.read(1024 * 1024), b''):
                    digest.update(block)
            digest.update(b'\x00')
    return digest.hexdigest()


def environment_versions() -> dict:
    import platform
    packages = {}
    for name in ('jiuwenswarm', 'career-emulator-engine', 'career-emulator-techarena', 'fastmcp'):
        packages[name] = version(name)
    return {'python': platform.python_version(), 'packages': packages}


RUNNER_FILES = ('ws_client.py', 'agent_loop.py', 'harness.py', 'transcript.py', 'execution_evidence.py', 'plan_evidence.py', 'execution_smoke.py', 'headless_play.py',
                'public_results.py', 'installed_policy.py', 'score.py', 'constants.py', 'models.py',
                'prompts/identity.md', 'prompts/play_headless.md', 'prompts/play_headless_continue.md')


def runner_source_hashes():
    package = Path(__file__).resolve().parent
    return {name: hashlib.sha256((package / name).read_bytes()).hexdigest() for name in RUNNER_FILES}


def runner_revision():
    return hashlib.sha256(json.dumps(runner_source_hashes(), sort_keys=True).encode()).hexdigest()


def create_manifest(output: Path, submission: Path, drive_id: str, db_path: Path) -> dict:
    from career_sim_runner.guard_config import profile
    payload = {'schema_version': 1, 'created_at': utc_now(), 'drive_session_id': drive_id,
               'submission_dir': str(submission.resolve()), 'strategy_digest': strategy_digest(submission),
               'submission_artifact_digest': submission_artifact_digest(submission),
               'db_path': str(db_path.resolve()), 'environment': environment_versions(),
               'limits': asdict(RunLimits.from_env()), 'model': os.getenv('MODEL_NAME', ''),
               'sampling_parameters_verified': False, 'random_seed_controlled': False}
    payload['execution_guard'] = profile()
    payload['runner_revision'] = runner_revision()
    payload['runner_source_hashes'] = runner_source_hashes()
    import shutil
    for name in RUNNER_FILES:
        source = Path(__file__).resolve().parent / name
        target = output / 'runner_snapshot' / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
    if runner_revision() != payload['runner_revision']:
        raise RuntimeError('Runner changed while creating this experiment snapshot')
    # Only the model name is read from the dotenv; endpoints/credentials are never snapshotted.
    from dotenv import dotenv_values
    values = dotenv_values(submission.parent / '.env')
    payload['model'] = values.get('MODEL_NAME', '')
    from career_sim_runner.paths import active_install_path
    installed = active_install_path()
    payload['installation_generation'] = installed.stat().st_mtime_ns if installed.exists() else None
    if payload['execution_guard'].get('enabled'):
        from career_sim_runner.guard_config import RUNTIME_FILES, bundled_runtime_sources
        import shutil
        runtime = output / 'runtime_snapshot' / 'career_sim_runner'
        runtime.mkdir(parents=True, exist_ok=False)
        payload['runtime_snapshot_files'] = {}
        for name in RUNTIME_FILES:
            source = Path(__file__).parent / name
            shutil.copy2(source, runtime / name)
            payload['runtime_snapshot_files'][name] = hashlib.sha256((runtime / name).read_bytes()).hexdigest()
        payload['bundled_runtime_snapshot_files'] = {}
        for name, source in bundled_runtime_sources().items():
            target = output / 'runtime_snapshot' / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, target)
            payload['bundled_runtime_snapshot_files'][name] = hashlib.sha256(target.read_bytes()).hexdigest()
        if profile() != payload['execution_guard']:
            raise RuntimeError('Runtime changed while creating the experiment snapshot')
    atomic_json(output / 'run_manifest.json', payload)
    snapshot = output / 'strategy_snapshot'
    import shutil
    snapshot.mkdir(parents=True, exist_ok=False)
    for name in ('manifest.json', 'README.md', 'design', 'skills'):
        source = submission / name
        if source.is_dir():
            shutil.copytree(source, snapshot / name,
                            ignore=shutil.ignore_patterns('__pycache__', '*.pyc', '.env', '.env.*'))
        elif source.is_file():
            shutil.copy2(source, snapshot / name)
    return payload


def validate_resume(output: Path, submission: Path, drive_id: str, db_path: Path) -> dict:
    manifest = json.loads((output / 'run_manifest.json').read_text(encoding='utf-8'))
    checkpoint = json.loads((output / 'checkpoint.json').read_text(encoding='utf-8'))
    from career_sim_runner.guard_config import profile
    if manifest.get('execution_guard', {'enabled': False}) != profile():
        raise ValueError('Execution guard changed since this experiment; start a new run instead of mixing versions')
    from dotenv import dotenv_values
    current_model = dotenv_values(submission.parent / '.env').get('MODEL_NAME', '')
    if manifest.get('model', '') != current_model:
        raise ValueError('Model changed since this experiment; start a new run instead of mixing models')
    if manifest.get('runner_revision') and manifest['runner_revision'] != runner_revision():
        raise ValueError('Runner implementation changed; resume would mix execution versions')
    # Check new artifact identities when present; never backfill old run evidence.
    if manifest.get('submission_artifact_digest') and manifest['submission_artifact_digest'] != submission_artifact_digest(submission):
        raise ValueError('Resume binding mismatch: submitted design content changed')
    expected = (drive_id, str(db_path.resolve()), strategy_digest(submission), environment_versions())
    actual = (manifest['drive_session_id'], manifest['db_path'], manifest['strategy_digest'], manifest['environment'])
    from career_sim_runner.paths import active_install_path
    installed = active_install_path()
    generation = installed.stat().st_mtime_ns if installed.exists() else None
    if generation != manifest.get('installation_generation'):
        raise ValueError('Installation changed since this experiment; session history may have been reset')
    if expected != actual or checkpoint.get('drive_session_id') != drive_id:
        raise ValueError('Resume binding mismatch: strategy, environment, database or conversation changed')
    if not checkpoint.get('session_id'):
        raise ValueError('No verified simulator session; cannot resume safely')
    if checkpoint.get('ending_score') is not None:
        raise ValueError('This experiment already has an ending score')
    if checkpoint.get('stop_status') != 'acknowledged':
        raise ValueError('Previous execution was not acknowledged stopped; inspect JiuwenSwarm before resuming')
    return checkpoint


class RunTracker:
    def __init__(self, output: Path, drive_id: str, checkpoint: dict | None = None):
        self.output = output
        self.control = Path(os.environ['CAREER_RUN_CONTROL']) if os.getenv('CAREER_RUN_CONTROL') else output
        self.data = {'drive_session_id': drive_id, 'session_id': None, 'status': 'starting',
                     'action_calls': 0, 'tool_calls': 0, 'successful_actions': 0,
                     'last_month': None, 'last_year': None, 'stats': {}, 'phase': '',
                     'ending_score': None, 'stop_status': 'not_requested', 'updated_at': utc_now(),
                     'usage': {}, 'usage_available': False, 'cost_status': 'unavailable',
                     'budget_notice': 'Observed limits; in-flight calls and delayed usage can exceed them.'}
        if checkpoint:
            self.data.update(checkpoint)
            self.data.update(status='resuming', stop_status='not_requested')
        self.last_observation_key = ''
        self.progress_changed = False
        from career_sim_runner.execution_evidence import ExecutionEvidence
        self.execution_evidence = ExecutionEvidence(self.data.get('execution_evidence'))
        self.flush()

    def bind_session(self, sid):
        if self.data['session_id'] and self.data['session_id'] != sid:
            raise ValueError('Simulator session changed inside a bound experiment')
        self.data['session_id'] = sid

    def event(self, record):
        kind = record['kind']
        node = record.get('payload', {})
        self.progress_changed = False
        if kind == 'tool_call':
            self.data['tool_calls'] += 1
            call = node.get('tool_call', {})
            name = call.get('name', '')
            self.data['status'] = 'tool_running'
            self.data['last_tool'] = name
            if name.endswith('take_action'):
                self.data['action_calls'] += 1
                args = call.get('arguments', {})
                if isinstance(args, str):
                    try:
                        args = json.loads(args)
                    except ValueError:
                        args = {}
                if name == 'mcp_career-emulator-engine_take_action' and args.get('session_id'):
                    self.bind_session(args['session_id'])
                self.data['last_action'] = {'call_id': node.get('tool_call_id') or call.get('tool_call_id'),
                                            'choice': args.get('choice'), 'notes': str(args.get('notes') or '')[:180],
                                            'pending': True, 'accepted': None}
                self.data['last_choice'] = args.get('choice')
                self.data['last_note'] = str(args.get('notes', ''))[:300]
                self.data['last_decision_review'] = None
                try:
                    review = json.loads(args.get('notes', ''))
                    if isinstance(review, dict) and all(key in review for key in ('goal', 'reason', 'alternative', 'why')):
                        self.data['last_decision_review'] = {key: review[key] for key in ('goal', 'reason', 'alternative', 'why')}
                except (ValueError, TypeError):
                    pass
        elif kind == 'tool_result':
            self.data['status'] = 'waiting_model'
            raw = node.get('raw_output', {}).get('result')
            if isinstance(raw, str):
                try:
                    raw = json.loads(raw)
                except ValueError:
                    raw = None
            if isinstance(raw, dict) and node.get('tool_name', '').startswith('mcp_career-emulator-engine_'):
                if raw.get('session_id'):
                    self.bind_session(raw['session_id'])
                action = self.data.get('last_action')
                if (node.get('tool_name') == 'mcp_career-emulator-engine_take_action' and isinstance(action, dict)
                        and action.get('call_id') and action['call_id'] == node.get('tool_call_id')):
                    action.update(pending=False, accepted=raw.get('success') is True)
                if node.get('tool_name', '').endswith('take_action') and raw.get('success'):
                    self.data['successful_actions'] += 1
                if 'current_state' in raw:
                    state = raw['current_state']
                    if state.get('session_id'):
                        self.bind_session(state['session_id'])
                    self.data['last_month'] = state.get('time', {}).get('current_month')
                    self.data['last_year'] = state.get('time', {}).get('current_year')
                    self.data['stats'] = state.get('status', {})
                    self.data['phase'] = (raw.get('current_event') or {}).get('title', '')
                    fresh_feedback = raw.get('events') or raw.get('warning')
                    if fresh_feedback:
                        self.data['feedback'] = fresh_feedback
                    self.data['feedback_is_fresh'] = bool(fresh_feedback)
                    try:
                        from career_sim_runner.agent_loop import advance_memory
                        self.data['public_memory'] = advance_memory(self.data.get('public_memory', {}), raw)
                    except (ValueError, TypeError, AttributeError):
                        self.data['public_memory_status'] = 'unavailable; consult bound public observations' 
                    key = json.dumps([state, raw.get('current_event'), raw.get('choices')], sort_keys=True)
                    self.progress_changed = key != self.last_observation_key
                    self.last_observation_key = key
                if raw.get('ending_score') is not None:
                    self.data['ending_score'] = raw['ending_score']
        try:
            self.execution_evidence.feed(record)
            self.data['execution_evidence'] = self.execution_evidence.snapshot()
        except (ValueError, TypeError, KeyError, AttributeError, RecursionError):
            self.data['execution_evidence_status'] = 'unavailable; diagnostics never change official progress'
        self.flush()

    def flush(self):
        self.data['updated_at'] = utc_now()
        atomic_json(self.output / 'checkpoint.json', self.data)
        atomic_json(self.control / 'progress.json', {**self.data, 'output_dir': str(self.output.resolve())})

    def reason(self, limits, *, idle_seconds, no_progress_seconds):
        if (self.control / 'stop.request').exists():
            return 'user_stop'
        if limits.max_actions and self.data['action_calls'] >= limits.max_actions:
            return 'action_limit'
        if limits.max_tool_calls and self.data['tool_calls'] >= limits.max_tool_calls:
            return 'tool_call_limit'
        if limits.max_reported_tokens and self.data['usage'].get('total_tokens', 0) >= limits.max_reported_tokens:
            return 'reported_token_limit'
        if limits.idle_timeout_s and idle_seconds >= limits.idle_timeout_s:
            return 'idle_timeout'
        if limits.no_progress_timeout_s and no_progress_seconds >= limits.no_progress_timeout_s:
            return 'no_progress_timeout'
        return None


def analyze_events(events: Path) -> dict:
    """Analyze public tool evidence only; never use model narrative as scoring truth."""
    seen = set()
    tool_calls = actions = successes = duplicates = observations = 0
    previous_level = None
    promotions = []
    months = {}
    usage = []
    for line in events.read_text(encoding='utf-8', errors='replace').splitlines():
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if row.get('kind') == 'usage' and row.get('usage'):
            usage.append({'model': row.get('model'), **row['usage']})
        node = row.get('payload', {})
        if isinstance(node.get('delta'), dict):
            node = node['delta']
        kind = row.get('kind')
        cid = node.get('tool_call_id') or node.get('tool_call', {}).get('tool_call_id')
        if kind not in ('tool_call', 'tool_result') or not cid:
            continue
        if (kind, cid) in seen:
            duplicates += 1
            continue
        seen.add((kind, cid))
        if kind == 'tool_call':
            tool_calls += 1
            if node.get('tool_call', {}).get('name', '').endswith('take_action'):
                actions += 1
            continue
        raw = node.get('raw_output', {}).get('result')
        if isinstance(raw, str):
            try:
                raw = json.loads(raw)
            except ValueError:
                continue
        if not isinstance(raw, dict) or not node.get('tool_name', '').startswith('mcp_career-emulator-engine_'):
            continue
        if node.get('tool_name', '').endswith('take_action') and raw.get('success'):
            successes += 1
        if 'current_state' in raw:
            observations += 1
            state = raw['current_state']
            month = state.get('time', {}).get('current_month')
            stats = state.get('status', {})
            level = stats.get('level')
            if previous_level and level and previous_level != level:
                promotions.append({'month': month, 'from': previous_level, 'to': level})
            previous_level = level
            months[str(month)] = {'month': month, 'stats': stats, 'feedback': raw.get('events') or raw.get('warning') or ''}
    return {'tool_calls': tool_calls, 'action_calls': actions, 'successful_actions': successes,
            'observations': observations, 'duplicates_ignored': duplicates,
            'promotions': promotions, 'months': list(months.values()), 'usage_reports': usage,
            'source': 'public_mcp_events', 'cost_status': 'provider_bill_required'}
