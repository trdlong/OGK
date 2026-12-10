@echo off
rem OGK - dung cac tien trinh demo (server, agent dev, tray)
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Chua cai dat, khong co gi de dung.
  exit /b 0
)
".venv\Scripts\python.exe" tools\stop_demo.py
taskkill /FI "WINDOWTITLE eq OGK Server*" /T /F >nul 2>nul
taskkill /FI "WINDOWTITLE eq OGK Agent (dev)*" /T /F >nul 2>nul
if exist ".devdata\dns_backup_demo.json" (
  echo Dang bat demo chan web that - tra DNS ve nhu cu ...
  ".venv\Scripts\python.exe" tools\demo_web.py off
)
echo Da dung demo.
endlocal
