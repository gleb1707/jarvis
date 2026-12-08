@echo off
title Jarvis setup
cd /d "%~dp0"
where python >nul 2>nul
if errorlevel 1 (
  echo Python isn't installed.
  echo Install Python 3.12 from the page that just opened, TICK "Add python.exe to PATH", then run install.bat again.
  start https://www.python.org/downloads/windows/
  pause
  exit /b
)
python install.py
