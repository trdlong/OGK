@echo off
rem OGK - chay rieng OGK-Server tai https://localhost:8443 (khong can Admin)
setlocal
cd /d "%~dp0"
title OGK Server
chcp 65001 >nul
set PYTHONUTF8=1
if not exist ".venv\Scripts\python.exe" (
  echo [LOI] Chua cai dat. Hay chay setup.bat truoc.
  pause
  exit /b 1
)
if not exist "certs\server.crt" (
  echo [LOI] Chua co chung chi TLS. Hay chay setup.bat truoc.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -m server.app.main
if errorlevel 1 (
  echo [LOI] Server dung bat thuong. Neu cong 8443 dang bi chiem: netstat -ano ^| findstr :8443
  pause
)
endlocal
