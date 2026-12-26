@echo off
rem ==========================================================================
rem  OGK - install_agent_service.bat : cai OGK-Agent la Windows Service (CAN ADMIN)
rem  Chay tren MAY CUA TRE, bang tai khoan phu huynh (Administrator).
rem  Viec lam: chep agent vao %ProgramFiles%\OGK ; tao %ProgramData%\OGK voi ACL
rem  chi SYSTEM/Administrators ghi ; ghep doi ; cai service + Recovery Options ;
rem  luu va dat DNS card mang ve 127.0.0.1 ; tuong lua chan DoT/DNS cong cong ;
rem  tat DoH trinh duyet ; dang ky Tray UI chay khi dang nhap.
rem  Go hop phap: uninstall_agent.bat (can mat khau phu huynh).
rem ==========================================================================
setlocal EnableExtensions
cd /d "%~dp0"
net session >nul 2>nul
if errorlevel 1 (
  echo Can quyen Administrator - dang yeu cau nang quyen ...
  powershell -NoProfile -Command "Start-Process -FilePath '%~f0' -Verb RunAs"
  exit /b 0
)
title OGK - Cai dat dich vu
if not exist ".venv\Scripts\python.exe" (
  echo [LOI] Chua cai moi truong. Hay chay setup.bat truoc.
  pause
  exit /b 1
)
if not exist "certs\server_pin.txt" (
  echo [LOI] Thieu certs\server_pin.txt - chep thu muc certs tu may chu sang, hoac chay setup.bat.
  pause
  exit /b 1
)

set "DEST=%ProgramFiles%\OGK"
set "DATA=%ProgramData%\OGK"
echo [1/9] Chep OGK-Agent vao "%DEST%" (nguoi dung thuong khong sua duoc) ...
robocopy "%~dp0agent" "%DEST%\agent" /MIR /XD __pycache__ /NFL /NDL /NJH /NJS /NP >nul
if errorlevel 8 goto :copyfail
robocopy "%~dp0assets" "%DEST%\assets" /MIR /NFL /NDL /NJH /NJS /NP >nul
if errorlevel 8 goto :copyfail
robocopy "%~dp0.venv" "%DEST%\.venv" /MIR /XD __pycache__ /NFL /NDL /NJH /NJS /NP >nul
if errorlevel 8 goto :copyfail
robocopy "%~dp0tools" "%DEST%\tools" install_service.py dns_config.ps1 browser_policy.bat browser_policy_remove.bat /NFL /NDL /NJH /NJS /NP >nul
if errorlevel 8 goto :copyfail
if not exist "%DEST%\certs" mkdir "%DEST%\certs"
copy /y "certs\server_pin.txt" "%DEST%\certs\" >nul
if exist "certs\ca.crt" copy /y "certs\ca.crt" "%DEST%\certs\" >nul
copy /y "uninstall_agent.bat" "%DEST%\" >nul
rem Cho python cua moi truong ao tim thay goi ogk_agent o moi thu muc lam viec
> "%DEST%\.venv\Lib\site-packages\ogk_agent.pth" echo %DEST%\agent
set "PY=%DEST%\.venv\Scripts\python.exe"

echo [2/9] Tao "%DATA%": chi SYSTEM/Administrators doc-ghi; rieng "%DATA%\ipc" cho Users chi doc ...
if not exist "%DATA%\ipc" mkdir "%DATA%\ipc"
icacls "%DATA%" /inheritance:r /grant:r "*S-1-5-18:(OI)(CI)F" "*S-1-5-32-544:(OI)(CI)F" >nul
if errorlevel 1 ( echo [LOI] Khong dat duoc ACL & pause & exit /b 1 )
rem Thu muc ipc chi chua tray_token, de Tray (quyen nguoi dung) goi duoc API cuc bo 127.0.0.1
icacls "%DATA%\ipc" /grant:r "*S-1-5-32-545:(OI)(CI)RX" >nul

echo [3/9] Luu cau hinh DNS hien tai ...
powershell -NoProfile -ExecutionPolicy Bypass -File "%DEST%\tools\dns_config.ps1" -Backup
set "UPSTREAM=1.1.1.1"
for /f "usebackq delims=" %%u in (`powershell -NoProfile -ExecutionPolicy Bypass -File "%DEST%\tools\dns_config.ps1" -Upstream`) do set "UPSTREAM=%%u"
echo       DNS thuong nguon cho agent: %UPSTREAM%

echo [4/9] Ghep doi voi OGK-Server ...
set "SERVER=https://localhost:8443"
set /p "SERVER=Dia chi OGK-Server [%SERVER%]: "
:askcode
set "CODE="
set /p "CODE=Ma ghep doi 8 ky tu (tao tren dashboard): "
if not defined CODE goto :askcode
"%PY%" -m ogk_agent pair %CODE% --service --server %SERVER% --pin-file "%DEST%\certs\server_pin.txt" --ca-file "%DEST%\certs\ca.crt" --upstream %UPSTREAM%
if errorlevel 1 (
  echo [LOI] Ghep doi that bai. Kiem tra ma, dia chi server va chung chi roi thu lai.
  goto :askcode
)

echo [5/9] Dang ky dich vu OGKAgent ...
"%PY%" "%DEST%\tools\install_service.py" install --dest "%DEST%"
if errorlevel 1 ( echo [LOI] Khong dang ky duoc dich vu & pause & exit /b 1 )

echo [6/9] Dat Service Recovery Options (tu khoi dong lai sau 1 phut khi loi) ...
sc failure OGKAgent reset= 86400 actions= restart/60000/restart/60000/restart/60000 >nul
sc failureflag OGKAgent 1 >nul
sc start OGKAgent >nul
timeout /t 5 /nobreak >nul
sc query OGKAgent | findstr /i "RUNNING" >nul
if errorlevel 1 (
  echo [CANH BAO] Dich vu chua o trang thai RUNNING. Xem "%DATA%\agent.log" va agent\HUONG_DAN_CAI_DICH_VU.md
)

echo [7/9] Dat DNS card mang ve 127.0.0.1 va them quy tac tuong lua ...
powershell -NoProfile -ExecutionPolicy Bypass -File "%DEST%\tools\dns_config.ps1" -Set

echo [8/9] Tat DNS-over-HTTPS trong Chrome/Edge/Firefox ...
call "%DEST%\tools\browser_policy.bat"

echo [9/9] Dang ky Tray UI chay khi dang nhap ...
reg add "HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\Run" /v OGKTray /t REG_SZ /d "\"%DEST%\.venv\Scripts\pythonw.exe\" -m ogk_agent.tray --data-dir \"%DATA%\"" /f >nul
start "" "%DEST%\.venv\Scripts\pythonw.exe" -m ogk_agent.tray --data-dir "%DATA%"

echo.
echo ==========================================================
echo  DA CAI XONG OGK-Agent (che do service).
echo  - Kiem tra: services.msc (OGKAgent), bieu tuong OGK o khay.
echo  - Tai khoan cua tre PHAI la tai khoan chuan (Standard User).
echo  - Go hop phap: "%DEST%\uninstall_agent.bat"
echo ==========================================================
pause
endlocal
exit /b 0

:copyfail
echo [LOI] Chep tep that bai (robocopy loi %errorlevel%).
pause
exit /b 1
