@echo off
title Claude for Jarvis
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" (".venv\Scripts\python.exe" setup_claude.py) else (python setup_claude.py)
