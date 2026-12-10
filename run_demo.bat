@echo off
rem ==========================================================================
rem  OGK - run_demo.bat : mo toan bo he thong bang mot cu nhap dup
rem  KHONG can quyen Administrator (agent chay che do dev, DNS cong 5353)
rem ==========================================================================
setlocal
cd /d "%~dp0"
title OGK Demo
chcp 65001 >nul
set PYTHONUTF8=1

if not exist ".venv\ogk_setup_ok.txt" (
  echo Chua cai dat - dang chay setup.bat ...
  call "%~dp0setup.bat"
  if errorlevel 1 (
    echo [LOI] Cai dat that bai. Xem thong bao phia tren.
    pause
    exit /b 1
  )
)

echo [0/4] Don cac tien trinh demo con sot tu lan truoc ...
".venv\Scripts\python.exe" tools\stop_demo.py >nul 2>nul

echo [1/4] Mo OGK-Server ...
start "OGK Server" cmd /k "%~dp0run_server.bat"

echo [2/4] Doi server san sang ...
".venv\Scripts\python.exe" tools\wait_server.py
if errorlevel 1 (
  pause
  exit /b 1
)

echo [3/4] Mo OGK-Agent (dev) va Tray UI ...
start "OGK Agent (dev)" cmd /k "%~dp0run_agent_dev.bat"
call "%~dp0run_tray.bat"

echo [4/4] Mo dashboard trong trinh duyet ...
start "" "https://localhost:8443"

echo.
echo ==========================================================
echo  OGK DANG CHAY
echo  Dashboard : https://localhost:8443
echo  Tai khoan demo : demo@ogk.lab  /  OgkDemo@2026
echo  Trinh duyet canh bao "not private" vi chung chi tu ky:
echo   - bam Nang cao/Advanced - Tiep tuc, HOAC
echo   - chay tools\trust_lab_ca.bat MOT LAN de het canh bao (go: tools\untrust_lab_ca.bat)
echo.
echo  Ghep doi agent: tren dashboard vao "Tre va thiet bi",
echo  tao ma ghep doi roi nhap vao cua so "OGK Agent (dev)".
echo  Dung demo: chay stop_demo.bat
echo ==========================================================
pause
endlocal
