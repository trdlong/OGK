@echo off
rem ==========================================================================
rem  OGK - demo_web.bat : BAT/TAT demo CHAN WEB THAT tren MOT may (agent che do dev)
rem    demo_web.bat       : hien trang thai roi hoi Bat (B) hay Tat (T)
rem    demo_web.bat on    : tam tro DNS card mang ve OGK (127.0.0.1:53) roi mo run_demo.bat
rem    demo_web.bat off   : tra DNS va tuong lua ve nhu cu, dung demo
rem  Can quyen Administrator (Windows hoi UAC) - CHI cho buoc doi DNS.
rem  Agent, Tray, trinh duyet van chay quyen nguoi dung.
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

set "ACT=%~1"
if not "%ACT%"=="" goto :dispatch
".venv\Scripts\python.exe" tools\demo_web.py status
choice /C BT /N /M "Bam B de BAT demo chan web, T de TAT: "
if errorlevel 2 (set "ACT=off") else (set "ACT=on")

:dispatch
if /i "%ACT%"=="on" goto :on
if /i "%ACT%"=="off" goto :off
echo [LOI] Tham so khong hop le: %ACT%  (dung: demo_web.bat [on^|off])
pause
exit /b 1

:on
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
echo  - XONG DEMO: chay lai demo_web.bat, bam T (hoac stop_demo.bat)
echo    de tra DNS ve nhu cu. Neu dung agent ma chua tat, may se khong vao
echo    duoc mang cho toi khi tat.
echo ==========================================================
echo.
echo [3/3] Mo he thong demo (server, agent cong 53, Tray, dashboard) ...
call "%~dp0run_demo.bat"
endlocal
exit /b 0

:off
".venv\Scripts\python.exe" tools\demo_web.py off
set "RC=%errorlevel%"
".venv\Scripts\python.exe" tools\stop_demo.py
taskkill /FI "WINDOWTITLE eq OGK Server*" /T /F >nul 2>nul
taskkill /FI "WINDOWTITLE eq OGK Agent (dev)*" /T /F >nul 2>nul
echo Da dung demo. Muon demo tiep o che do thuong: run_demo.bat
pause
endlocal & exit /b %RC%
