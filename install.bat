@echo off
title Jarvis setup
cd /d "%~dp0"
set "PY="
py -3.12 --version >nul 2>nul && set "PY=py -3.12"
if not defined PY if exist "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" set "PY=%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
if not defined PY (
  echo Installing Python 3.12 just for Jarvis ^(your other Python stays^)...
  winget install -e --id Python.Python.3.12 --scope user --accept-source-agreements --accept-package-agreements
  if exist "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" set "PY=%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
)
if not defined PY (
  echo Couldn't install Python 3.12. Get it from python.org/downloads/windows ^(3.12.x^), then run this again.
  start https://www.python.org/downloads/windows/
  pause
  exit /b
)
if not exist ".venv\Scripts\python.exe" (
  echo Making Jarvis's own Python...
  %PY% -m venv .venv
)
".venv\Scripts\python.exe" -m pip install --upgrade pip -q
".venv\Scripts\python.exe" install.py
