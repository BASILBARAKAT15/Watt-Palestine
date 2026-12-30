@echo off
setlocal
cd /d "%~dp0"
set PYTHONUTF8=1
if exist ".venv\Scripts\python.exe" goto install
py -3 -c "import sys;sys.exit(sys.version_info<(3,11))" 2>nul && (py -3 -m venv .venv & goto install)
python -c "import sys;sys.exit(sys.version_info<(3,11))" 2>nul && (python -m venv .venv & goto install)
set "LOCALPY=%USERPROFILE%\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
if exist "%LOCALPY%" "%LOCALPY%" -m venv .venv
:install
".venv\Scripts\python.exe" -c "import sys;sys.exit(sys.version_info<(3,11))" || goto missing
".venv\Scripts\python.exe" -m pip install -r requirements.txt || goto failed
".venv\Scripts\python.exe" -m backend.prepare || goto failed
echo Setup complete. Open run.bat
exit /b 0
:missing
echo Install Python 3.11 or newer with pip and venv.
:failed
echo Setup failed. Check the error above.
pause
exit /b 1
