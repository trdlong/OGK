@echo off
rem OGK - chay toan bo pytest, luu ket qua vao tests\results\ (khong can Internet, khong can Admin)
setlocal
cd /d "%~dp0"
title OGK Tests
chcp 65001 >nul
set PYTHONUTF8=1
if not exist ".venv\Scripts\python.exe" (
  echo [LOI] Chua cai dat. Hay chay setup.bat truoc.
  pause
  exit /b 1
)
if not exist "tests\results" mkdir "tests\results"
".venv\Scripts\python.exe" -m pytest -v -rA --junitxml=tests\results\junit.xml > tests\results\pytest_output.txt 2>&1
set "RC=%errorlevel%"
type tests\results\pytest_output.txt
".venv\Scripts\python.exe" tools\count_tests.py
echo.
if "%RC%"=="0" (
  echo === TAT CA TEST DEU XANH. Ket qua: tests\results\pytest_output.txt va junit.xml ===
) else (
  echo === CO TEST THAT BAI ^(ma %RC%^). Xem tests\results\pytest_output.txt ===
)
pause
endlocal & exit /b %RC%
