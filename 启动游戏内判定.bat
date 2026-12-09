@echo off
chcp 65001 >nul
set PYTHONIOENCODING=utf-8
title 横移压枪 - 游戏内按键桥接
cd /d "%~dp0"

set "PY="
if exist "%LOCALAPPDATA%\Programs\Python\Python313\python.exe" set "PY=%LOCALAPPDATA%\Programs\Python\Python313\python.exe"
if not defined PY if exist "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" set "PY=%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
if not defined PY if exist "%LOCALAPPDATA%\Programs\Python\Python311\python.exe" set "PY=%LOCALAPPDATA%\Programs\Python\Python311\python.exe"
if not defined PY if exist "%ProgramFiles%\Python313\python.exe" set "PY=%ProgramFiles%\Python313\python.exe"
if not defined PY if exist "%ProgramFiles%\Python312\python.exe" set "PY=%ProgramFiles%\Python312\python.exe"

if not defined PY (
  for /f "delims=" %%I in ('where python 2^>nul') do (
    if not defined PY (
      echo %%I | findstr /i "WindowsApps" >nul
      if errorlevel 1 set "PY=%%I"
    )
  )
)
if not defined PY ( where py >nul 2>nul && set "PY=py -3" )
if not defined PY (
  if exist "C:\Users\123\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe" (
    set "PY=C:\Users\123\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe"
  )
)

if not defined PY (
  echo.
  echo 没有找到 Python，请先安装 Python 3 并勾选 Add python.exe to PATH
  echo.
  pause
  exit /b 1
)

echo 使用 Python: %PY%
echo.
%PY% -u keys_bridge.py
echo.
echo ============================================================
echo  桥接进程已退出（上面的报错就是原因）
echo ============================================================
pause
