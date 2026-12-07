@echo off
setlocal EnableDelayedExpansion
cd /d "%~dp0"

echo ============================================================
echo   OpenGuard Kids Studio v3 - Automated Setup
echo ============================================================

set "PY="
if exist "%~dp0.venv\Scripts\python.exe" set "PY=%~dp0.venv\Scripts\python.exe"
if not defined PY if exist "%~dp0..\.venv\Scripts\python.exe" set "PY=%~dp0..\.venv\Scripts\python.exe"
if not defined PY (
    where python >nul 2>&1 && set "PY=python"
)
if not defined PY (
    echo [ERROR] Python 3.11+ not found. Please install Python or create .venv.
    endlocal & exit /b 1
)
echo [1/5] Using Python: %PY%

"%PY%" -c "import fastapi, uvicorn, sqlalchemy, cryptography, pyotp, dnslib, psutil, reportlab" >nul 2>&1
if errorlevel 1 (
    echo [1/5] Installing Python dependencies...
    "%PY%" -m pip install -r "%~dp0server\requirements.txt" -r "%~dp0agent\requirements.txt" -r "%~dp0requirements-dev.txt"
    if errorlevel 1 (
        endlocal & exit /b 1
    )
)

echo [2/5] Initializing .env with 256-bit AES-GCM key...
"%PY%" "%~dp0tools\init_env.py"
if errorlevel 1 (
    endlocal & exit /b 1
)

echo [3/5] Generating offline Lab Root CA and TLS 1.2+ server certificate...
"%PY%" "%~dp0tools\generate_tls.py"
if errorlevel 1 (
    endlocal & exit /b 1
)

echo [4/5] Building Warm Ivory and Midnight Indigo Dashboard...
set "NPM="
if exist "%~dp0..\.tools\node\npm.cmd" (
    set "PATH=%~dp0..\.tools\node;%PATH%"
    set "NPM=%~dp0..\.tools\node\npm.cmd"
) else (
    where npm >nul 2>&1 && set "NPM=npm"
)
if defined NPM (
    pushd "%~dp0dashboard"
    if not exist "node_modules" call "%NPM%" install
    call "%NPM%" run build
    set "BUILD_RC=!ERRORLEVEL!"
    popd
    if not "!BUILD_RC!"=="0" (
        endlocal & exit /b !BUILD_RC!
    )
) else (
    if exist "%~dp0dashboard\dist\index.html" (
        echo [WARN] npm not found, using existing dashboard\dist bundle.
    ) else (
        echo [ERROR] npm not found and dashboard\dist missing. Install Node.js 20+.
        endlocal & exit /b 1
    )
)

echo [5/5] Seeding safe Lab/Demo database...
set "PYTHONPATH=%~dp0server"
"%PY%" -m guardcore.demo_seed
if errorlevel 1 (
    endlocal & exit /b 1
)

echo.
echo [DONE] Setup complete! Run run_demo.bat to start the full demo.
endlocal & exit /b 0
