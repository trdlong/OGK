@echo off
setlocal
cd /d "%~dp0"

set "PY=%~dp0..\.venv\Scripts\python.exe"
if exist "%~dp0.venv\Scripts\python.exe" set "PY=%~dp0.venv\Scripts\python.exe"
if not exist "%PY%" set "PY=python"

set "PYTHONPATH=%~dp0agent"
"%PY%" -m guardagent.tray_ui --dev %*
set "RC=%ERRORLEVEL%"
endlocal & exit /b %RC%
