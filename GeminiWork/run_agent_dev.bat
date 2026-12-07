@echo off
setlocal EnableDelayedExpansion
cd /d "%~dp0"

set "PY=%~dp0..\.venv\Scripts\python.exe"
if exist "%~dp0.venv\Scripts\python.exe" set "PY=%~dp0.venv\Scripts\python.exe"
if not exist "%PY%" set "PY=python"

set "PIN="
if exist "%~dp0certs\spki_pin.txt" set /p PIN=<"%~dp0certs\spki_pin.txt"

set "PYTHONPATH=%~dp0agent"
"%PY%" -m guardagent --dev --server "https://127.0.0.1:8443" --ca-file "%~dp0certs\lab_ca.crt" --pin "!PIN!" %*
set "RC=%ERRORLEVEL%"
endlocal & exit /b %RC%
