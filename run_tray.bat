@echo off
rem OGK - chay Tray UI (bieu tuong khay cho tre) che do dev - khong can Admin
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\pythonw.exe" (
  echo [LOI] Chua cai dat. Hay chay setup.bat truoc.
  pause
  exit /b 1
)
set "PYTHONPATH=%~dp0agent"
start "" ".venv\Scripts\pythonw.exe" -m ogk_agent.tray --data-dir "%~dp0.devdata"
endlocal
