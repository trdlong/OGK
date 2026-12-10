@echo off
rem ==========================================================================
rem  OGK - demo_web_on.bat : demo CHAN WEB THAT tren MOT may (agent che do dev)
rem  Tam tro DNS cua card mang ve OGK (127.0.0.1:53) de trinh duyet di qua bo loc.
rem  Can quyen Administrator MOT lan (Windows hoi UAC) - chi cho buoc doi DNS.
rem  Agent, Tray, trinh duyet van chay quyen nguoi dung. Xong demo: demo_web_off.bat
rem ==========================================================================
setlocal
cd /d "%~dp0"
title OGK Demo web
chcp 65001 >nul
set PYTHONUTF8=1
if not exist ".venv\Scripts\python.exe" (
  echo [LOI] Chua cai dat. Hay chay setup.bat truoc.
  pause
  exit /b 1
)

echo [1/3] Dung demo cu (neu co) de giai phong cong 53/80 ...
".venv\Scripts\python.exe" tools\stop_demo.py >nul 2>nul

echo [2/3] Tro DNS cua may ve OGK ...
".venv\Scripts\python.exe" tools\demo_web.py on
if errorlevel 1 (
  pause
  exit /b 1
)

echo.
echo ==========================================================
echo  DA BAT DEMO CHAN WEB THAT
echo  - Dong HET trinh duyet roi mo lai (xoa bo nho dem DNS cua trinh duyet).
echo  - Thu: https://www.facebook.com (bi chan, OGK hien cua so giai thich)
echo         https://olm.vn            (vao binh thuong)
echo         nslookup www.facebook.com (tra ve 127.0.0.1)
echo  - XONG DEMO: chay demo_web_off.bat (hoac stop_demo.bat) de tra DNS ve nhu cu.
echo    Neu dung agent ma chua tat, may se khong vao duoc mang cho toi khi tat.
echo ==========================================================
echo.
echo [3/3] Mo he thong demo (server, agent cong 53, Tray, dashboard) ...
call "%~dp0run_demo.bat"
endlocal
