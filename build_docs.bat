@echo off
rem OGK - dung lai cac tep PDF/DOCX trong docs\ (khong can Admin)
rem PDF: Microsoft Edge khong giao dien (du phong reportlab). DOCX: python-docx.
setlocal
cd /d "%~dp0"
chcp 65001 >nul
set PYTHONUTF8=1
if not exist ".venv\Scripts\python.exe" (
  echo [LOI] Chua cai dat. Hay chay setup.bat truoc.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" tools\build_docs.py %*
if errorlevel 1 (
  echo [LOI] Dung tai lieu co loi. Xem thong bao phia tren.
  pause
  exit /b 1
)
echo Da dung xong tai lieu trong thu muc docs\
pause
endlocal
