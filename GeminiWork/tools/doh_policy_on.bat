@echo off
setlocal
echo [OpenGuard Kids] Applying managed browser policy: disable DoH bypass in Edge and Chrome...
reg add "HKLM\SOFTWARE\Policies\Microsoft\Edge" /v DnsOverHttpsMode /t REG_SZ /d "off" /f >nul 2>&1
reg add "HKLM\SOFTWARE\Policies\Google\Chrome" /v DnsOverHttpsMode /t REG_SZ /d "off" /f >nul 2>&1
if errorlevel 1 (
    echo [WARN] Run this script as Administrator to apply HKLM browser policies.
    endlocal & exit /b 1
)
echo [OK] Browser DoH policy disabled cleanly (restart browser to apply).
endlocal & exit /b 0
