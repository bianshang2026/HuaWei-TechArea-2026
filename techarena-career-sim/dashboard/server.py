"""Local-only console for the official simulator and JiuwenSwarm runner."""
import asyncio
from contextlib import asynccontextmanager
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import secrets
import shutil
import sys
from urllib.parse import urlparse
import uuid

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse, Response
from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / '.career_sim_runner' / 'dashboard'
TOKEN = secrets.token_urlsafe(32)
JOBS = {}
SESSIONS = set()
GAME_LOCK = asyncio.Lock()
JOB_LOCK = asyncio.Lock()


def env_values():
    values = {}
    path = ROOT / '.env'
    if path.exists():
        for line in path.read_text(encoding='utf-8').splitlines():
            if '=' in line and not line.lstrip().startswith('#'):
                key, value = line.split('=', 1)
                values[key.strip()] = value.strip().strip('\"\'')
    return values


def redact(value):
    text = str(value)
    key = env_values().get('API_KEY', '')
    return text.replace(key, '[已隐藏密钥]') if key else text


def settings_status():
    values = env_values()
    return {'api_base': values.get('API_BASE', ''), 'model': values.get('MODEL_NAME', ''),
            'key_set': bool(values.get('API_KEY')), 'ready': all(values.get(k) for k in ('API_BASE', 'API_KEY', 'MODEL_NAME'))}


@asynccontextmanager
async def lifespan(app):
    DATA.mkdir(parents=True, exist_ok=True)
    os.environ['CAREER_EMULATOR_DB'] = str(DATA / 'manual.sqlite3')
    os.environ['CAREER_EMULATOR_LOG_DIR'] = str(DATA / 'logs')
    from fastmcp import Client
    from career_emulator.server import mcp_server
    async with Client(mcp_server) as client:
        app.state.mcp = client
        yield
    for job in JOBS.values():
        process = job.get('_process')
        if process and process.returncode is None:
            if job['kind'] in ('agent', 'resume'):
                control = DATA / 'controls' / job['id']
                control.mkdir(parents=True, exist_ok=True)
                (control / 'stop.request').write_text('console_shutdown', encoding='utf-8')
                try:
                    await asyncio.wait_for(asyncio.shield(job['_task']), 20)
                except (TimeoutError, KeyError):
                    job.update(status='needs_attention', stop_status='unconfirmed')
                    (DATA / 'jobs' / (job['id'] + '.json')).write_text(json.dumps(public_job(job), ensure_ascii=False), encoding='utf-8')
            else:
                process.terminate()
                await process.wait()


app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None)


@app.middleware('http')
async def local_access(request: Request, call_next):
    # Reject DNS rebinding and cross-site writes; never expose model secrets.
    host = request.headers.get('host', '').split(':')[0]
    if host not in {'127.0.0.1', 'localhost', 'testserver'}:
        return JSONResponse({'detail': '仅允许本机访问'}, status_code=403)
    origin = request.headers.get('origin')
    if origin and urlparse(origin).netloc != request.headers.get('host'):
        return JSONResponse({'detail': '拒绝跨站请求'}, status_code=403)
    if request.method != 'GET' and not secrets.compare_digest(request.headers.get('x-console-token', ''), TOKEN):
        return JSONResponse({'detail': '页面会话已过期，请刷新'}, status_code=403)
    response = await call_next(request)
    response.headers['Cache-Control'] = 'no-store'
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['Content-Security-Policy'] = "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'"
    return response


@app.get('/', response_class=HTMLResponse)
async def index():
    return (Path(__file__).with_name('index.html').read_text(encoding='utf-8').replace('__TOKEN__', TOKEN))


def resume_status():
    from career_sim_runner.harness import validate_resume
    runtime = ROOT / '.career_sim_runner/career_emu'
    try:
        output = Path((runtime / 'last_output_dir.txt').read_text(encoding='utf-8').strip())
        if not output.resolve().is_relative_to((runtime / 'outputs').resolve()):
            raise ValueError('Output path is not owned by this project')
        active = json.loads((runtime / 'active_install.json').read_text(encoding='utf-8'))
        drive_id = (runtime / 'last_drive_session.txt').read_text(encoding='utf-8').strip()
        validate_resume(output, Path(active['submission_dir']), drive_id, runtime / 'career_emulator.sqlite3')
        return {'available': True, 'message': '可恢复原实验；不会重新安装或更新环境。'}
    except (OSError, ValueError, KeyError):
        return {'available': False, 'message': '当前没有停止已确认、策略及环境一致的可续跑实验。旧记录不能自动续跑。'}


