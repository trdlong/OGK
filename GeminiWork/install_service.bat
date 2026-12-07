@echo off
setlocal
cd /d "%~dp0"

set "PY=%~dp0..\.venv\Scripts\python.exe"
if exist "%~dp0.venv\Scripts\python.exe" set "PY=%~dp0.venv\Scripts\python.exe"
if not exist "%PY%" set "PY=python"

echo [OpenGuard Kids] Installing and starting Windows Service (Run as Administrator)...
"%PY%" "%~dp0tools\service_ctl.py" install || (endlocal & exit /b 1)
"%PY%" "%~dp0tools\service_ctl.py" start
set "RC=%ERRORLEVEL%"
endlocal & exit /b %RC%
