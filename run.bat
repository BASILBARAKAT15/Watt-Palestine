@echo off
setlocal
cd /d "%~dp0"
set PYTHONUTF8=1
if not exist ".venv\Scripts\python.exe" call setup.bat
if not exist ".venv\Scripts\python.exe" goto failed
".venv\Scripts\python.exe" -m backend.launch
if not errorlevel 1 exit /b 0
:failed
echo Unable to start Watt Palestine. Check port 8000 or run setup.bat
pause
exit /b 1
