@echo off
rem OGK - tin cay CA phong lab (certs\ca.crt) cho TAI KHOAN HIEN TAI de trinh duyet het canh bao
rem "Your connection is not private". Khong can Admin. Windows se hoi xac nhan - bam Yes.
rem Go bo: tools\untrust_lab_ca.bat (hoac certmgr.msc - Trusted Root - xoa "OGK Lab CA").
setlocal
cd /d "%~dp0"
if not exist "..\certs\ca.crt" (
  echo [LOI] Chua co certs\ca.crt. Hay chay setup.bat truoc.
  pause
  exit /b 1
)
echo CA nay do setup.bat sinh rieng tren may ban; khoa rieng certs\ca.key khong bao gio roi khoi may.
echo Windows se hien hop thoai canh bao bao mat - doc ky roi bam Yes neu dong y.
certutil -user -addstore Root "..\certs\ca.crt"
if errorlevel 1 (
  echo [LOI] Khong them duoc chung chi ^(co the ban da bam No^).
  pause
  exit /b 1
)
echo Da tin cay "OGK Lab CA". Dong HET cua so trinh duyet roi mo lai https://localhost:8443
pause
endlocal
