@echo off
setlocal
cd /d "%~dp0"
if not exist "%~dp0certs\lab_ca.crt" (
    echo [ERROR] certs\lab_ca.crt missing. Run setup.bat first.
    endlocal & exit /b 1
)
echo [OpenGuard Kids] Installing Lab Root CA into CurrentUser Trusted Root store (no Admin required)...
certutil -user -addstore Root "%~dp0certs\lab_ca.crt"
set "RC=%ERRORLEVEL%"
endlocal & exit /b %RC%
