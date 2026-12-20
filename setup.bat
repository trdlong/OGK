@echo off
rem ==========================================================================
rem  OGK - setup.bat : cai dat moi truong (KHONG can quyen Administrator)
rem  Chay lai nhieu lan khong hong: buoc nao da xong se duoc giu nguyen.
rem ==========================================================================
setlocal EnableExtensions
cd /d "%~dp0"
title OGK - Cai dat

echo [1/8] Kiem tra Python 3.11+ ...
set "PYEXE="
where py >nul 2>nul && (py -3 -c "import sys; sys.exit(0 if sys.version_info>=(3,11) else 1)" >nul 2>nul && set "PYEXE=py -3")
if not defined PYEXE (
  where python >nul 2>nul && (python -c "import sys; sys.exit(0 if sys.version_info>=(3,11) else 1)" >nul 2>nul && set "PYEXE=python")
)
if not defined PYEXE (
  echo [LOI] Khong tim thay Python 3.11 tro len.
  echo       Tai Python tai https://www.python.org/downloads/ va tick "Add python.exe to PATH".
  pause
  exit /b 1
)
echo       Dung: %PYEXE%

echo [2/8] Tao moi truong ao .venv ...
if not exist ".venv\Scripts\python.exe" (
  %PYEXE% -m venv .venv
  if errorlevel 1 ( echo [LOI] Khong tao duoc .venv & pause & exit /b 1 )
)
set "VPY=%~dp0.venv\Scripts\python.exe"

echo [3/8] Cai thu vien Python (co the mat vai phut lan dau) ...
"%VPY%" -m pip install --disable-pip-version-check -q --upgrade pip
"%VPY%" -m pip install --disable-pip-version-check -q -r server\requirements.txt -r agent\requirements.txt pytest==9.2.0
if errorlevel 1 ( echo [LOI] Cai thu vien that bai. Kiem tra ket noi mang roi chay lai setup.bat & pause & exit /b 1 )

echo [4/8] Build dashboard React ...
set "NPM="
if exist ".tools\node\npm.cmd" set "NPM=%~dp0.tools\node\npm.cmd"
rem Lay duong dan day du: goi "npm" trong ngoac kep lam npm.cmd hieu sai thu muc cua no.
if not defined NPM for /f "delims=" %%I in ('where npm.cmd 2^>nul') do if not defined NPM set "NPM=%%I"
if not exist "dashboard\package.json" set "NPM="
if defined NPM (
  if exist ".tools\node\node.exe" set "PATH=%~dp0.tools\node;%PATH%"
  pushd dashboard
  call "%NPM%" ci --no-audit --no-fund --loglevel=error
  if errorlevel 1 ( popd & echo [LOI] npm ci that bai & pause & exit /b 1 )
  call "%NPM%" run build
  if errorlevel 1 ( popd & echo [LOI] Build dashboard that bai & pause & exit /b 1 )
  popd
) else (
  if exist "dashboard\dist\index.html" (
    echo       Khong co Node.js - dung ban build san co trong dashboard\dist
  ) else (
    echo [LOI] Khong co Node.js va khong co dashboard\dist. Cai Node.js LTS tu https://nodejs.org
    pause
    exit /b 1
  )
)

echo [5/8] Sinh chung chi TLS phong lab ...
"%VPY%" tools\gen_certs.py
if errorlevel 1 ( echo [LOI] Sinh chung chi that bai & pause & exit /b 1 )

echo [6/8] Sinh tep .env (khoa du lieu) ...
"%VPY%" tools\gen_env.py
if errorlevel 1 ( echo [LOI] Sinh .env that bai & pause & exit /b 1 )

echo [7/8] Tao/nang cap co so du lieu ...
"%VPY%" -m server.migrate
if errorlevel 1 ( echo [LOI] Migration that bai & pause & exit /b 1 )

echo [8/8] Nap du lieu mau ...
"%VPY%" -m server.seed
if errorlevel 1 ( echo [LOI] Nap du lieu mau that bai & pause & exit /b 1 )

echo ok> ".venv\ogk_setup_ok.txt"
echo.
echo ==========================================================
echo  CAI DAT XONG. Chay run_demo.bat de mo toan bo he thong.
echo ==========================================================
endlocal
exit /b 0