@app.get('/api/status')
async def status():
    reachable = False
    try:
        _, writer = await asyncio.wait_for(asyncio.open_connection('127.0.0.1', 19092), 1)
        writer.close()
        await writer.wait_closed()
        reachable = True
    except (OSError, TimeoutError):
        pass
    return {'settings': settings_status(), 'backend': reachable, 'resume': resume_status(),
            'project': str(ROOT), 'python': sys.version.split()[0],
            'runtime_note': 'Python 环境兼容。' if (3, 11) <= sys.version_info[:2] < (3, 14) else '请使用 .venv311 启动控制台。',
            'skills': [p.parent.name for p in sorted((ROOT / 'solution/skills').glob('*/SKILL.md'))]}


class Settings(BaseModel):
    api_base: str = Field(max_length=1000)
    model: str = Field(min_length=1, max_length=200)
    api_key: str = Field(default='', max_length=4000)


@app.post('/api/settings')
async def save_settings(body: Settings):
    values = {'API_BASE': body.api_base.strip(), 'MODEL_NAME': body.model.strip()}
    if body.api_key:
        values['API_KEY'] = body.api_key.strip()
    if urlparse(values['API_BASE']).scheme not in {'http', 'https'} or not urlparse(values['API_BASE']).netloc:
        raise HTTPException(400, 'API 地址需要完整的 http/https 地址')
    if any(any(ch in value for ch in '\r\n\x00') for value in values.values()):
        raise HTTPException(400, '配置不能包含换行或空字符')
    if any(job['status'] in ('running', 'stopping') for job in JOBS.values()):
        raise HTTPException(409, '请等待当前任务完成后修改配置')
    path = ROOT / '.env'
    lines = path.read_text(encoding='utf-8').splitlines() if path.exists() else []
    seen = set()
    output = []
    for line in lines:
        key = line.split('=', 1)[0].strip() if '=' in line and not line.lstrip().startswith('#') else None
        if key in values:
            output.append(key + '=' + json.dumps(values[key], ensure_ascii=False))
            seen.add(key)
        else:
            output.append(line)
    output.extend(key + '=' + json.dumps(value, ensure_ascii=False) for key, value in values.items() if key not in seen)
    temp = path.with_suffix('.env.tmp')
    temp.write_text('\n'.join(output) + '\n', encoding='utf-8')
    temp.replace(path)
    return settings_status()


async def tool(name, args):
    try:
        result = await app.state.mcp.call_tool(name, args)
        if result.is_error:
            raise RuntimeError('MCP 工具返回错误')
        return result.data if isinstance(result.data, dict) else {'text': str(result.data)}
    except Exception as exc:
        raise HTTPException(502, redact(exc)) from exc


@app.post('/api/games')
async def new_game():
    async with GAME_LOCK:
        created = await tool('new_game', {})
        if not created.get('session_id'):
            raise HTTPException(502, '模拟器未返回会话编号')
        sid = created['session_id']
        SESSIONS.add(sid)
        return {'session_id': sid, 'observation': await tool('observe', {'session_id': sid})}


def own_session(sid):
    if sid not in SESSIONS:
        raise HTTPException(404, '此会话不属于当前控制台，请新建一局')


@app.get('/api/games/{sid}')
async def observe(sid: str):
    own_session(sid)
    async with GAME_LOCK:
        return {'session_id': sid, 'observation': await tool('observe', {'session_id': sid}),
                'logs': await tool('check_latest_logs', {'session_id': sid, 'count': 10})}


class Action(BaseModel):
    choice: int
    notes: str = Field(default='本地控制台手动选择', max_length=1000)
    observation_id: str


