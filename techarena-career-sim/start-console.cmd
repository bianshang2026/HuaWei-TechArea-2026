@echo off
chcp 65001 >nul
cd /d "%~dp0"
set PYTHONUTF8=1
set PATH=%CD%\.venv311\Scripts;%PATH%
if not exist "%CD%\.venv311\Scripts\python.exe" (
 echo Compatible Python environment .venv311 is missing.
 pause
 exit /b 1
)
echo Career Lab: http://127.0.0.1:8765
echo Python 3.11 compatible environment. Press Ctrl+C to stop.
"%CD%\.venv311\Scripts\python.exe" -m uvicorn dashboard.server:app --host 127.0.0.1 --port 8765
pause
