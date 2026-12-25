@echo off
setlocal
cd /d "%~dp0"
title Bhaiya, Ruko! - how often is it right?
if not exist ".venv\ready.txt" (
  echo Start run.bat once first. It sets everything up.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -m pip install --quiet --disable-pip-version-check -r requirements-dev.txt
set PYTHONIOENCODING=utf-8
".venv\Scripts\python.exe" tools\bench.py
if exist "recordings\" ".venv\Scripts\python.exe" tools\bench.py --folder recordings
echo.
echo Done. The table is in README.md and every answer is in the results folder.
pause
