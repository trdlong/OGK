@echo off
setlocal
echo [OpenGuard Kids] Removing managed browser DoH policy for Edge and Chrome...
reg delete "HKLM\SOFTWARE\Policies\Microsoft\Edge" /v DnsOverHttpsMode /f >nul 2>&1
reg delete "HKLM\SOFTWARE\Policies\Google\Chrome" /v DnsOverHttpsMode /f >nul 2>&1
echo [OK] Browser DoH policy removed cleanly.
endlocal & exit /b 0
