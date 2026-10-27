"""Run official make-play prerequisites without invoking a model."""
from pathlib import Path
import os
import subprocess
import sys
import socket
import tomllib

ROOT = Path(__file__).resolve().parents[1]


def commands():
    dependencies = tomllib.loads((ROOT / 'pyproject.toml').read_text(encoding='utf-8'))['project']['dependencies']
    pinned = [item for item in dependencies if item.startswith(('career-emulator-', 'jiuwenswarm==', 'fastmcp'))]
    return [
        [sys.executable, '-m', 'pip', 'install', *pinned],
        [str(Path(sys.executable).parent / 'career-emulator-engine.exe'), 'update', '--source', 'distribution', '--split', 'dev'],
        [sys.executable, '-m', 'career_sim_runner', 'setup'],
    ]


def assert_update_safe():
    """Fail before pip modifies anything when the local backend is running."""
    try:
        with socket.create_connection(('127.0.0.1', 19092), timeout=.5):
            pass
    except OSError:
        pass
    else:
        raise RuntimeError('请先停止 JiuwenSwarm 后端再同步官方更新；Windows 不允许替换运行中的模拟器。更新后重新启动后端。')
    if os.name == 'nt':
        import ctypes
        from ctypes import wintypes
        kernel = ctypes.WinDLL('kernel32', use_last_error=True)
        kernel.CreateFileW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD,
                                      wintypes.LPVOID, wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE]
        kernel.CreateFileW.restype = wintypes.HANDLE
        kernel.CloseHandle.argtypes = [wintypes.HANDLE]
        executable = Path(sys.executable).parent / 'career-emulator-engine-mcp.exe'
        if executable.exists():
            # Request write/delete access without changing any byte.
            handle = kernel.CreateFileW(str(executable), 0x40010000, 7, None, 3, 0, None)
            if handle == ctypes.c_void_p(-1).value:
                raise RuntimeError('模拟器程序文件被占用或不可写；请关闭后端/残留 MCP 进程再更新，尚未执行 pip。')
            kernel.CloseHandle(handle)


def main():
    if not (3, 11) <= sys.version_info[:2] < (3, 14):
        raise RuntimeError('Use the compatible .venv311 Python environment')
    assert_update_safe()
    env = dict(os.environ)
    env['PATH'] = str(Path(sys.executable).parent) + os.pathsep + env.get('PATH', '')
    for number, command in enumerate(commands(), 1):
        print(f'官方环境准备 {number}/3', flush=True)
        subprocess.run(command, cwd=ROOT, env=env, check=True)
    print('官方更新、数据初始化和配置同步完成；未调用模型。', flush=True)


if __name__ == '__main__':
    main()
