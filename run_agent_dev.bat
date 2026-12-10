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
rem Dang bat demo chan web that (demo_web_on.bat): DNS cua may tro ve 127.0.0.1 nen agent PHAI nghe cong 53
if not exist ".devdata\dns_backup_demo.json" goto :nodemoweb
if defined OGK_AGENT_EXTRA goto :nodemoweb
if not exist ".devdata\demo_web_upstream.txt" (
  echo [CANH BAO] DNS dang tro ve OGK nhung thieu demo_web_upstream.txt - chay demo_web_off.bat roi bat lai.
  goto :nodemoweb
)
set /p OGK_UP=<".devdata\demo_web_upstream.txt"
set "OGK_AGENT_EXTRA=--dns-port 53 --block-port 80 --upstream %OGK_UP%"
echo Dang bat demo chan web that: agent nghe cong 53, thuong nguon %OGK_UP%. Tat: demo_web_off.bat
:nodemoweb
".venv\Scripts\python.exe" -m ogk_agent run --console --server https://localhost:8443 --pin-file certs\server_pin.txt --ca-file certs\ca.crt --data-dir .devdata %OGK_AGENT_EXTRA% %*
echo Agent da dung (ma %errorlevel%).
pause
endlocal
