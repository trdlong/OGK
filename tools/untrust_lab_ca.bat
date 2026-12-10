@echo off
rem OGK - go CA phong lab khoi kho tin cay cua tai khoan hien tai (nguoc voi tools\trust_lab_ca.bat)
setlocal
cd /d "%~dp0"
certutil -user -delstore Root "OGK Lab CA"
echo Da go "OGK Lab CA" (neu co). Dong het cua so trinh duyet roi mo lai.
pause
endlocal
