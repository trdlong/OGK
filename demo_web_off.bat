@echo off
rem OGK - demo_web_off.bat : tra DNS cua card mang va tuong lua ve nhu truoc demo_web_on.bat, dung demo.
rem Can quyen Administrator (Windows hoi UAC).
setlocal
cd /d "%~dp0"
chcp 65001 >nul
set PYTHONUTF8=1
if not exist ".venv\Scripts\python.exe" (
  echo Chua cai dat, khong co gi de tat.
  exit /b 0
)
".venv\Scripts\python.exe" tools\demo_web.py off
set "RC=%errorlevel%"
".venv\Scripts\python.exe" tools\stop_demo.py
taskkill /FI "WINDOWTITLE eq OGK Server*" /T /F >nul 2>nul
taskkill /FI "WINDOWTITLE eq OGK Agent (dev)*" /T /F >nul 2>nul
echo Da dung demo. Muon demo tiep o che do thuong: run_demo.bat
if not "%1"=="nopause" pause
endlocal & exit /b %RC%
