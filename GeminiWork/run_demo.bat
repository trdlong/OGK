@echo off
setlocal
cd /d "%~dp0"

set "PY=%~dp0..\.venv\Scripts\python.exe"
if exist "%~dp0.venv\Scripts\python.exe" set "PY=%~dp0.venv\Scripts\python.exe"
if not exist "%PY%" set "PY=python"

"%PY%" "%~dp0tools\init_env.py" || (endlocal & exit /b 1)
"%PY%" "%~dp0tools\generate_tls.py" || (endlocal & exit /b 1)

set "PYTHONPATH=%~dp0server"
"%PY%" -m guardcore.demo_seed || (endlocal & exit /b 1)

echo [OpenGuard Kids] Starting GuardCore HTTPS Server...
start "OpenGuard GuardCore HTTPS" /min cmd /c call "%~dp0run_server.bat"

"%PY%" "%~dp0tools\wait_ready.py" --url "https://127.0.0.1:8443/api/v2/health" --timeout 25
if errorlevel 1 (
    echo [ERROR] GuardCore Server did not start in time.
    endlocal & exit /b 1
)

echo [OpenGuard Kids] Starting GuardAgent Dev Daemon + Visible Tray...
start "OpenGuard GuardAgent Dev" /min cmd /c call "%~dp0run_agent_dev.bat"
start "OpenGuard Companion Tray" /min cmd /c call "%~dp0run_tray.bat"

echo.
echo ============================================================
echo   OpenGuard Kids Studio v3 is LIVE!
echo   URL    : https://127.0.0.1:8443
echo   Parent : parent@guard.lab / GuardParent#2026
echo   Admin  : ops@guard.lab    / GuardAdmin#2026
echo   Stop   : run stop_demo.bat
echo   Tip    : run trust_ca.bat once for a clean HTTPS padlock
echo ============================================================
start "" "https://127.0.0.1:8443"
endlocal & exit /b 0
