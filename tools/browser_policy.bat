@echo off
rem ==========================================================================
rem  OGK - dat chinh sach trinh duyet TAT DNS-over-HTTPS (F2.6) - CAN ADMIN
rem  Chrome, Edge: DnsOverHttpsMode = off ; Firefox: DNSOverHTTPS Enabled=0, Locked=1
rem  Go bo: tools\browser_policy_remove.bat
rem ==========================================================================
setlocal
cd /d "%~dp0"
net session >nul 2>nul
if errorlevel 1 (
  echo [LOI] Can chay voi quyen Administrator.
  pause
  exit /b 1
)
reg add "HKLM\SOFTWARE\Policies\Google\Chrome" /v DnsOverHttpsMode /t REG_SZ /d off /f >nul
reg add "HKLM\SOFTWARE\Policies\Microsoft\Edge" /v DnsOverHttpsMode /t REG_SZ /d off /f >nul
reg add "HKLM\SOFTWARE\Policies\Mozilla\Firefox\DNSOverHTTPS" /v Enabled /t REG_DWORD /d 0 /f >nul
reg add "HKLM\SOFTWARE\Policies\Mozilla\Firefox\DNSOverHTTPS" /v Locked /t REG_DWORD /d 1 /f >nul
echo Da tat DoH cho Chrome, Edge, Firefox. Kiem tra: chrome://policy , edge://policy , about:policies
endlocal
exit /b 0
