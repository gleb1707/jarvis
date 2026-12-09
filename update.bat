@echo off
title Jarvis update
cd /d "%~dp0"
echo Closing Jarvis...
taskkill /f /im pythonw.exe >nul 2>nul
set "PY=python"
if exist ".venv\Scripts\python.exe" set "PY=.venv\Scripts\python.exe"
"%PY%" -c "import io,zipfile,urllib.request,os;d=urllib.request.urlopen('https://codeload.github.com/gleb1707/jarvis/zip/refs/heads/main',timeout=60).read();z=zipfile.ZipFile(io.BytesIO(d));t=z.namelist()[0];n=0;[(os.makedirs(os.path.dirname(x[len(t):]) or '.',exist_ok=True),open(x[len(t):],'wb').write(z.read(x))) for x in z.namelist() if x[len(t):] and not x.endswith('/') and x[len(t):] not in ('config.json',) and not x[len(t):].startswith('data/')];print('Updated!')"
if errorlevel 1 (
  echo.
  echo Update failed. Try with the VPN on, or off, and run this again.
  pause
  exit /b
)
if exist "data\version.txt" del "data\version.txt"
echo Starting Jarvis...
if exist ".venv\Scripts\pythonw.exe" (start "" ".venv\Scripts\pythonw.exe" jarvis.py) else (start "" pythonw jarvis.py)
timeout /t 3 >nul
