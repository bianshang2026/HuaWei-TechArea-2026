@echo off
cd /d "%~dp0"
set PYTHONUTF8=1
set PATH=%CD%\.venv311\Scripts;%PATH%
"%CD%\.venv311\Scripts\jiuwenswarm-start.exe" --name career_emu all
pause
