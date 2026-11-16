@echo off
rem ==========================================================================
rem  OGK - uninstall_agent.bat : go cai dat HOP PHAP (F4.5) - CAN ADMIN
rem  1. Hoi mat khau phu huynh; agent xac minh voi server (hoac ban bam cuc bo khi
rem     ngoai tuyen), ghi su kien go cai dat va thu hoi token thiet bi.
rem  2. Chi khi mat khau dung: dung + go service, khoi phuc DNS card mang, xoa quy
rem     tac tuong lua, go chinh sach trinh duyet, go Tray khoi khoi dong, xoa du lieu.
rem ==========================================================================
setlocal EnableExtensions
cd /d "%~dp0"
net session >nul 2>nul
if errorlevel 1 (
  echo Can quyen Administrator - dang yeu cau nang quyen ...
  powershell -NoProfile -Command "Start-Process -FilePath '%~f0' -Verb RunAs"
  exit /b 0
)
title OGK - Go cai dat
set "DEST=%ProgramFiles%\OGK"
set "DATA=%ProgramData%\OGK"
set "PY=%DEST%\.venv\Scripts\python.exe"
if not exist "%PY%" (
  echo Khong thay ban cai dat OGK-Agent trong "%DEST%".
  pause
  exit /b 1
)

echo [1/6] Xac minh mat khau phu huynh ...
"%PY%" -m ogk_agent uninstall --service
if errorlevel 1 (
  echo [TU CHOI] Mat khau khong dung - OGK van duoc giu nguyen.
  pause
  exit /b 2
)

echo [2/6] Dung va go dich vu OGKAgent ...
"%PY%" "%DEST%\tools\install_service.py" remove

echo [3/6] Khoi phuc DNS card mang va xoa quy tac tuong lua ...
powershell -NoProfile -ExecutionPolicy Bypass -File "%DEST%\tools\dns_config.ps1" -Restore

echo [4/6] Go chinh sach DoH cua trinh duyet ...
call "%DEST%\tools\browser_policy_remove.bat"

echo [5/6] Go Tray UI khoi danh sach khoi dong ...
reg delete "HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\Run" /v OGKTray /f >nul 2>nul
powershell -NoProfile -Command "Get-CimInstance Win32_Process -Filter \"CommandLine like '%%ogk_agent.tray%%'\" | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }" >nul 2>nul

echo [6/6] Xoa du lieu cuc bo va thu muc cai dat ...
rmdir /s /q "%DATA%" 2>nul
echo.
echo Da go OGK-Agent. Su kien go cai dat da duoc ghi vao nhat ky kiem toan tren server.
echo Thu muc "%DEST%" se duoc xoa sau khi dong cua so nay.
pause
start "" /min cmd /c "timeout /t 3 /nobreak >nul & rmdir /s /q ""%DEST%"""
endlocal
exit /b 0