def observation_id(observation):
    import hashlib
    return hashlib.sha256(json.dumps(observation, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


@app.post('/api/games/{sid}/actions')
async def action(sid: str, body: Action):
    own_session(sid)
    async with GAME_LOCK:
        before = await tool('observe', {'session_id': sid})
        if observation_id(before) != body.observation_id:
            raise HTTPException(409, '状态已变化，请刷新后重新选择')
        if before.get('ending_score') is not None:
            raise HTTPException(409, '本局已结束')
        if body.choice not in {item['choice'] for item in before.get('choices', [])}:
            raise HTTPException(400, '该选项不在当前可用选项中')
        result = await tool('take_action', {'session_id': sid, 'choice': body.choice, 'notes': body.notes})
        if not result.get('success'):
            raise HTTPException(400, redact(result.get('error', '动作失败，请刷新状态')))
        return {'session_id': sid, 'observation': await tool('observe', {'session_id': sid})}


@app.get('/api/handbook')
async def handbook():
    return await tool('show_employee_handbook', {})


@app.get('/api/fingerprint/{sid}')
async def fingerprint(sid: str):
    own_session(sid)
    async with GAME_LOCK:
        obs = await tool('observe', {'session_id': sid})
        return {'session_id': sid, 'observation': obs, 'observation_id': observation_id(obs)}


class StartJob(BaseModel):
    kind: str
    confirm_install: bool = False
    max_actions: int = Field(default=300, ge=1, le=2000)
    max_tool_calls: int = Field(default=1000, ge=1, le=5000)
    max_reported_tokens: int = Field(default=0, ge=0, le=1000000000)
    timeout_minutes: int = Field(default=120, ge=1, le=240)
    idle_seconds: int = Field(default=180, ge=30, le=1800)
    no_progress_seconds: int = Field(default=600, ge=60, le=3600)
    update_before_run: bool = False


COMMANDS = {
    'validate': ['-m', 'career_sim_runner', 'validate', '--submission', 'solution', '--ws-url', 'ws://127.0.0.1:19092'],
    'prepare': ['scripts/prepare_official.py'],
    'load': ['scripts/install_current_solution.py'],
    'tests': ['-m', 'pytest', '-q', '-p', 'no:cacheprovider'],
    'smoke': ['scripts/offline_mcp_smoke.py'],
    'resume': ['-m', 'career_sim_runner', 'play', '--continue', '--ws-url', 'ws://127.0.0.1:19092', '--quiet'],
    'agent': ['-m', 'career_sim_runner', 'play', '--submission', 'solution', '--ws-url', 'ws://127.0.0.1:19092', '--quiet'],
}


async def execute_job(job):
    env = {**os.environ, 'PYTHONUTF8': '1', 'PYTHONUNBUFFERED': '1'}
    env['PATH'] = str(Path(sys.executable).parent) + os.pathsep + env.get('PATH', '')
    # Child official runner retains its own configured simulator database.
    env.pop('CAREER_EMULATOR_DB', None)
    env.pop('CAREER_EMULATOR_LOG_DIR', None)
    control = DATA / 'controls' / job['id']
    control.mkdir(parents=True, exist_ok=True)
    env.pop('CAREER_RUN_LIMITS', None)
    if job['kind'] in ('agent', 'resume'):
        env['CAREER_RUN_CONTROL'] = str(control)
    else:
        env.pop('CAREER_RUN_CONTROL', None)
    try:
        if job['kind'] == 'agent':
            workspace = Path.home() / '.jiuwenswarm-instances/career_emu/agent'
            if workspace.exists():
                dest = DATA / 'instance_backups' / job['id']
                await asyncio.to_thread(shutil.copytree, workspace, dest)
                job['log'] += '已备份 JiuwenSwarm agent 目录。\n'
        stages = [COMMANDS[job['kind']]]
        if job['kind'] == 'agent' and job.get('options', {}).get('update_before_run', False):
            stages.insert(0, COMMANDS['prepare'])
        for number, base_command in enumerate(stages, 1):
            if (control / 'stop.request').exists():
                job.update(status='stopped', stop_status='not_started')
                break
            command = list(base_command)
            if '-m' in command and 'play' in command:
                options = job.get('options', {})
                command.extend(['--max-actions', str(options.get('max_actions', 300)),
                                '--max-tool-calls', str(options.get('max_tool_calls', 1000)),
                                '--max-reported-tokens', str(options.get('max_reported_tokens', 0)),
                                '--timeout-s', str(options.get('timeout_minutes', 120) * 60),
                                '--idle-timeout-s', str(options.get('idle_seconds', 180)),
                                '--no-progress-timeout-s', str(options.get('no_progress_seconds', 600))])
            job['log'] += f'阶段 {number}/{len(stages)}：' + ('同步官方环境\n' if len(stages) > 1 and number == 1 else '执行任务\n')
            process = await asyncio.create_subprocess_exec(sys.executable, *command, cwd=str(ROOT),
                                                          env=env, stdout=asyncio.subprocess.PIPE,
                                                          stderr=asyncio.subprocess.STDOUT)
            job['_process'] = process
            while True:
                chunk = await process.stdout.read(4096)
                if not chunk:
                    break
                job['log'] = (job['log'] + redact(chunk.decode('utf-8', errors='replace')))[-120000:]
            code = await process.wait()
            job['exit_code'] = code
            if code != 0:
                job['status'] = 'failed'
                break
        else:
            job['status'] = 'passed'
    except Exception as exc:
        job['status'] = 'failed'
        job['log'] += redact(exc)
    finally:
        progress_path = control / 'progress.json'
        if progress_path.exists():
            try:
                progress = json.loads(progress_path.read_text(encoding='utf-8'))
                job['progress'] = progress
                if progress.get('stop_status') == 'acknowledged':
                    job.update(status='stopped', stop_status='acknowledged')
                elif progress.get('stop_status') == 'unconfirmed':
                    job.update(status='needs_attention', stop_status='unconfirmed')
            except (OSError, ValueError):
                pass
        job['finished_at'] = datetime.now(timezone.utc).isoformat()
        (DATA / 'jobs').mkdir(exist_ok=True)
        (DATA / 'jobs' / (job['id'] + '.json')).write_text(json.dumps(public_job(job), ensure_ascii=False, indent=2), encoding='utf-8')


def public_job(job):
    result = {k: v for k, v in job.items() if not k.startswith('_')}
    progress_path = DATA / 'controls' / job['id'] / 'progress.json'
    if progress_path.exists():
        try:
            result['progress'] = json.loads(progress_path.read_text(encoding='utf-8'))
        except (OSError, ValueError):
            pass
    return result


@app.post('/api/jobs')
async def start_job(body: StartJob):
    async with JOB_LOCK:
        if body.kind not in COMMANDS:
            raise HTTPException(400, '未知任务类型')
        if any(job['status'] in ('running', 'stopping') for job in JOBS.values()):
            raise HTTPException(409, '已有任务运行中，请等待结束')
        if body.kind == 'resume' and not resume_status()['available']:
            raise HTTPException(409, resume_status()['message'])
        if body.kind in ('agent', 'resume'):
            # Do not launch another paid task while an earlier backend stop is unconfirmed.
            for path in (DATA / 'jobs').glob('*.json'):
                old = json.loads(path.read_text(encoding='utf-8'))
                if old.get('status') in ('running', 'stopping', 'needs_attention') and old.get('id') not in JOBS:
                    raise HTTPException(409, '存在上次未确认结束的任务，请先核对 JiuwenSwarm 状态')
            if any(j['status'] == 'needs_attention' for j in JOBS.values()):
                raise HTTPException(409, '后端停止尚未确认，禁止启动另一局')
            if not settings_status()['ready']:
                raise HTTPException(400, '请先填写 API 地址、Key 和模型名称')
            if not body.confirm_install:
                raise HTTPException(400, '需要确认模型调用和官方实例安装操作')
        job = {'id': uuid.uuid4().hex, 'kind': body.kind, 'status': 'running', 'log': '',
               'started_at': datetime.now(timezone.utc).isoformat(), 'exit_code': None, 'options': body.model_dump()}
        JOBS[job['id']] = job
        (DATA / 'jobs').mkdir(parents=True, exist_ok=True)
        (DATA / 'jobs' / (job['id'] + '.json')).write_text(json.dumps(public_job(job), ensure_ascii=False), encoding='utf-8')
        job['_task'] = asyncio.create_task(execute_job(job))
        return public_job(job)


@app.get('/api/jobs')
async def jobs():
    stored = []
    for p in sorted((DATA / 'jobs').glob('*.json'), key=lambda p: p.stat().st_mtime, reverse=True)[:20]:
        try:
            item = json.loads(p.read_text(encoding='utf-8'))
            if item['id'] not in JOBS:
                stored.append(item)
        except (OSError, ValueError, KeyError):
            continue
    return {'jobs': [public_job(j) for j in reversed(list(JOBS.values()))] + stored}


@app.get('/api/reports')
async def reports():
    output = []
    for path in sorted((ROOT / '.career_sim_runner/career_emu/outputs').rglob('score_report.json'), key=lambda p: p.stat().st_mtime, reverse=True)[:20]:
        try:
            report = json.loads(path.read_text(encoding='utf-8'))
            output.append({'name': report.get('submission_name', path.parent.parent.name), 'time': report.get('scored_at', path.parent.name),
                           'ending_score': report.get('ending_score'), 'token_usage': report.get('token_usage'),
                           'termination_reason': redact(report.get('termination_reason') or '')})
        except (ValueError, OSError):
            continue
    return {'reports': output}


@app.post('/api/jobs/{job_id}/stop')
async def stop_job(job_id: str):
    import re
    from career_sim_runner.harness import atomic_json
    from career_sim_runner.ws_client import request_interrupt
    if not re.fullmatch('[0-9a-f]{32}', job_id):
        raise HTTPException(404, '未知任务')
    job = JOBS.get(job_id)
    path = DATA / 'jobs' / (job_id + '.json')
    if job is None and path.is_file():
        job = json.loads(path.read_text(encoding='utf-8'))
        if job.get('status') in ('running', 'stopping'):
            job['status'] = 'needs_attention'
    if not job or job['kind'] not in ('agent', 'resume'):
        raise HTTPException(409, '没有对应的 Agent 任务')
    if job['status'] == 'needs_attention':
        progress = public_job(job).get('progress') or {}
        if not progress.get('drive_session_id') or not progress.get('output_dir'):
            raise HTTPException(409, '缺少绑定证据，请在 JiuwenSwarm 核对原会话')
        output = Path(progress['output_dir']).resolve()
        if not output.is_relative_to((ROOT / '.career_sim_runner/career_emu/outputs').resolve()):
            raise HTTPException(409, '实验路径绑定不正确')
        checkpoint = json.loads((output / 'checkpoint.json').read_text(encoding='utf-8'))
        if checkpoint.get('drive_session_id') != progress['drive_session_id']:
            raise HTTPException(409, '会话绑定不正确')
        acknowledged = await request_interrupt('ws://127.0.0.1:19092', progress['drive_session_id'], progress.get('mode', 'agent'))
        progress.update(stop_status='acknowledged' if acknowledged else 'unconfirmed',
                        status='stopped' if acknowledged else 'needs_attention')
        atomic_json(output / 'checkpoint.json', {**checkpoint, **progress})
        atomic_json(DATA / 'controls' / job_id / 'progress.json', progress)
        job.update(status=progress['status'], progress=progress)
        JOBS[job_id] = job
        atomic_json(path, public_job(job))
        return {'status': job['status'], 'message': '后端已确认停止；服务商在途请求仍可能计费。' if acknowledged else '停止仍未确认，请检查 JiuwenSwarm。'}
    if job['status'] not in ('running', 'stopping'):
        raise HTTPException(409, '该任务已经结束')
    control = DATA / 'controls' / job_id
    control.mkdir(parents=True, exist_ok=True)
    (control / 'stop.request').write_text('user_stop', encoding='utf-8')
    job['status'] = 'stopping'
    return {'status': 'stopping', 'message': '已请求停止；等待后端确认，不代表立即停止计费。'}


@app.get('/api/experiments')
async def experiments():
    from dashboard.experiments import load_experiments
    return {'experiments': await asyncio.to_thread(load_experiments, ROOT)}


@app.get('/api/experiments/export')
async def export_experiments():
    result = await experiments()
    return Response(json.dumps(result, ensure_ascii=False, indent=2), media_type='application/json',
                    headers={'Content-Disposition': 'attachment; filename="career-experiments.json"'})
