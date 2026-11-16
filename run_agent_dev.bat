@echo off
rem OGK - chay OGK-Agent che do dev (console, DNS 127.0.0.1:5353, du lieu .\.devdata) - khong can Admin
setlocal
cd /d "%~dp0"
title OGK Agent (dev)
chcp 65001 >nul
set PYTHONUTF8=1
if not exist ".venv\Scripts\python.exe" (
  echo [LOI] Chua cai dat. Hay chay setup.bat truoc.
  pause
  exit /b 1
)
if not exist "certs\server_pin.txt" (
  echo [LOI] Thieu certs\server_pin.txt. Hay chay setup.bat truoc.
  pause
  exit /b 1
)
set "PYTHONPATH=%~dp0agent"
".venv\Scripts\python.exe" -m ogk_agent run --console --server https://localhost:8443 --pin-file certs\server_pin.txt --ca-file certs\ca.crt --data-dir .devdata %*
echo Agent da dung (ma %errorlevel%).
pause
endlocal
