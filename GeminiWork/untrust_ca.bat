@echo off
setlocal
echo [OpenGuard Kids] Removing OpenGuard Kids Local Root CA from CurrentUser store...
certutil -user -delstore Root "OpenGuard Kids Local Root CA"
set "RC=%ERRORLEVEL%"
endlocal & exit /b %RC%
