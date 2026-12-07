@echo off
setlocal
set "ROOT=%~dp0"
set "PY=%ROOT%..\.venv\Scripts\python.exe"
if exist "%ROOT%.venv\Scripts\python.exe" set "PY=%ROOT%.venv\Scripts\python.exe"
if not exist "%PY%" set "PY=python"

set /p UNINSTALL_PASS=Nhap mat khau go cai dat cua phu huynh (hoac Enter neu o che do Lab): 
if not "%UNINSTALL_PASS%"=="" (
    set "PYTHONPATH=%ROOT%agent"
    "%PY%" -m guardagent --verify-uninstall "%UNINSTALL_PASS%"
    if errorlevel 1 (
        echo [DENIED] Mat khau go cai dat khong hop le!
        endlocal & exit /b 1
    )
)

rem Switch to %TEMP% so the install folder is not locked during cleanup
cd /d "%TEMP%"
"%PY%" "%ROOT%tools\service_ctl.py" remove
set "RC=%ERRORLEVEL%"
powershell -ExecutionPolicy Bypass -File "%ROOT%tools\configure_dns.ps1" -Action Reset >nul 2>&1
endlocal & exit /b %RC%
