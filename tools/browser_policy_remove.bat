@echo off
rem OGK - go chinh sach tat DoH cua trinh duyet (nguoc lai voi browser_policy.bat) - CAN ADMIN
setlocal
cd /d "%~dp0"
net session >nul 2>nul
if errorlevel 1 (
  echo [LOI] Can chay voi quyen Administrator.
  pause
  exit /b 1
)
reg delete "HKLM\SOFTWARE\Policies\Google\Chrome" /v DnsOverHttpsMode /f >nul 2>nul
reg delete "HKLM\SOFTWARE\Policies\Microsoft\Edge" /v DnsOverHttpsMode /f >nul 2>nul
reg delete "HKLM\SOFTWARE\Policies\Mozilla\Firefox\DNSOverHTTPS" /f >nul 2>nul
echo Da go chinh sach DoH cua trinh duyet.
endlocal
exit /b 0
